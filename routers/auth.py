from fastapi import APIRouter, HTTPException
from schemas.schemas import LoginRequest, RegisterRequest, LoginResponse
from services.supabase_client import supabase, supabase_admin

router = APIRouter(prefix="/auth", tags=["🔐 Authentification"])


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest):
    """
    Connexion admin ou agent_assurance.
    Retourne un JWT à placer dans : Authorization: Bearer <token>
    """
    try:
        resp = supabase.auth.sign_in_with_password(
            {"email": body.email, "password": body.password}
        )
        session = resp.session
        user_id = str(resp.user.id)

        profile = (
            supabase.table("profiles")
            .select("role, full_name")
            .eq("id", user_id)
            .single()
            .execute()
        )
        if not profile.data:
            raise HTTPException(status_code=404, detail="Profil introuvable")

        return LoginResponse(
            access_token=session.access_token,
            role=profile.data["role"],
            full_name=profile.data["full_name"],
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect")


@router.post("/register", status_code=201)
async def register(body: RegisterRequest):
    """
    Crée un compte (admin ou agent_assurance).
    La confirmation email est bypassée côté serveur.
    """
    try:
        auth_resp = supabase_admin.auth.admin.create_user(
            {"email": body.email, "password": body.password, "email_confirm": True}
        )
        user_id = str(auth_resp.user.id)

        supabase_admin.table("profiles").insert(
            {
                "id": user_id,
                "email": body.email,
                "role": body.role,
                "full_name": body.full_name,
            }
        ).execute()

        return {"message": "Compte créé", "user_id": user_id, "role": body.role}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/logout")
async def logout():
    try:
        supabase.auth.sign_out()
    except Exception:
        pass
    return {"message": "Déconnecté"}
