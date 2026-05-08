from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from typing import List, Optional
from schemas.schemas import TrainingLogCreate, TrainingLogResponse
from services.supabase_client import supabase_admin
from services.csv_import import import_training_logs_csv
from core.security import require_any, require_admin

router = APIRouter(prefix="/training-logs", tags=["📊 Logs d'entraînement ML"])


@router.get("/", response_model=List[TrainingLogResponse])
async def list_logs(
    model_name: Optional[str] = None,
    limit: int = Query(20, le=200),
    offset: int = 0,
    current=Depends(require_any),
):
    q = supabase_admin.table("model_training_logs").select("*")
    if model_name:
        q = q.eq("model_name", model_name)
    return q.range(offset, offset + limit - 1).order("training_date", desc=True).execute().data


@router.get("/best")
async def best_model(current=Depends(require_any)):
    """Meilleur modèle selon le F1-score."""
    r = (
        supabase_admin.table("model_training_logs")
        .select("*")
        .order("f1_score", desc=True)
        .limit(1)
        .execute()
    )
    if not r.data:
        raise HTTPException(404, "Aucun log disponible")
    return r.data[0]


@router.get("/{log_id}", response_model=TrainingLogResponse)
async def get_log(log_id: int, current=Depends(require_any)):
    r = supabase_admin.table("model_training_logs").select("*").eq("id", log_id).single().execute()
    if not r.data:
        raise HTTPException(404, "Log introuvable")
    return r.data


@router.post("/", response_model=TrainingLogResponse, status_code=201)
async def create_log(body: TrainingLogCreate, current=Depends(require_admin)):
    """Enregistre un nouveau log d'entraînement (admin uniquement)."""
    try:
        data = body.model_dump()
        for k, v in data.items():
            if hasattr(v, "__float__"):
                data[k] = float(v)
        r = supabase_admin.table("model_training_logs").insert(data).execute()
        return r.data[0]
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/import/csv")
async def import_logs(
    file: UploadFile = File(..., description="CSV avec colonnes : model_name, model_version, accuracy_score, precision_score, recall_score, f1_score, dataset_size"),
    current=Depends(require_admin),
):
    """
    Importe des logs d'entraînement depuis un fichier CSV.

    **Colonnes obligatoires** : model_name, model_version

    **Colonnes optionnelles** : accuracy_score, precision_score, recall_score, f1_score, dataset_size
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Seuls les fichiers .csv sont acceptés")
    content = await file.read()
    result = import_training_logs_csv(content)
    if "error" in result:
        raise HTTPException(422, result["error"])
    return result
