from pydantic import BaseModel, EmailStr
from typing import Optional, Literal
from datetime import date, datetime
from decimal import Decimal


# ══════════════════════════════════════════
#  AUTH
# ══════════════════════════════════════════

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: Literal["admin", "agent_assurance"]


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: str


# ══════════════════════════════════════════
#  PATIENTS
# ══════════════════════════════════════════

class PatientCreate(BaseModel):
    patient_external_id: int
    age: int
    gender: str
    city: Optional[str] = None
    state: Optional[str] = None


class PatientResponse(PatientCreate):
    id: int
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ══════════════════════════════════════════
#  PROVIDERS
# ══════════════════════════════════════════

class ProviderCreate(BaseModel):
    hospital_id: int
    provider_type: Optional[str] = None
    provider_specialty: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None


class ProviderResponse(ProviderCreate):
    id: int
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ══════════════════════════════════════════
#  POLICIES
# ══════════════════════════════════════════

class PolicyCreate(BaseModel):
    policy_number: str
    patient_id: int
    deductible_amount: Optional[Decimal] = None
    copay_amount: Optional[Decimal] = None
    expiration_date: date


class PolicyResponse(PolicyCreate):
    id: int
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ══════════════════════════════════════════
#  CLAIMS
# ══════════════════════════════════════════

class ClaimCreate(BaseModel):
    claim_external_id: int
    patient_id: int
    provider_id: int
    policy_id: int
    claim_date: date
    service_date: date
    claim_amount: Decimal
    # Snapshot patient
    patient_age: Optional[int] = None
    patient_gender: Optional[str] = None
    patient_city: Optional[str] = None
    patient_state: Optional[str] = None
    # Snapshot provider
    provider_type: Optional[str] = None
    provider_specialty: Optional[str] = None
    provider_city: Optional[str] = None
    provider_state: Optional[str] = None
    # Medical
    diagnosis_code: Optional[str] = None
    procedure_code: Optional[str] = None
    number_of_procedures: Optional[int] = None
    admission_type: Optional[str] = None
    discharge_type: Optional[str] = None
    length_of_stay_days: Optional[int] = None
    service_type: Optional[str] = None
    # Insurance
    deductible_amount: Optional[Decimal] = None
    copay_amount: Optional[Decimal] = None
    # Fraud
    previous_claims_patient: Optional[int] = None
    previous_claims_provider: Optional[int] = None
    provider_patient_distance_miles: Optional[Decimal] = None
    claim_submitted_late: Optional[bool] = None
    is_fraudulent: Optional[bool] = None


class ClaimResponse(ClaimCreate):
    id: int
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ══════════════════════════════════════════
#  FRAUD PREDICTIONS
# ══════════════════════════════════════════

class FraudPredictionCreate(BaseModel):
    claim_id: int
    fraud_score: Optional[Decimal] = None
    predicted_fraud: Optional[bool] = None
    confidence_score: Optional[Decimal] = None
    model_version: Optional[str] = None


class FraudPredictionResponse(FraudPredictionCreate):
    id: int
    prediction_date: Optional[datetime] = None

    class Config:
        from_attributes = True


# ══════════════════════════════════════════
#  ALERTS
# ══════════════════════════════════════════

class AlertCreate(BaseModel):
    claim_id: int
    alert_type: Optional[str] = None
    severity: Optional[str] = None
    status: str = "OPEN"


class AlertStatusUpdate(BaseModel):
    status: Literal["OPEN", "INVESTIGATING", "RESOLVED", "DISMISSED"]


class AlertResponse(AlertCreate):
    id: int
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ══════════════════════════════════════════
#  MODEL TRAINING LOGS
# ══════════════════════════════════════════

class TrainingLogCreate(BaseModel):
    model_name: str
    model_version: str
    accuracy_score: Optional[Decimal] = None
    precision_score: Optional[Decimal] = None
    recall_score: Optional[Decimal] = None
    f1_score: Optional[Decimal] = None
    dataset_size: Optional[int] = None


class TrainingLogResponse(TrainingLogCreate):
    id: int
    training_date: Optional[datetime] = None

    class Config:
        from_attributes = True
