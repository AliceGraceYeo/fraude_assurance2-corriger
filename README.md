# 🛡️ Insurance Fraud Detection API

Backend FastAPI + Supabase pour la détection de fraude dans le secteur de l'assurance.

---

## 📁 Structure du projet

```
insurance_fraud_api/
├── main.py                        # Point d'entrée FastAPI
├── requirements.txt
├── .env.example                   # Variables d'environnement (à copier en .env)
├── supabase_setup.sql             # Script SQL à exécuter dans Supabase
├── core/
│   ├── config.py                  # Chargement des variables d'environnement
│   └── security.py                # Guards JWT et rôles
├── schemas/
│   └── schemas.py                 # Modèles Pydantic (validation des données)
├── services/
│   ├── supabase_client.py         # Clients Supabase (public + admin)
│   └── csv_import.py              # Logique d'import CSV pour toutes les tables
└── routers/
    ├── auth.py                    # Login / Register / Logout
    ├── patients.py                # CRUD + import CSV patients
    ├── providers.py               # CRUD + import CSV prestataires
    ├── policies.py                # CRUD + import CSV polices
    ├── claims.py                  # CRUD + import CSV sinistres
    ├── predictions.py             # CRUD + import CSV prédictions ML
    ├── alerts.py                  # CRUD + import CSV alertes
    ├── training_logs.py           # CRUD + import CSV logs ML
    └── dashboard.py               # Statistiques et analytics
```

---

## 🚀 Installation et lancement

### 1. Copier et remplir le fichier .env
```bash
cp .env.example .env
# Remplis SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY, JWT_SECRET
```

### 2. Configurer Supabase
Dans le **SQL Editor** de ton projet Supabase, exécute `supabase_setup.sql`.

### 3. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 4. Lancer le serveur
```bash
uvicorn main:app --reload
```

### 5. Tester
Ouvre **http://localhost:8000/docs** pour l'interface Swagger interactive.

---

## 🔐 Authentification

### Créer un compte
```
POST /auth/register
{
  "email": "admin@example.com",
  "password": "motdepasse",
  "full_name": "Alice Martin",
  "role": "admin"
}
```

### Se connecter
```
POST /auth/login
{
  "email": "admin@example.com",
  "password": "motdepasse"
}
→ Retourne : access_token
```

### Utiliser le token
Dans Swagger : clique sur **Authorize** → colle le token.

Dans une requête HTTP :
```
Authorization: Bearer <access_token>
```

---

## 👥 Rôles et permissions

| Endpoint | admin | agent_assurance |
|---|:---:|:---:|
| Lecture (GET) toutes tables | ✅ | ✅ |
| Créer sinistre / police | ✅ | ✅ |
| Mettre à jour statut alerte | ✅ | ✅ |
| Créer / modifier / supprimer | ✅ | ❌ |
| Import CSV | ✅ | ❌ |
| Marquer fraude manuellement | ✅ | ❌ |
| Top prestataires frauduleux | ✅ | ❌ |

---

## 📤 Import CSV

Chaque table a un endpoint d'import :

| Table | Endpoint | Colonnes obligatoires |
|---|---|---|
| patients | `POST /patients/import/csv` | patient_external_id, age, gender |
| providers | `POST /providers/import/csv` | hospital_id |
| policies | `POST /policies/import/csv` | policy_number, expiration_date |
| claims | `POST /claims/import/csv` | claim_external_id, claim_date, service_date, claim_amount |
| predictions | `POST /predictions/import/csv` | claim_id |
| alerts | `POST /alerts/import/csv` | claim_id |
| training_logs | `POST /training-logs/import/csv` | model_name, model_version |

**Format dates** : YYYY-MM-DD recommandé.

**Format booléens** : true/false, 1/0, yes/no.

---

## 📈 Dashboard

| Endpoint | Description | Rôle |
|---|---|---|
| `GET /dashboard/stats` | Statistiques globales | Tous |
| `GET /dashboard/alerts-by-severity` | Alertes par sévérité | Tous |
| `GET /dashboard/fraud-by-service-type` | Fraude par service médical | Tous |
| `GET /dashboard/top-fraudulent-providers` | Top prestataires frauduleux | Admin |
| `GET /dashboard/model-performance` | Évolution des modèles ML | Tous |
