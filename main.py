from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import auth, patients, providers, policies, claims, predictions, alerts, training_logs, dashboard

app = FastAPI(
    title="🛡️ Insurance Fraud Detection API",
    description="""
## Système de détection de fraude dans le secteur de l'assurance

### Authentification
Toutes les routes (sauf `/auth/login` et `/auth/register`) nécessitent un JWT Supabase.

Envoie le token dans le header :
```
Authorization: Bearer <ton_access_token>
```

### Rôles
| Rôle | Droits |
|---|---|
| `admin` | Accès complet — CRUD, import CSV, dashboard avancé |
| `agent_assurance` | Lecture, soumission sinistres, mise à jour alertes |

### Import CSV
Chaque table dispose d'un endpoint `POST /{table}/import/csv` pour importer en masse.
""",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # Restreindre en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── ROUTERS ─────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(providers.router)
app.include_router(policies.router)
app.include_router(claims.router)
app.include_router(predictions.router)
app.include_router(alerts.router)
app.include_router(training_logs.router)
app.include_router(dashboard.router)


# ─── HEALTH CHECK ─────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
def root():
    return {
        "status": "ok",
        "app": "Insurance Fraud Detection API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}
