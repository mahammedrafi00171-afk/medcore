-- Intelligent Patient Registration Agent - Sample Fictional Seed Data
-- All patient records and staff credentials below are 100% fictional test data.

USE healthcare_db;

-- Seed Staff Users
-- Default passwords:
--   admin: Admin@1234
--   registrar: Staff@1234
--   dr.mehta: Doctor@1234
-- Note: database/setup_db.py hashes passwords dynamically using bcrypt.
-- The hashes below are valid bcrypt ($2b$12$) hashes for the default fictional passwords.
INSERT INTO users (username, email, full_name, hashed_password, role, department, is_active)
VALUES
    ('admin', 'admin@medcore-hospital.example', 'Dr. Kavita Rao', '$2b$12$uDpIyz8Z9tb/cBdzr3v3MexIBBMWfQ9UfhuZea0XAyCnEzDDbjPQC', 'admin', 'Hospital Administration', TRUE),
    ('registrar', 'registrar@medcore-hospital.example', 'Arjun Nair', '$2b$12$eJAmywfC2xai.4Oq1eU7wucXk3gAqKvZbjOZJMYIqzwYDyYlwfkzC', 'staff', 'Front Desk Registration', TRUE),
    ('dr.mehta', 'mehta@medcore-hospital.example', 'Dr. Rohan Mehta', '$2b$12$bEkk7I0EdvCRWmAlmOObEu1H1bj/QZolK5/6Y.gQ6bkwXi37L42xy', 'doctor', 'Internal Medicine', TRUE)
ON DUPLICATE KEY UPDATE
    full_name = VALUES(full_name),
    role = VALUES(role),
    department = VALUES(department);

-- Seed Fictional Patients
INSERT INTO patients (
    patient_id, full_name, date_of_birth, age, gender, mobile_number, email,
    address, emergency_contact, blood_group, registration_date, registration_status, created_by_id
)
VALUES
    ('PAT-2026-0001', 'Aarav Sharma', '1991-05-14', 35, 'Male', '+919876543210', 'aarav.sharma@example.com',
     '142 Indiranagar 100ft Road, Bengaluru, Karnataka 560038', 'Meera Sharma (+919876543211)', 'O+', CURDATE(), 'Verified', 2),
    ('PAT-2026-0002', 'Priya Menon', '1988-11-23', 38, 'Female', '+919811223344', 'priya.menon@example.com',
     '28 Marine Drive, Kochi, Kerala 682031', 'Suresh Menon (+919811223345)', 'A+', CURDATE(), 'Active', 2),
    ('PAT-2026-0003', 'Vikramaditya Kulkarni', '1975-03-09', 51, 'Male', '+919765432109', 'vikram.kulkarni@example.com',
     '75FC Road, Shivajinagar, Pune, Maharashtra 411004', 'Anjali Kulkarni (+919765432108)', 'B+', DATE_SUB(CURDATE(), INTERVAL 1 DAY), 'Verified', 2),
    ('PAT-2026-0004', 'Neha Gupta', '1996-08-19', 30, 'Female', '+919900112233', 'neha.gupta@example.com',
     '19 Park Street, Salt Lake Sector V, Kolkata, West Bengal 700091', 'Rajesh Gupta (+919900112234)', 'AB+', DATE_SUB(CURDATE(), INTERVAL 2 DAY), 'Active', 2),
    ('PAT-2026-0005', 'Daniel Fernandes', '1983-01-30', 43, 'Male', '+919822334455', 'daniel.fernandes@example.com',
     '504 Bandra West, Hill Road, Mumbai, Maharashtra 400050', 'Clara Fernandes (+919822334456)', 'O-', DATE_SUB(CURDATE(), INTERVAL 3 DAY), 'Verified', 1),
    ('PAT-2026-0006', 'Sneha Reddy', '2001-07-12', 25, 'Female', '+919849012345', 'sneha.reddy@example.com',
     '88 Jubilee Hills Road No 36, Hyderabad, Telangana 500033', 'Kiran Reddy (+919849012346)', 'B-', DATE_SUB(CURDATE(), INTERVAL 4 DAY), 'Active', 2),
    ('PAT-2026-0007', 'Mohammed Faizan', '1969-12-02', 57, 'Male', '+919911223300', 'faizan.m@example.com',
     '12 Hazratganj Marg, Lucknow, Uttar Pradesh 226001', 'Zoya Faizan (+919911223301)', 'A-', DATE_SUB(CURDATE(), INTERVAL 5 DAY), 'Pending Review', 2)
ON DUPLICATE KEY UPDATE
    full_name = VALUES(full_name);

-- Initialize Sequence Counter for 2026
INSERT INTO patient_id_sequences (reg_year, last_sequence)
VALUES (2026, 7)
ON DUPLICATE KEY UPDATE
    last_sequence = GREATEST(last_sequence, 7);

-- Sample Registration Audit Logs (Non-PII)
INSERT INTO registration_logs (patient_id, patient_code, action, status, performed_by_id, details)
VALUES
    (1, 'PAT-2026-0001', 'registered', 'success', 2, 'Initial digital profile created via registration portal'),
    (2, 'PAT-2026-0002', 'ai_assisted_registration', 'success', 2, 'Profile collected via AI assistant and confirmed by staff'),
    (3, 'PAT-2026-0003', 'registered', 'success', 2, 'Initial digital profile created via registration portal'),
    (7, 'PAT-2026-0007', 'duplicate_flagged', 'flagged', 2, 'Flagged for secondary identity verification');
