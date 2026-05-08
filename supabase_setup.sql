CREATE TABLE patients (
    id SERIAL PRIMARY KEY,
    patient_external_id BIGINT UNIQUE NOT NULL,
    age INT NOT NULL,
    gender VARCHAR(20) NOT NULL,
    city VARCHAR(100),
    state VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE providers (
    id SERIAL PRIMARY KEY,
    hospital_id BIGINT UNIQUE NOT NULL,
    provider_type VARCHAR(100),
    provider_specialty VARCHAR(100),
    city VARCHAR(100),
    state VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE policies (
    id SERIAL PRIMARY KEY,
    policy_number VARCHAR(50) UNIQUE NOT NULL,
    patient_id INT REFERENCES patients(id),
    deductible_amount DECIMAL(15,2),
    copay_amount DECIMAL(15,2),
    expiration_date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE claims (
    id SERIAL PRIMARY KEY,
    claim_external_id BIGINT UNIQUE NOT NULL,
    patient_id INT REFERENCES patients(id),
    provider_id INT REFERENCES providers(id),
    policy_id INT REFERENCES policies(id),
    claim_date DATE NOT NULL,
    service_date DATE NOT NULL,
    claim_amount DECIMAL(15,2) NOT NULL,
    -- Snapshot patient data
    patient_age INT,
    patient_gender VARCHAR(20),
    patient_city VARCHAR(100),
    patient_state VARCHAR(100),
    -- Snapshot provider data
    provider_type VARCHAR(100),
    provider_specialty VARCHAR(100),
    provider_city VARCHAR(100),
    provider_state VARCHAR(100),
    -- Medical information
    diagnosis_code VARCHAR(20),
    procedure_code VARCHAR(20),
    number_of_procedures INT,
    admission_type VARCHAR(100),
    discharge_type VARCHAR(100),
    length_of_stay_days INT,
    service_type VARCHAR(100),
    -- Insurance information
    deductible_amount DECIMAL(15,2),
    copay_amount DECIMAL(15,2),
    -- Fraud features
    previous_claims_patient INT,
    previous_claims_provider INT,
    provider_patient_distance_miles DECIMAL(10,2),
    claim_submitted_late BOOLEAN,
    is_fraudulent BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE fraud_predictions (
    id SERIAL PRIMARY KEY,
    claim_id INT REFERENCES claims(id),
    fraud_score DECIMAL(5,2),
    predicted_fraud BOOLEAN,
    confidence_score DECIMAL(5,2),
    model_version VARCHAR(50),
    prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE alerts (
    id SERIAL PRIMARY KEY,
    claim_id INT REFERENCES claims(id),
    alert_type VARCHAR(100),
    severity VARCHAR(50),
    status VARCHAR(50) DEFAULT 'OPEN',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE model_training_logs (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(100),
    model_version VARCHAR(50),
    accuracy_score DECIMAL(5,2),
    precision_score DECIMAL(5,2),
    recall_score DECIMAL(5,2),
    f1_score DECIMAL(5,2),
    dataset_size INT,
    training_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
