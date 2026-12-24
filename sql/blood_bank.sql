CREATE DATABASE IF NOT EXISTS blood_bank;
USE blood_bank;

-- 1. Donors Table
CREATE TABLE IF NOT EXISTS donors (
    donor_id VARCHAR(20) PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    age INT NOT NULL CHECK (age >= 18 AND age <= 65),
    blood_group ENUM('O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+') NOT NULL,
    contact VARCHAR(20) NOT NULL UNIQUE,
    screening_status ENUM('Pending', 'Approved', 'Deferred') DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Donations History Table
CREATE TABLE IF NOT EXISTS donations (
    donation_id INT AUTO_INCREMENT PRIMARY KEY,
    donor_id VARCHAR(20) NOT NULL,
    donation_date DATE NOT NULL,
    volume_ml INT DEFAULT 450,
    staff_name VARCHAR(100) NOT NULL,
    FOREIGN KEY (donor_id) REFERENCES donors(donor_id) ON DELETE CASCADE
);

-- 3. Blood Units Table (Individual Unit Tracking for FEFO)
CREATE TABLE IF NOT EXISTS blood_units (
    unit_id VARCHAR(20) PRIMARY KEY,
    donor_id VARCHAR(20) NOT NULL,
    blood_group ENUM('O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+') NOT NULL,
    collection_date DATE NOT NULL,
    expiry_date DATE NOT NULL,
    status ENUM('Available', 'Reserved', 'Issued', 'Expired') DEFAULT 'Available',
    FOREIGN KEY (donor_id) REFERENCES donors(donor_id)
);

-- 4. Hospitals Table
CREATE TABLE IF NOT EXISTS hospitals (
    hospital_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    contact VARCHAR(20) NOT NULL,
    address VARCHAR(255) NOT NULL
);

-- 5. Blood Requests Table
CREATE TABLE IF NOT EXISTS blood_requests (
    request_id VARCHAR(20) PRIMARY KEY,
    hospital_id VARCHAR(20) NOT NULL,
    blood_group ENUM('O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+') NOT NULL,
    units_requested INT NOT NULL CHECK (units_requested > 0),
    priority ENUM('Emergency', 'Normal') NOT NULL DEFAULT 'Normal',
    status ENUM('Pending', 'Fulfilled', 'Partially Fulfilled', 'Cancelled') DEFAULT 'Pending',
    requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (hospital_id) REFERENCES hospitals(hospital_id)
);

-- 6. Allocations Table
CREATE TABLE IF NOT EXISTS allocations (
    allocation_id INT AUTO_INCREMENT PRIMARY KEY,
    request_id VARCHAR(20) NOT NULL,
    unit_id VARCHAR(20) NOT NULL,
    allocated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (request_id) REFERENCES blood_requests(request_id),
    FOREIGN KEY (unit_id) REFERENCES blood_units(unit_id)
);

-- 7. Audit Logs Table
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    action_type VARCHAR(50) NOT NULL,
    description TEXT NOT NULL,
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Sample Data for Testing
INSERT IGNORE INTO donors (donor_id, full_name, age, blood_group, contact, screening_status) VALUES
('D001', 'Aarav Sharma', 28, 'A+', '9876543210', 'Approved'),
('D002', 'Priya Nair', 24, 'O-', '9876543211', 'Approved'),
('D003', 'Rohan Verma', 32, 'O+', '9876543212', 'Approved'),
('D004', 'Sneha Rao', 29, 'B+', '9876543213', 'Approved'),
('D005', 'Vikram Patel', 35, 'AB+', '9876543214', 'Pending');

INSERT IGNORE INTO donations (donor_id, donation_date, volume_ml, staff_name) VALUES
('D001', CURDATE() - INTERVAL 35 DAY, 450, 'Nurse Kavya'),
('D001', CURDATE() - INTERVAL 10 DAY, 450, 'Nurse Meera'),
('D002', CURDATE() - INTERVAL 20 DAY, 450, 'Nurse Kavya'),
('D003', CURDATE() - INTERVAL 15 DAY, 450, 'Nurse Arjun'),
('D004', CURDATE() - INTERVAL 40 DAY, 450, 'Nurse Meera');

INSERT IGNORE INTO blood_units (unit_id, donor_id, blood_group, collection_date, expiry_date, status) VALUES
('U101', 'D001', 'A+', CURDATE() - INTERVAL 35 DAY, CURDATE() + INTERVAL 7 DAY, 'Available'),
('U102', 'D003', 'O+', CURDATE() - INTERVAL 15 DAY, CURDATE() + INTERVAL 27 DAY, 'Available'),
('U103', 'D001', 'A+', CURDATE() - INTERVAL 39 DAY, CURDATE() + INTERVAL 3 DAY, 'Available'),
('U104', 'D004', 'B+', CURDATE() - INTERVAL 45 DAY, CURDATE() - INTERVAL 3 DAY, 'Available'),
('U105', 'D002', 'O-', CURDATE() - INTERVAL 20 DAY, CURDATE() + INTERVAL 22 DAY, 'Available');

INSERT IGNORE INTO hospitals (hospital_id, name, contact, address) VALUES
('H001', 'City General Hospital', '080-22334455', 'MG Road, Bengaluru'),
('H002', 'St. Martha Emergency Center', '080-22445566', 'Jayanagar, Bengaluru');

INSERT IGNORE INTO blood_requests (request_id, hospital_id, blood_group, units_requested, priority, status) VALUES
('REQ001', 'H001', 'A+', 2, 'Emergency', 'Pending'),
('REQ002', 'H002', 'B+', 1, 'Normal', 'Pending'); 

USE blood_bank;
SHOW TABLES;
SELECT COUNT(*) AS donors FROM donors;
SELECT unit_id, blood_group, expiry_date, status FROM blood_units ORDER BY expiry_date;
SELECT request_id, blood_group, units_requested, priority, status FROM blood_requests;

SELECT * FROM donors ;
SELECT * FROM blood_requests; 

USE blood_bank;

-- 1. Move any existing 'Partially Fulfilled' rows to a valid status first
UPDATE blood_requests
SET status = 'Pending'
WHERE status = 'Partially Fulfilled';

-- 2. Remove 'Partially Fulfilled' from the ENUM definition
ALTER TABLE blood_requests
MODIFY COLUMN status ENUM('Pending', 'Fulfilled', 'Cancelled') NOT NULL DEFAULT 'Pending';
