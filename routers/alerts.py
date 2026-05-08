from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from typing import List, Optional
from schemas.schemas import AlertCreate, AlertStatusUpdate, AlertResponse
from services.supabase_client import supabase_admin
from services.csv_import import import_alerts_csv
from core.security import require_any, require_admin

router = APIRouter(prefix="/alerts", tags=["🚨 Alertes"])


@router.get("/", response_model=List[AlertResponse])
async def list_alerts(
    status: Optional[str] = None,
    severity: Optional[str] = None,
    claim_id: Optional[int] = None,
    limit: int = Query(50, le=500),
    offset: int = 0,
    current=Depends(require_any),
):
    """
    status: OPEN | INVESTIGATING | RESOLVED | DISMISSED

    severity: LOW | MEDIUM | HIGH | CRITICAL
    """
    q = supabase_admin.table("alerts").select("*")
    if status:
        q = q.eq("status", status)
    if severity:
        q = q.eq("severity", severity)
    if claim_id:
        q = q.eq("claim_id", claim_id)
    return q.range(offset, offset + limit - 1).order("created_at", desc=True).execute().data


@router.get("/open", response_model=List[AlertResponse])
async def open_alerts(current=Depends(require_any)):
    """Alertes ouvertes uniquement — priorité de traitement."""
    return (
        supabase_admin.table("alerts")
        .select("*")
        .eq("status", "OPEN")
        .order("created_at", desc=True)
        .execute()
        .data or []
    )


@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert(alert_id: int, current=Depends(require_any)):
    r = supabase_admin.table("alerts").select("*").eq("id", alert_id).single().execute()
    if not r.data:
        raise HTTPException(404, "Alerte introuvable")
    return r.data


@router.post("/", response_model=AlertResponse, status_code=201)
async def create_alert(body: AlertCreate, current=Depends(require_admin)):
    try:
        r = supabase_admin.table("alerts").insert(body.model_dump()).execute()
        return r.data[0]
    except Exception as e:
        raise HTTPException(400, str(e))


@router.patch("/{alert_id}/status", response_model=AlertResponse)
async def update_status(alert_id: int, body: AlertStatusUpdate, current=Depends(require_any)):
    """Met à jour le statut d'une alerte (agent ou admin)."""
    r = (
        supabase_admin.table("alerts")
        .update({"status": body.status})
        .eq("id", alert_id)
        .execute()
    )
    if not r.data:
        raise HTTPException(404, "Alerte introuvable")
    return r.data[0]


@router.delete("/{alert_id}", status_code=204)
async def delete_alert(alert_id: int, current=Depends(require_admin)):
    supabase_admin.table("alerts").delete().eq("id", alert_id).execute()


@router.post("/import/csv")
async def import_alerts(
    file: UploadFile = File(..., description="CSV avec colonnes : claim_id, alert_type, severity, status"),
    current=Depends(require_admin),
):
    """
    Importe des alertes depuis un fichier CSV.

    **Colonne obligatoire** : claim_id

    **Colonnes optionnelles** : alert_type, severity, status (défaut: OPEN)
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Seuls les fichiers .csv sont acceptés")
    content = await file.read()
    result = import_alerts_csv(content)
    if "error" in result:
        raise HTTPException(422, result["error"])
    return result
