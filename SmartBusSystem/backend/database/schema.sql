-- ============================================================
-- Smart Bus Automated Attendance & Tracking System
-- Database Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS smart_bus_db;
USE smart_bus_db;

-- ------------------------------------------------------------
-- Table: drivers
-- Stores driver profile and credential information
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS drivers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    employee_id VARCHAR(50) UNIQUE NOT NULL,
    phone VARCHAR(15),
    license_number VARCHAR(50),
    photo_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- Table: conductors
-- Stores conductor profile and credential information
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS conductors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    employee_id VARCHAR(50) UNIQUE NOT NULL,
    phone VARCHAR(15),
    photo_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- Table: buses
-- Maps each bus to assigned driver, conductor, and plate
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS buses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    bus_number VARCHAR(20) UNIQUE NOT NULL,
    plate_number VARCHAR(20) UNIQUE NOT NULL,
    driver_id INT,
    conductor_id INT,
    route VARCHAR(100),
    status ENUM('active', 'inactive', 'maintenance') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (driver_id) REFERENCES drivers(id) ON DELETE SET NULL,
    FOREIGN KEY (conductor_id) REFERENCES conductors(id) ON DELETE SET NULL
);

-- ------------------------------------------------------------
-- Table: attendance
-- Tracks IN/OUT attendance events per bus per day
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS attendance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    bus_id INT NOT NULL,
    plate_number VARCHAR(20) NOT NULL,
    driver_id INT,
    conductor_id INT,
    status ENUM('IN', 'OUT') NOT NULL,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    date DATE GENERATED ALWAYS AS (DATE(detected_at)) STORED,
    confidence_score FLOAT DEFAULT 0.0,
    image_path VARCHAR(255),
    FOREIGN KEY (bus_id) REFERENCES buses(id),
    FOREIGN KEY (driver_id) REFERENCES drivers(id),
    FOREIGN KEY (conductor_id) REFERENCES conductors(id)
);

-- ------------------------------------------------------------
-- Table: location_logs
-- Stores GPS coordinates sent from driver's mobile phone
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS location_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    bus_id INT NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    speed FLOAT DEFAULT 0.0,           -- speed in km/h
    heading FLOAT DEFAULT 0.0,         -- bearing in degrees
    accuracy FLOAT DEFAULT 0.0,        -- GPS accuracy in meters
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (bus_id) REFERENCES buses(id)
);

-- ------------------------------------------------------------
-- Indexes for performance
-- ------------------------------------------------------------
CREATE INDEX idx_attendance_plate ON attendance(plate_number);
CREATE INDEX idx_attendance_date ON attendance(date);
CREATE INDEX idx_location_bus_time ON location_logs(bus_id, logged_at);

-- ============================================================
-- Sample Data
-- ============================================================

-- Sample Drivers
INSERT INTO drivers (name, employee_id, phone, license_number) VALUES
('Rajesh Kumar', 'DRV001', '9876543210', 'TN01-20230001'),
('Suresh Babu',  'DRV002', '9876543211', 'TN01-20230002'),
('Mohan Raj',    'DRV003', '9876543212', 'TN01-20230003');

-- Sample Conductors
INSERT INTO conductors (name, employee_id, phone) VALUES
('Anand Vel',   'CON001', '9800001111'),
('Mani Kumar',  'CON002', '9800002222'),
('Vijay Anand', 'CON003', '9800003333');

-- Sample Buses
INSERT INTO buses (bus_number, plate_number, driver_id, conductor_id, route) VALUES
('BUS-101', 'TN01AB1234', 1, 1, 'Chennai Central - Tambaram'),
('BUS-102', 'TN01CD5678', 2, 2, 'Koyambedu - Sholinganallur'),
('BUS-103', 'TN01EF9012', 3, 3, 'Anna Nagar - OMR');

-- ============================================================
-- Useful Queries
-- ============================================================

-- 1. Get today's attendance with driver and conductor info
-- SELECT a.id, b.bus_number, b.plate_number, d.name AS driver, c.name AS conductor,
--        a.status, a.detected_at
-- FROM attendance a
-- JOIN buses b ON a.bus_id = b.id
-- LEFT JOIN drivers d ON a.driver_id = d.id
-- LEFT JOIN conductors c ON a.conductor_id = c.id
-- WHERE a.date = CURDATE()
-- ORDER BY a.detected_at DESC;

-- 2. Latest location of each bus
-- SELECT b.bus_number, b.plate_number, ll.latitude, ll.longitude, ll.logged_at
-- FROM location_logs ll
-- JOIN buses b ON ll.bus_id = b.id
-- WHERE ll.id = (SELECT MAX(id) FROM location_logs WHERE bus_id = ll.bus_id);
