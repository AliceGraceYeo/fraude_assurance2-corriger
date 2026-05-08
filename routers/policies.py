from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from typing import List, Optional
from schemas.schemas import PolicyCreate, PolicyResponse
from services.supabase_client import supabase_admin
from services.csv_import import import_policies_csv
from core.security import require_any, require_admin

router = APIRouter(prefix="/policies", tags=["📋 Polices d'assurance"])


@router.get("/", response_model=List[PolicyResponse])
async def list_policies(
    patient_id: Optional[int] = None,
    limit: int = Query(50, le=500),
    offset: int = 0,
    current=Depends(require_any),
):
    q = supabase_admin.table("policies").select("*")
    if patient_id:
        q = q.eq("patient_id", patient_id)
    return q.range(offset, offset + limit - 1).execute().data


@router.get("/{policy_id}", response_model=PolicyResponse)
async def get_policy(policy_id: int, current=Depends(require_any)):
    r = supabase_admin.table("policies").select("*").eq("id", policy_id).single().execute()
    if not r.data:
        raise HTTPException(404, "Police introuvable")
    return r.data


@router.post("/", response_model=PolicyResponse, status_code=201)
async def create_policy(body: PolicyCreate, current=Depends(require_any)):
    try:
        data = body.model_dump()
        data["expiration_date"] = str(data["expiration_date"])
        r = supabase_admin.table("policies").insert(data).execute()
        return r.data[0]
    except Exception as e:
        raise HTTPException(400, str(e))


@router.put("/{policy_id}", response_model=PolicyResponse)
async def update_policy(policy_id: int, body: PolicyCreate, current=Depends(require_admin)):
    data = body.model_dump()
    data["expiration_date"] = str(data["expiration_date"])
    r = supabase_admin.table("policies").update(data).eq("id", policy_id).execute()
    if not r.data:
        raise HTTPException(404, "Police introuvable")
    return r.data[0]


@router.delete("/{policy_id}", status_code=204)
async def delete_policy(policy_id: int, current=Depends(require_admin)):
    supabase_admin.table("policies").delete().eq("id", policy_id).execute()


@router.post("/import/csv")
async def import_policies(
    file: UploadFile = File(..., description="CSV avec colonnes : policy_number, patient_id, expiration_date, deductible_amount, copay_amount"),
    current=Depends(require_admin),
):
    """
    Importe des polices depuis un fichier CSV.

    **Colonnes obligatoires** : policy_number, expiration_date

    **Colonnes optionnelles** : patient_id, deductible_amount, copay_amount
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Seuls les fichiers .csv sont acceptés")
    content = await file.read()
    result = import_policies_csv(content)
    if "error" in result:
        raise HTTPException(422, result["error"])
    return result
