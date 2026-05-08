from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from typing import List, Optional
from schemas.schemas import FraudPredictionCreate, FraudPredictionResponse
from services.supabase_client import supabase_admin
from services.csv_import import import_predictions_csv
from core.security import require_any, require_admin

router = APIRouter(prefix="/predictions", tags=["🤖 Prédictions de fraude"])


@router.get("/", response_model=List[FraudPredictionResponse])
async def list_predictions(
    claim_id: Optional[int] = None,
    predicted_fraud: Optional[bool] = None,
    model_version: Optional[str] = None,
    limit: int = Query(50, le=500),
    offset: int = 0,
    current=Depends(require_any),
):
    q = supabase_admin.table("fraud_predictions").select("*")
    if claim_id is not None:
        q = q.eq("claim_id", claim_id)
    if predicted_fraud is not None:
        q = q.eq("predicted_fraud", predicted_fraud)
    if model_version:
        q = q.eq("model_version", model_version)
    return q.range(offset, offset + limit - 1).order("prediction_date", desc=True).execute().data


@router.get("/claim/{claim_id}", response_model=List[FraudPredictionResponse])
async def predictions_for_claim(claim_id: int, current=Depends(require_any)):
    """Toutes les prédictions pour un sinistre donné."""
    return (
        supabase_admin.table("fraud_predictions")
        .select("*")
        .eq("claim_id", claim_id)
        .order("prediction_date", desc=True)
        .execute()
        .data or []
    )


@router.get("/stats/by-model")
async def stats_by_model(current=Depends(require_any)):
    """Performance de chaque version de modèle ML."""
    data = supabase_admin.table("fraud_predictions").select("model_version, predicted_fraud, fraud_score").execute().data or []
    stats: dict = {}
    for row in data:
        v = row.get("model_version") or "unknown"
        stats.setdefault(v, {"total": 0, "predicted_fraud": 0, "scores": []})
        stats[v]["total"] += 1
        if row.get("predicted_fraud"):
            stats[v]["predicted_fraud"] += 1
        if row.get("fraud_score") is not None:
            stats[v]["scores"].append(float(row["fraud_score"]))
    for v, s in stats.items():
        s["avg_fraud_score"] = round(sum(s["scores"]) / len(s["scores"]), 4) if s["scores"] else 0.0
        del s["scores"]
    return stats


@router.post("/", response_model=FraudPredictionResponse, status_code=201)
async def create_prediction(body: FraudPredictionCreate, current=Depends(require_admin)):
    """Enregistre le résultat d'une prédiction ML (admin / système ML)."""
    try:
        data = body.model_dump()
        for k, v in data.items():
            if hasattr(v, "__float__"):
                data[k] = float(v)
        r = supabase_admin.table("fraud_predictions").insert(data).execute()
        return r.data[0]
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/import/csv")
async def import_predictions(
    file: UploadFile = File(..., description="CSV avec colonnes : claim_id, fraud_score, predicted_fraud, confidence_score, model_version"),
    current=Depends(require_admin),
):
    """
    Importe des prédictions ML depuis un fichier CSV.

    **Colonne obligatoire** : claim_id

    **Colonnes optionnelles** : fraud_score, predicted_fraud, confidence_score, model_version
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Seuls les fichiers .csv sont acceptés")
    content = await file.read()
    result = import_predictions_csv(content)
    if "error" in result:
        raise HTTPException(422, result["error"])
    return result
