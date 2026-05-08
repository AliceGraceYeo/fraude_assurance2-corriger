from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from typing import List, Optional
from schemas.schemas import ClaimCreate, ClaimResponse
from services.supabase_client import supabase_admin
from services.csv_import import import_claims_csv
from core.security import require_any, require_admin

router = APIRouter(prefix="/claims", tags=["📁 Sinistres"])


def _serialize_claim(data: dict) -> dict:
    """Convertit Decimal et date en types JSON-compatibles."""
    for k, v in data.items():
        if hasattr(v, "__float__"):
            data[k] = float(v)
        elif hasattr(v, "isoformat"):
            data[k] = str(v)
    return data


@router.get("/", response_model=List[ClaimResponse])
async def list_claims(
    patient_id: Optional[int] = None,
    provider_id: Optional[int] = None,
    is_fraudulent: Optional[bool] = None,
    claim_submitted_late: Optional[bool] = None,
    service_type: Optional[str] = None,
    limit: int = Query(50, le=500),
    offset: int = 0,
    current=Depends(require_any),
):
    """Liste les sinistres avec filtres cumulables."""
    q = supabase_admin.table("claims").select("*")
    if patient_id is not None:
        q = q.eq("patient_id", patient_id)
    if provider_id is not None:
        q = q.eq("provider_id", provider_id)
    if is_fraudulent is not None:
        q = q.eq("is_fraudulent", is_fraudulent)
    if claim_submitted_late is not None:
        q = q.eq("claim_submitted_late", claim_submitted_late)
    if service_type:
        q = q.eq("service_type", service_type)
    return q.range(offset, offset + limit - 1).order("claim_date", desc=True).execute().data


@router.get("/fraudulent", response_model=List[ClaimResponse])
async def fraudulent_claims(
    limit: int = Query(50, le=500),
    offset: int = 0,
    current=Depends(require_any),
):
    """Sinistres frauduleux uniquement."""
    return (
        supabase_admin.table("claims")
        .select("*")
        .eq("is_fraudulent", True)
        .range(offset, offset + limit - 1)
        .order("claim_date", desc=True)
        .execute()
        .data
    )


@router.get("/stats/summary")
async def claims_summary(current=Depends(require_any)):
    """Résumé statistique rapide des sinistres."""
    data = supabase_admin.table("claims").select("id, is_fraudulent, claim_amount, claim_submitted_late").execute().data or []
    total = len(data)
    fraudulent = sum(1 for c in data if c.get("is_fraudulent"))
    late = sum(1 for c in data if c.get("claim_submitted_late"))
    total_amount = sum(float(c.get("claim_amount") or 0) for c in data)
    fraud_amount = sum(float(c.get("claim_amount") or 0) for c in data if c.get("is_fraudulent"))
    return {
        "total_claims": total,
        "fraudulent_claims": fraudulent,
        "legitimate_claims": total - fraudulent,
        "late_submissions": late,
        "fraud_rate_percent": round(fraudulent / total * 100 if total else 0, 2),
        "total_claim_amount": round(total_amount, 2),
        "fraud_claim_amount": round(fraud_amount, 2),
        "saved_amount": round(total_amount - fraud_amount, 2),
    }


@router.get("/{claim_id}", response_model=ClaimResponse)
async def get_claim(claim_id: int, current=Depends(require_any)):
    r = supabase_admin.table("claims").select("*").eq("id", claim_id).single().execute()
    if not r.data:
        raise HTTPException(404, "Sinistre introuvable")
    return r.data


@router.post("/", response_model=ClaimResponse, status_code=201)
async def create_claim(body: ClaimCreate, current=Depends(require_any)):
    """Soumet un nouveau sinistre."""
    try:
        data = body.model_dump()
        data["claim_date"] = str(data["claim_date"])
        data["service_date"] = str(data["service_date"])
        for k, v in data.items():
            if hasattr(v, "__float__"):
                data[k] = float(v)
        r = supabase_admin.table("claims").insert(data).execute()
        return r.data[0]
    except Exception as e:
        raise HTTPException(400, str(e))


@router.patch("/{claim_id}/mark-fraud")
async def mark_fraud(claim_id: int, is_fraudulent: bool, current=Depends(require_admin)):
    """Marque manuellement un sinistre comme frauduleux ou légitime (admin)."""
    r = supabase_admin.table("claims").update({"is_fraudulent": is_fraudulent}).eq("id", claim_id).execute()
    if not r.data:
        raise HTTPException(404, "Sinistre introuvable")
    return {"claim_id": claim_id, "is_fraudulent": is_fraudulent}


@router.delete("/{claim_id}", status_code=204)
async def delete_claim(claim_id: int, current=Depends(require_admin)):
    supabase_admin.table("claims").delete().eq("id", claim_id).execute()


@router.post("/import/csv")
async def import_claims(
    file: UploadFile = File(..., description="CSV sinistres — voir documentation pour la liste des colonnes"),
    current=Depends(require_admin),
):
    """
    Importe des sinistres depuis un fichier CSV.

    **Colonnes obligatoires** : claim_external_id, claim_date, service_date, claim_amount

    **Booléens acceptés** : true/false, 1/0, yes/no

    **Format dates** : YYYY-MM-DD recommandé, mais pandas détecte automatiquement.
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Seuls les fichiers .csv sont acceptés")
    content = await file.read()
    result = import_claims_csv(content)
    if "error" in result:
        raise HTTPException(422, result["error"])
    return result
