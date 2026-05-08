"""
Service d'import CSV pour toutes les tables.
Chaque fonction lit un DataFrame pandas et insère par batch dans Supabase.
"""
import pandas as pd
import io
from typing import Tuple
from services.supabase_client import supabase_admin


BATCH_SIZE = 500  # Nombre de lignes insérées par appel Supabase


def _df_to_records(df: pd.DataFrame) -> list:
    """Convertit un DataFrame en liste de dicts propres (NaN → None)."""
    return [
        {k: (None if pd.isna(v) else v) for k, v in row.items()}
        for row in df.to_dict(orient="records")
    ]


def _insert_batches(table: str, records: list) -> Tuple[int, list]:
    """Insère des enregistrements par batch et retourne (nb_insérés, erreurs)."""
    inserted = 0
    errors = []
    for i in range(0, len(records), BATCH_SIZE):
        batch = records[i: i + BATCH_SIZE]
        try:
            supabase_admin.table(table).insert(batch).execute()
            inserted += len(batch)
        except Exception as e:
            errors.append(f"Batch {i//BATCH_SIZE + 1} : {str(e)}")
    return inserted, errors


# ─────────────────────────────────────────
#  PATIENTS
# ─────────────────────────────────────────
PATIENTS_COLUMNS = {
    "patient_external_id": "int64",
    "age": "int64",
    "gender": "str",
    "city": "str",
    "state": "str",
}

def import_patients_csv(content: bytes) -> dict:
    df = pd.read_csv(io.BytesIO(content))
    missing = [c for c in ["patient_external_id", "age", "gender"] if c not in df.columns]
    if missing:
        return {"error": f"Colonnes obligatoires manquantes : {missing}"}

    df = df[[c for c in PATIENTS_COLUMNS if c in df.columns]]
    df["patient_external_id"] = pd.to_numeric(df["patient_external_id"], errors="coerce")
    df["age"] = pd.to_numeric(df["age"], errors="coerce")
    df.dropna(subset=["patient_external_id", "age", "gender"], inplace=True)
    df["patient_external_id"] = df["patient_external_id"].astype(int)
    df["age"] = df["age"].astype(int)

    records = _df_to_records(df)
    inserted, errors = _insert_batches("patients", records)
    return {"table": "patients", "total_rows": len(df), "inserted": inserted, "errors": errors}


# ─────────────────────────────────────────
#  PROVIDERS
# ─────────────────────────────────────────
PROVIDERS_COLUMNS = {
    "hospital_id": "int64",
    "provider_type": "str",
    "provider_specialty": "str",
    "city": "str",
    "state": "str",
}

def import_providers_csv(content: bytes) -> dict:
    df = pd.read_csv(io.BytesIO(content))
    if "hospital_id" not in df.columns:
        return {"error": "Colonne obligatoire manquante : hospital_id"}

    df = df[[c for c in PROVIDERS_COLUMNS if c in df.columns]]
    df["hospital_id"] = pd.to_numeric(df["hospital_id"], errors="coerce")
    df.dropna(subset=["hospital_id"], inplace=True)
    df["hospital_id"] = df["hospital_id"].astype(int)

    records = _df_to_records(df)
    inserted, errors = _insert_batches("providers", records)
    return {"table": "providers", "total_rows": len(df), "inserted": inserted, "errors": errors}


# ─────────────────────────────────────────
#  POLICIES
# ─────────────────────────────────────────
POLICIES_COLUMNS = {
    "policy_number": "str",
    "patient_id": "int64",
    "deductible_amount": "float",
    "copay_amount": "float",
    "expiration_date": "str",
}

def import_policies_csv(content: bytes) -> dict:
    df = pd.read_csv(io.BytesIO(content))
    missing = [c for c in ["policy_number", "expiration_date"] if c not in df.columns]
    if missing:
        return {"error": f"Colonnes obligatoires manquantes : {missing}"}

    df = df[[c for c in POLICIES_COLUMNS if c in df.columns]]
    df["expiration_date"] = pd.to_datetime(df["expiration_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df.dropna(subset=["policy_number", "expiration_date"], inplace=True)

    records = _df_to_records(df)
    inserted, errors = _insert_batches("policies", records)
    return {"table": "policies", "total_rows": len(df), "inserted": inserted, "errors": errors}


# ─────────────────────────────────────────
#  CLAIMS
# ─────────────────────────────────────────
CLAIMS_REQUIRED = ["claim_external_id", "claim_date", "service_date", "claim_amount"]
CLAIMS_DATES = ["claim_date", "service_date"]
CLAIMS_BOOLEANS = ["claim_submitted_late", "is_fraudulent"]
CLAIMS_NUMERICS = [
    "claim_external_id", "patient_id", "provider_id", "policy_id",
    "claim_amount", "patient_age", "number_of_procedures",
    "length_of_stay_days", "deductible_amount", "copay_amount",
    "previous_claims_patient", "previous_claims_provider",
    "provider_patient_distance_miles",
]

def import_claims_csv(content: bytes) -> dict:
    df = pd.read_csv(io.BytesIO(content))
    missing = [c for c in CLAIMS_REQUIRED if c not in df.columns]
    if missing:
        return {"error": f"Colonnes obligatoires manquantes : {missing}"}

    # Dates
    for col in CLAIMS_DATES:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.strftime("%Y-%m-%d")

    # Numériques
    for col in CLAIMS_NUMERICS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Booléens — accepte True/False, 1/0, "yes"/"no"
    for col in CLAIMS_BOOLEANS:
        if col in df.columns:
            df[col] = df[col].map(
                lambda x: True if str(x).strip().lower() in ("true", "1", "yes") else
                          False if str(x).strip().lower() in ("false", "0", "no") else None
            )

    df.dropna(subset=CLAIMS_REQUIRED, inplace=True)
    df["claim_external_id"] = df["claim_external_id"].astype(int)

    records = _df_to_records(df)
    inserted, errors = _insert_batches("claims", records)
    return {"table": "claims", "total_rows": len(df), "inserted": inserted, "errors": errors}


# ─────────────────────────────────────────
#  FRAUD PREDICTIONS
# ─────────────────────────────────────────
def import_predictions_csv(content: bytes) -> dict:
    df = pd.read_csv(io.BytesIO(content))
    if "claim_id" not in df.columns:
        return {"error": "Colonne obligatoire manquante : claim_id"}

    for col in ["fraud_score", "confidence_score", "claim_id"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "predicted_fraud" in df.columns:
        df["predicted_fraud"] = df["predicted_fraud"].map(
            lambda x: True if str(x).strip().lower() in ("true", "1", "yes") else
                      False if str(x).strip().lower() in ("false", "0", "no") else None
        )

    df.dropna(subset=["claim_id"], inplace=True)
    df["claim_id"] = df["claim_id"].astype(int)

    records = _df_to_records(df)
    inserted, errors = _insert_batches("fraud_predictions", records)
    return {"table": "fraud_predictions", "total_rows": len(df), "inserted": inserted, "errors": errors}


# ─────────────────────────────────────────
#  ALERTS
# ─────────────────────────────────────────
def import_alerts_csv(content: bytes) -> dict:
    df = pd.read_csv(io.BytesIO(content))
    if "claim_id" not in df.columns:
        return {"error": "Colonne obligatoire manquante : claim_id"}

    df["claim_id"] = pd.to_numeric(df["claim_id"], errors="coerce")
    df.dropna(subset=["claim_id"], inplace=True)
    df["claim_id"] = df["claim_id"].astype(int)

    if "status" not in df.columns:
        df["status"] = "OPEN"

    records = _df_to_records(df)
    inserted, errors = _insert_batches("alerts", records)
    return {"table": "alerts", "total_rows": len(df), "inserted": inserted, "errors": errors}


# ─────────────────────────────────────────
#  MODEL TRAINING LOGS
# ─────────────────────────────────────────
def import_training_logs_csv(content: bytes) -> dict:
    df = pd.read_csv(io.BytesIO(content))
    missing = [c for c in ["model_name", "model_version"] if c not in df.columns]
    if missing:
        return {"error": f"Colonnes obligatoires manquantes : {missing}"}

    for col in ["accuracy_score", "precision_score", "recall_score", "f1_score", "dataset_size"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    records = _df_to_records(df)
    inserted, errors = _insert_batches("model_training_logs", records)
    return {"table": "model_training_logs", "total_rows": len(df), "inserted": inserted, "errors": errors}
