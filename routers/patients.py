from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from typing import List, Optional
from schemas.schemas import PatientCreate, PatientResponse
from services.supabase_client import supabase_admin
from services.csv_import import import_patients_csv
from core.security import require_any, require_admin

router = APIRouter(prefix="/patients", tags=["👤 Patients"])


@router.get("/", response_model=List[PatientResponse])
async def list_patients(
    state: Optional[str] = None,
    gender: Optional[str] = None,
    age_min: Optional[int] = None,
    age_max: Optional[int] = None,
    limit: int = Query(50, le=500),
    offset: int = 0,
    current=Depends(require_any),
):
    q = supabase_admin.table("patients").select("*")
    if state:
        q = q.eq("state", state)
    if gender:
        q = q.eq("gender", gender)
    if age_min is not None:
        q = q.gte("age", age_min)
    if age_max is not None:
        q = q.lte("age", age_max)
    return q.range(offset, offset + limit - 1).execute().data


@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(patient_id: int, current=Depends(require_any)):
    r = supabase_admin.table("patients").select("*").eq("id", patient_id).single().execute()
    if not r.data:
        raise HTTPException(404, "Patient introuvable")
    return r.data


@router.post("/", response_model=PatientResponse, status_code=201)
async def create_patient(body: PatientCreate, current=Depends(require_admin)):
    try:
        r = supabase_admin.table("patients").insert(body.model_dump()).execute()
        return r.data[0]
    except Exception as e:
        raise HTTPException(400, str(e))


@router.put("/{patient_id}", response_model=PatientResponse)
async def update_patient(patient_id: int, body: PatientCreate, current=Depends(require_admin)):
    r = supabase_admin.table("patients").update(body.model_dump()).eq("id", patient_id).execute()
    if not r.data:
        raise HTTPException(404, "Patient introuvable")
    return r.data[0]


@router.delete("/{patient_id}", status_code=204)
async def delete_patient(patient_id: int, current=Depends(require_admin)):
    supabase_admin.table("patients").delete().eq("id", patient_id).execute()


@router.post("/import/csv")
async def import_patients(
    file: UploadFile = File(..., description="Fichier CSV avec colonnes : patient_external_id, age, gender, city, state"),
    current=Depends(require_admin),
):
    """
    Importe des patients depuis un fichier CSV.

    **Colonnes obligatoires** : patient_external_id, age, gender

    **Colonnes optionnelles** : city, state
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Seuls les fichiers .csv sont acceptés")
    content = await file.read()
    result = import_patients_csv(content)
    if "error" in result:
        raise HTTPException(422, result["error"])
    return result
