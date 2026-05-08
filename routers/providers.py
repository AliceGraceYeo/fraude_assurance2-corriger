from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from typing import List, Optional
from schemas.schemas import ProviderCreate, ProviderResponse
from services.supabase_client import supabase_admin
from services.csv_import import import_providers_csv
from core.security import require_any, require_admin

router = APIRouter(prefix="/providers", tags=["🏥 Prestataires"])


@router.get("/", response_model=List[ProviderResponse])
async def list_providers(
    provider_type: Optional[str] = None,
    provider_specialty: Optional[str] = None,
    state: Optional[str] = None,
    limit: int = Query(50, le=500),
    offset: int = 0,
    current=Depends(require_any),
):
    q = supabase_admin.table("providers").select("*")
    if provider_type:
        q = q.eq("provider_type", provider_type)
    if provider_specialty:
        q = q.eq("provider_specialty", provider_specialty)
    if state:
        q = q.eq("state", state)
    return q.range(offset, offset + limit - 1).execute().data


@router.get("/{provider_id}", response_model=ProviderResponse)
async def get_provider(provider_id: int, current=Depends(require_any)):
    r = supabase_admin.table("providers").select("*").eq("id", provider_id).single().execute()
    if not r.data:
        raise HTTPException(404, "Prestataire introuvable")
    return r.data


@router.post("/", response_model=ProviderResponse, status_code=201)
async def create_provider(body: ProviderCreate, current=Depends(require_admin)):
    try:
        r = supabase_admin.table("providers").insert(body.model_dump()).execute()
        return r.data[0]
    except Exception as e:
        raise HTTPException(400, str(e))


@router.put("/{provider_id}", response_model=ProviderResponse)
async def update_provider(provider_id: int, body: ProviderCreate, current=Depends(require_admin)):
    r = supabase_admin.table("providers").update(body.model_dump()).eq("id", provider_id).execute()
    if not r.data:
        raise HTTPException(404, "Prestataire introuvable")
    return r.data[0]


@router.delete("/{provider_id}", status_code=204)
async def delete_provider(provider_id: int, current=Depends(require_admin)):
    supabase_admin.table("providers").delete().eq("id", provider_id).execute()


@router.post("/import/csv")
async def import_providers(
    file: UploadFile = File(..., description="CSV avec colonnes : hospital_id, provider_type, provider_specialty, city, state"),
    current=Depends(require_admin),
):
    """
    Importe des prestataires depuis un fichier CSV.

    **Colonne obligatoire** : hospital_id

    **Colonnes optionnelles** : provider_type, provider_specialty, city, state
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Seuls les fichiers .csv sont acceptés")
    content = await file.read()
    result = import_providers_csv(content)
    if "error" in result:
        raise HTTPException(422, result["error"])
    return result
