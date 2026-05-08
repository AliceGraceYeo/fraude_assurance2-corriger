from supabase import create_client, Client
from core.config import settings

# Client public — respecte les RLS policies
supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)

# Client service — bypass RLS, réservé aux opérations backend sensibles
supabase_admin: Client = create_client(
    settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY
)
