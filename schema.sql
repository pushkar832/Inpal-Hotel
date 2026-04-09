-- Schema for Inpal Hotel Management (minimal required columns)
PRAGMA foreign_keys = ON;

-- Rooms
DROP TABLE IF EXISTS rooms;
CREATE TABLE rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_number TEXT UNIQUE NOT NULL,
    floor INTEGER,
    category TEXT,
    status TEXT DEFAULT 'Vacant',
    rate_per_night REAL DEFAULT 0
);

-- Guests
DROP TABLE IF EXISTS guests;
CREATE TABLE guests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    id_type TEXT,
    id_number TEXT,
    address TEXT
);

-- Staff
DROP TABLE IF EXISTS staff;
CREATE TABLE staff (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT,
    phone TEXT,
    shift TEXT,
    active INTEGER DEFAULT 1
);

-- Reservations
DROP TABLE IF EXISTS reservations;
CREATE TABLE reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id INTEGER NOT NULL,
    room_id INTEGER NOT NULL,
    check_in_date TEXT,
    check_out_date TEXT,
    actual_check_in TEXT,
    actual_check_out TEXT,
    adults INTEGER DEFAULT 1,
    children INTEGER DEFAULT 0,
    status TEXT DEFAULT 'Confirmed',
    payment_status TEXT DEFAULT 'Pending',
    special_requests TEXT,
    FOREIGN KEY (guest_id) REFERENCES guests(id) ON DELETE CASCADE,
    FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
);

-- Invoices
DROP TABLE IF EXISTS invoices;
CREATE TABLE invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL,
    room_charges REAL DEFAULT 0,
    fb_charges REAL DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (reservation_id) REFERENCES reservations(id) ON DELETE CASCADE
);

-- Housekeeping tasks
DROP TABLE IF EXISTS housekeeping_tasks;
CREATE TABLE housekeeping_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id INTEGER,
    area TEXT,
    task_type TEXT,
    description TEXT,
    assigned_to INTEGER,
    priority TEXT DEFAULT 'Normal',
    status TEXT DEFAULT 'Pending',
    due_by TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    completed_at TEXT,
    FOREIGN KEY (room_id) REFERENCES rooms(id),
    FOREIGN KEY (assigned_to) REFERENCES staff(id)
);

-- Maintenance requests
DROP TABLE IF EXISTS maintenance_requests;
CREATE TABLE maintenance_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id INTEGER,
    area TEXT,
    issue TEXT NOT NULL,
    reported_by INTEGER,
    assigned_to INTEGER,
    priority TEXT DEFAULT 'Normal',
    status TEXT DEFAULT 'Open',
    created_at TEXT DEFAULT (datetime('now')),
    resolved_at TEXT,
    FOREIGN KEY (room_id) REFERENCES rooms(id),
    FOREIGN KEY (reported_by) REFERENCES staff(id),
    FOREIGN KEY (assigned_to) REFERENCES staff(id)
);

-- Revenue & expenses
DROP TABLE IF EXISTS revenue_entries;
CREATE TABLE revenue_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT,
    amount REAL DEFAULT 0,
    entry_date TEXT DEFAULT (date('now')),
    notes TEXT
);

DROP TABLE IF EXISTS expense_entries;
CREATE TABLE expense_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT,
    amount REAL DEFAULT 0,
    entry_date TEXT DEFAULT (date('now')),
    notes TEXT
);

-- Feedback & complaints
DROP TABLE IF EXISTS feedback;
CREATE TABLE feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER,
    guest_id INTEGER,
    rating INTEGER,
    comments TEXT,
    submitted_at TEXT DEFAULT (datetime('now'))
);

DROP TABLE IF EXISTS complaints;
CREATE TABLE complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id INTEGER,
    reservation_id INTEGER,
    description TEXT NOT NULL,
    severity TEXT DEFAULT 'Normal',
    status TEXT DEFAULT 'Open',
    created_at TEXT DEFAULT (datetime('now')),
    resolved_at TEXT
);

-- Room service orders
DROP TABLE IF EXISTS room_service_orders;
CREATE TABLE room_service_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL,
    item TEXT,
    quantity INTEGER DEFAULT 1,
    amount REAL DEFAULT 0,
    status TEXT DEFAULT 'Pending',
    ordered_at TEXT DEFAULT (datetime('now')),
    delivered_at TEXT
);

-- Transport bookings
DROP TABLE IF EXISTS transport_bookings;
CREATE TABLE transport_bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guest_id INTEGER NOT NULL,
    reservation_id INTEGER,
    transport_type TEXT,
    destination TEXT,
    pickup_time TEXT
);

-- Minimal seed data (50 rooms: 5 floors × 10 rooms)
INSERT INTO rooms (room_number, floor, category, status, rate_per_night) VALUES
('101', 1, 'Standard', 'Vacant', 50.0),
('102', 1, 'Standard', 'Vacant', 50.0),
('103', 1, 'Standard', 'Vacant', 50.0),
('104', 1, 'Standard', 'Vacant', 50.0),
('105', 1, 'Standard', 'Vacant', 50.0),
('106', 1, 'Standard', 'Vacant', 50.0),
('107', 1, 'Standard', 'Vacant', 50.0),
('108', 1, 'Standard', 'Vacant', 50.0),
('109', 1, 'Standard', 'Vacant', 50.0),
('110', 1, 'Standard', 'Vacant', 50.0),
('201', 2, 'Deluxe', 'Vacant', 80.0),
('202', 2, 'Deluxe', 'Vacant', 80.0),
('203', 2, 'Deluxe', 'Vacant', 80.0),
('204', 2, 'Deluxe', 'Vacant', 80.0),
('205', 2, 'Deluxe', 'Vacant', 80.0),
('206', 2, 'Deluxe', 'Vacant', 80.0),
('207', 2, 'Deluxe', 'Vacant', 80.0),
('208', 2, 'Deluxe', 'Vacant', 80.0),
('209', 2, 'Deluxe', 'Vacant', 80.0),
('210', 2, 'Deluxe', 'Vacant', 80.0),
('301', 3, 'Superior', 'Vacant', 120.0),
('302', 3, 'Superior', 'Vacant', 120.0),
('303', 3, 'Superior', 'Vacant', 120.0),
('304', 3, 'Superior', 'Vacant', 120.0),
('305', 3, 'Superior', 'Vacant', 120.0),
('306', 3, 'Superior', 'Vacant', 120.0),
('307', 3, 'Superior', 'Vacant', 120.0),
('308', 3, 'Superior', 'Vacant', 120.0),
('309', 3, 'Superior', 'Vacant', 120.0),
('310', 3, 'Superior', 'Vacant', 120.0),
('401', 4, 'Junior Suite', 'Vacant', 220.0),
('402', 4, 'Junior Suite', 'Vacant', 220.0),
('403', 4, 'Junior Suite', 'Vacant', 220.0),
('404', 4, 'Junior Suite', 'Vacant', 220.0),
('405', 4, 'Junior Suite', 'Vacant', 220.0),
('406', 4, 'Junior Suite', 'Vacant', 220.0),
('407', 4, 'Junior Suite', 'Vacant', 220.0),
('408', 4, 'Junior Suite', 'Vacant', 220.0),
('409', 4, 'Junior Suite', 'Vacant', 220.0),
('410', 4, 'Junior Suite', 'Vacant', 220.0),
('501', 5, 'Presidential', 'Vacant', 450.0),
('502', 5, 'Presidential', 'Vacant', 450.0),
('503', 5, 'Presidential', 'Vacant', 450.0),
('504', 5, 'Presidential', 'Vacant', 450.0),
('505', 5, 'Presidential', 'Vacant', 450.0),
('506', 5, 'Presidential', 'Vacant', 450.0),
('507', 5, 'Presidential', 'Vacant', 450.0),
('508', 5, 'Presidential', 'Vacant', 450.0),
('509', 5, 'Presidential', 'Vacant', 450.0),
('510', 5, 'Presidential', 'Vacant', 450.0);

INSERT INTO staff (name, role, phone, shift, active) VALUES
('Alice Admin', 'Manager', '1234567890', 'Morning', 1),
('Bob Housekeeping', 'Housekeeping', '0987654321', 'Day', 1);
