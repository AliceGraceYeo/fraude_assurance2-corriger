from fastapi import APIRouter, Depends
from core.security import require_any, require_admin
from services.supabase_client import supabase_admin

router = APIRouter(prefix="/dashboard", tags=["📈 Tableau de bord"])


@router.get("/stats")
async def global_stats(current=Depends(require_any)):
    """
    Statistiques globales du système de détection de fraude.
    Accessible aux agents et admins.
    """
    claims = supabase_admin.table("claims").select("id, is_fraudulent, claim_amount, claim_submitted_late").execute().data or []
    alerts = supabase_admin.table("alerts").select("id, status, severity").execute().data or []
    patients_count = supabase_admin.table("patients").select("id", count="exact").execute().count or 0
    providers_count = supabase_admin.table("providers").select("id", count="exact").execute().count or 0
    predictions_count = supabase_admin.table("fraud_predictions").select("id", count="exact").execute().count or 0

    total = len(claims)
    fraudulent = sum(1 for c in claims if c.get("is_fraudulent"))
    late = sum(1 for c in claims if c.get("claim_submitted_late"))
    total_amount = sum(float(c.get("claim_amount") or 0) for c in claims)
    fraud_amount = sum(float(c.get("claim_amount") or 0) for c in claims if c.get("is_fraudulent"))

    open_alerts = sum(1 for a in alerts if a.get("status") == "OPEN")
    critical_alerts = sum(1 for a in alerts if a.get("severity") == "CRITICAL")

    return {
        "claims": {
            "total": total,
            "fraudulent": fraudulent,
            "legitimate": total - fraudulent,
            "late_submissions": late,
            "fraud_rate_percent": round(fraudulent / total * 100 if total else 0, 2),
            "total_amount": round(total_amount, 2),
            "fraud_amount": round(fraud_amount, 2),
        },
        "alerts": {
            "total": len(alerts),
            "open": open_alerts,
            "critical": critical_alerts,
        },
        "entities": {
            "patients": patients_count,
            "providers": providers_count,
            "predictions": predictions_count,
        },
    }


@router.get("/alerts-by-severity")
async def alerts_by_severity(current=Depends(require_any)):
    """Répartition des alertes par sévérité et statut."""
    data = supabase_admin.table("alerts").select("severity, status").execute().data or []
    result: dict = {}
    for row in data:
        sev = row.get("severity") or "UNKNOWN"
        result.setdefault(sev, {"total": 0, "open": 0, "investigating": 0, "resolved": 0, "dismissed": 0})
        result[sev]["total"] += 1
        status = (row.get("status") or "OPEN").upper()
        key = status.lower()
        if key in result[sev]:
            result[sev][key] += 1
    return result


@router.get("/fraud-by-service-type")
async def fraud_by_service_type(current=Depends(require_any)):
    """Taux de fraude par type de service médical."""
    data = supabase_admin.table("claims").select("service_type, is_fraudulent, claim_amount").execute().data or []
    result: dict = {}
    for row in data:
        stype = row.get("service_type") or "Non renseigné"
        result.setdefault(stype, {"total": 0, "fraudulent": 0, "total_amount": 0.0, "fraud_amount": 0.0})
        result[stype]["total"] += 1
        amount = float(row.get("claim_amount") or 0)
        result[stype]["total_amount"] += amount
        if row.get("is_fraudulent"):
            result[stype]["fraudulent"] += 1
            result[stype]["fraud_amount"] += amount
    for stype, s in result.items():
        s["fraud_rate_percent"] = round(s["fraudulent"] / s["total"] * 100 if s["total"] else 0, 2)
        s["total_amount"] = round(s["total_amount"], 2)
        s["fraud_amount"] = round(s["fraud_amount"], 2)
    return result


@router.get("/top-fraudulent-providers")
async def top_fraudulent_providers(limit: int = 10, current=Depends(require_admin)):
    """
    Top prestataires impliqués dans des sinistres frauduleux.
    Admin uniquement.
    """
    data = (
        supabase_admin.table("claims")
        .select("provider_id, provider_type, provider_specialty, provider_city, provider_state, claim_amount")
        .eq("is_fraudulent", True)
        .execute()
        .data or []
    )
    counts: dict = {}
    for row in data:
        pid = row.get("provider_id")
        if pid not in counts:
            counts[pid] = {
                "provider_id": pid,
                "provider_type": row.get("provider_type"),
                "provider_specialty": row.get("provider_specialty"),
                "provider_city": row.get("provider_city"),
                "provider_state": row.get("provider_state"),
                "fraud_count": 0,
                "fraud_amount": 0.0,
            }
        counts[pid]["fraud_count"] += 1
        counts[pid]["fraud_amount"] += float(row.get("claim_amount") or 0)
    sorted_list = sorted(counts.values(), key=lambda x: x["fraud_count"], reverse=True)
    for item in sorted_list:
        item["fraud_amount"] = round(item["fraud_amount"], 2)
    return sorted_list[:limit]


@router.get("/model-performance")
async def model_performance(current=Depends(require_any)):
    """Évolution des performances des modèles ML dans le temps."""
    data = (
        supabase_admin.table("model_training_logs")
        .select("model_name, model_version, accuracy_score, precision_score, recall_score, f1_score, dataset_size, training_date")
        .order("training_date", desc=False)
        .execute()
        .data or []
    )
    return data
