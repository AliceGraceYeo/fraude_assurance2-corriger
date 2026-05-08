from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from services.supabase_client import supabase

bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    """Valide le JWT Supabase et retourne l'utilisateur avec son profil (rôle)."""
    token = credentials.credentials
    try:
        response = supabase.auth.get_user(token)
        user = response.user
        if not user:
            raise HTTPException(status_code=401, detail="Token invalide ou expiré")

        profile = (
            supabase.table("profiles")
            .select("id, email, role, full_name")
            .eq("id", str(user.id))
            .single()
            .execute()
        )
        if not profile.data:
            raise HTTPException(status_code=401, detail="Profil introuvable")

        return {"user": user, "profile": profile.data, "token": token}

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Non authentifié")


async def require_admin(current=Depends(get_current_user)):
    """Réservé aux administrateurs."""
    if current["profile"]["role"] != "admin":
        raise HTTPException(status_code=403, detail="Réservé aux administrateurs")
    return current


async def require_any(current=Depends(get_current_user)):
    """Autorise admin et agent_assurance."""
    if current["profile"]["role"] not in ("admin", "agent_assurance"):
        raise HTTPException(status_code=403, detail="Accès non autorisé")
    return current
