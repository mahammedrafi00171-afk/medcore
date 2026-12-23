-- Intelligent Patient Registration Agent - MySQL Database Schema
-- Database: healthcare_db

CREATE DATABASE IF NOT EXISTS healthcare_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE healthcare_db;

-- 1. Users (Hospital Staff & Admins)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(64) NOT NULL,
    email VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role ENUM('admin', 'staff', 'doctor') NOT NULL DEFAULT 'staff',
    department VARCHAR(100) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_users_username UNIQUE (username),
    CONSTRAINT uq_users_email UNIQUE (email),
    INDEX idx_users_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Patients (Digital Patient Profiles)
CREATE TABLE IF NOT EXISTS patients (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id VARCHAR(20) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    date_of_birth DATE NOT NULL,
    age INT NOT NULL,
    gender VARCHAR(32) NOT NULL,
    mobile_number VARCHAR(20) NOT NULL,
    email VARCHAR(255) NOT NULL,
    address TEXT NOT NULL,
    emergency_contact VARCHAR(150) NOT NULL,
    blood_group VARCHAR(8) NULL,
    registration_date DATE NOT NULL,
    registration_status ENUM('Active', 'Pending Review', 'Verified', 'Inactive') NOT NULL DEFAULT 'Active',
    created_by_id INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_patients_patient_id UNIQUE (patient_id),
    CONSTRAINT fk_patients_created_by FOREIGN KEY (created_by_id)
        REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_patients_full_name (full_name),
    INDEX idx_patients_dob (date_of_birth),
    INDEX idx_patients_mobile (mobile_number),
    INDEX idx_patients_email (email),
    INDEX idx_patients_reg_date (registration_date),
    INDEX idx_patients_status (registration_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Duplicate Review Logs (Staff review audit trail for possible duplicates)
CREATE TABLE IF NOT EXISTS duplicate_review_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    candidate_name VARCHAR(150) NOT NULL,
    candidate_dob DATE NOT NULL,
    candidate_mobile VARCHAR(20) NOT NULL,
    candidate_email VARCHAR(255) NOT NULL,
    matched_patient_id INT NOT NULL,
    created_patient_id INT NULL,
    similarity_score DECIMAL(5,2) NOT NULL,
    match_reasons TEXT NOT NULL,
    decision ENUM('pending', 'new_patient_confirmed', 'existing_patient_confirmed') NOT NULL DEFAULT 'pending',
    reviewed_by_id INT NULL,
    notes TEXT NULL,
    reviewed_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_dup_matched_patient FOREIGN KEY (matched_patient_id)
        REFERENCES patients(id) ON DELETE CASCADE,
    CONSTRAINT fk_dup_created_patient FOREIGN KEY (created_patient_id)
        REFERENCES patients(id) ON DELETE SET NULL,
    CONSTRAINT fk_dup_reviewed_by FOREIGN KEY (reviewed_by_id)
        REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_dup_decision (decision),
    INDEX idx_dup_created_at (created_at),
    INDEX idx_dup_matched_patient (matched_patient_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Registration Logs (Non-PII operational audit trail)
CREATE TABLE IF NOT EXISTS registration_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NULL,
    patient_code VARCHAR(20) NULL,
    action VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'success',
    performed_by_id INT NULL,
    details VARCHAR(500) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_reg_patient FOREIGN KEY (patient_id)
        REFERENCES patients(id) ON DELETE SET NULL,
    CONSTRAINT fk_reg_performed_by FOREIGN KEY (performed_by_id)
        REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_reg_action (action),
    INDEX idx_reg_created_at (created_at),
    INDEX idx_reg_patient_code (patient_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Atomic Patient ID Sequence Table (Concurrency-safe PAT-YYYY-NNNN generation)
CREATE TABLE IF NOT EXISTS patient_id_sequences (
    reg_year INT PRIMARY KEY,
    last_sequence INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
