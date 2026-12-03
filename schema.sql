-- AutoAssist - Smart Vehicle Care Platform
-- Database Schema (SQLite)

PRAGMA foreign_keys = ON;

-- 1. USERS
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('customer', 'workshop_admin', 'mechanic')),
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'inactive', 'suspended')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. WORKSHOPS
CREATE TABLE IF NOT EXISTS workshops (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    name TEXT NOT NULL,
    description TEXT,
    address TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL,
    pincode TEXT NOT NULL DEFAULT '',
    postal_code TEXT,
    phone TEXT NOT NULL,
    email TEXT NOT NULL,
    opening_time TEXT NOT NULL DEFAULT '09:00 AM',
    closing_time TEXT NOT NULL DEFAULT '07:00 PM',
    approval_status TEXT NOT NULL DEFAULT 'approved' CHECK(approval_status IN ('pending', 'approved', 'rejected')),
    active_status TEXT NOT NULL DEFAULT 'active' CHECK(active_status IN ('active', 'inactive', 'suspended')),
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('pending', 'active', 'suspended', 'closed')),
    latitude REAL,
    longitude REAL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 3. VEHICLES
CREATE TABLE IF NOT EXISTS vehicles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    vehicle_type TEXT NOT NULL DEFAULT 'Car' CHECK(vehicle_type IN ('Car', 'Two-Wheeler')),
    brand TEXT NOT NULL DEFAULT '',
    make TEXT,
    model TEXT NOT NULL,
    variant TEXT,
    manufacturing_year INTEGER NOT NULL DEFAULT 2015 CHECK(manufacturing_year >= 1970 AND manufacturing_year <= 2050),
    year INTEGER,
    registration_number TEXT NOT NULL UNIQUE,
    fuel_type TEXT NOT NULL CHECK(fuel_type IN ('Petrol', 'Diesel', 'CNG', 'Electric', 'Hybrid', 'LPG')),
    color TEXT,
    odometer INTEGER NOT NULL DEFAULT 0 CHECK(odometer >= 0),
    mileage_km INTEGER DEFAULT 0 CHECK(mileage_km >= 0),
    vin TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 4. MECHANICS
CREATE TABLE IF NOT EXISTS mechanics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workshop_id INTEGER NOT NULL REFERENCES workshops(id) ON DELETE CASCADE,
    user_id INTEGER UNIQUE REFERENCES users(id) ON DELETE SET NULL,
    name TEXT NOT NULL DEFAULT '',
    email TEXT,
    phone TEXT,
    specialization TEXT NOT NULL,
    experience_years INTEGER NOT NULL DEFAULT 0 CHECK(experience_years >= 0),
    availability_status TEXT NOT NULL DEFAULT 'available' CHECK(availability_status IN ('available', 'busy', 'on_leave')),
    employment_status TEXT NOT NULL DEFAULT 'senior' CHECK(employment_status IN ('senior', 'junior', 'active', 'inactive', 'terminated')),
    is_available INTEGER NOT NULL DEFAULT 1 CHECK(is_available IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 5. SERVICE_CATEGORIES
CREATE TABLE IF NOT EXISTS service_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    icon TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 6. SERVICES
CREATE TABLE IF NOT EXISTS services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workshop_id INTEGER REFERENCES workshops(id) ON DELETE CASCADE,
    category_id INTEGER NOT NULL REFERENCES service_categories(id) ON DELETE RESTRICT,
    vehicle_type TEXT NOT NULL DEFAULT 'Both' CHECK(vehicle_type IN ('Car', 'Two-Wheeler', 'Both')),
    name TEXT NOT NULL,
    description TEXT,
    price REAL NOT NULL DEFAULT 0.0 CHECK(price >= 0),
    base_price REAL DEFAULT 0.0 CHECK(base_price >= 0),
    estimated_duration INTEGER NOT NULL DEFAULT 60 CHECK(estimated_duration > 0),
    estimated_duration_minutes INTEGER DEFAULT 60 CHECK(estimated_duration_minutes > 0),
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1)),
    is_active INTEGER DEFAULT 1 CHECK(is_active IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 7. BOOKINGS
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_number TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    workshop_id INTEGER NOT NULL REFERENCES workshops(id) ON DELETE RESTRICT,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE RESTRICT,
    service_id INTEGER REFERENCES services(id) ON DELETE SET NULL,
    booking_type TEXT NOT NULL DEFAULT 'normal' CHECK(booking_type IN ('normal', 'quick', 'pickup_drop', 'roadside')),
    booking_date DATE NOT NULL,
    preferred_time_slot TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'confirmed', 'rejected', 'assigned', 'in_progress', 'ready_for_delivery', 'ready_for_pickup', 'completed', 'closed', 'cancelled')),
    notes TEXT,
    service_description TEXT,
    inspection_findings TEXT,
    work_performed TEXT,
    mechanic_notes TEXT,
    review_notes TEXT,
    service_start_time TIMESTAMP,
    completion_time TIMESTAMP,
    pickup_address TEXT,
    dropoff_address TEXT,
    assigned_mechanic_id INTEGER REFERENCES mechanics(id) ON DELETE SET NULL,
    total_estimated_cost REAL NOT NULL DEFAULT 0.0 CHECK(total_estimated_cost >= 0),
    final_amount REAL CHECK(final_amount >= 0),
    estimated_completion_time TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 8. BOOKING_SERVICES
CREATE TABLE IF NOT EXISTS booking_services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    service_id INTEGER NOT NULL REFERENCES services(id) ON DELETE RESTRICT,
    unit_price REAL NOT NULL CHECK(unit_price >= 0),
    quantity INTEGER NOT NULL DEFAULT 1 CHECK(quantity > 0),
    subtotal REAL NOT NULL CHECK(subtotal >= 0),
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 9. MECHANIC_ASSIGNMENTS
CREATE TABLE IF NOT EXISTS mechanic_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    mechanic_id INTEGER NOT NULL REFERENCES mechanics(id) ON DELETE RESTRICT,
    assigned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'assigned' CHECK(status IN ('assigned', 'working', 'completed', 'reassigned', 'cancelled')),
    completed_at TIMESTAMP,
    notes TEXT
);

-- 10. SERVICE_STATUS_HISTORY
CREATE TABLE IF NOT EXISTS service_status_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK(status IN ('pending', 'confirmed', 'rejected', 'assigned', 'in_progress', 'ready_for_delivery', 'ready_for_pickup', 'completed', 'closed', 'cancelled')),
    changed_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 11. VEHICLE_SERVICE_HISTORY
CREATE TABLE IF NOT EXISTS vehicle_service_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    booking_id INTEGER REFERENCES bookings(id) ON DELETE SET NULL,
    service_date DATE NOT NULL,
    mileage_at_service INTEGER CHECK(mileage_at_service >= 0),
    summary TEXT NOT NULL,
    total_cost REAL NOT NULL CHECK(total_cost >= 0),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 12. INVOICES
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number TEXT NOT NULL UNIQUE,
    booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings(id) ON DELETE RESTRICT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    workshop_id INTEGER NOT NULL REFERENCES workshops(id) ON DELETE RESTRICT,
    subtotal REAL NOT NULL CHECK(subtotal >= 0),
    tax_amount REAL NOT NULL DEFAULT 0.0 CHECK(tax_amount >= 0),
    discount_amount REAL NOT NULL DEFAULT 0.0 CHECK(discount_amount >= 0),
    grand_total REAL NOT NULL CHECK(grand_total >= 0),
    status TEXT NOT NULL DEFAULT 'unpaid' CHECK(status IN ('unpaid', 'partially_paid', 'paid', 'void')),
    due_date DATE,
    issued_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    paid_at TIMESTAMP
);

-- 13. INVOICE_ITEMS
CREATE TABLE IF NOT EXISTS invoice_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    description TEXT NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1 CHECK(quantity > 0),
    unit_price REAL NOT NULL CHECK(unit_price >= 0),
    total_price REAL NOT NULL CHECK(total_price >= 0)
);

-- 14. PAYMENTS
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_reference TEXT NOT NULL UNIQUE,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE RESTRICT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    amount REAL NOT NULL CHECK(amount > 0),
    payment_method TEXT NOT NULL CHECK(payment_method IN ('cash', 'card', 'upi', 'net_banking', 'bank_transfer')),
    payment_status TEXT NOT NULL DEFAULT 'pending' CHECK(payment_status IN ('pending', 'completed', 'failed', 'refunded')),
    transaction_id TEXT,
    payment_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 15. PICKUP_DROP_REQUESTS
CREATE TABLE IF NOT EXISTS pickup_drop_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER REFERENCES bookings(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    workshop_id INTEGER REFERENCES workshops(id) ON DELETE CASCADE,
    vehicle_id INTEGER REFERENCES vehicles(id) ON DELETE SET NULL,
    request_type TEXT NOT NULL DEFAULT 'both' CHECK(request_type IN ('pickup', 'drop', 'both')),
    pickup_address TEXT,
    drop_address TEXT,
    pickup_time TIMESTAMP,
    drop_time TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'requested' CHECK(status IN ('requested', 'confirmed', 'picked_up', 'in_service', 'ready_for_drop', 'delivered', 'cancelled', 'driver_assigned', 'in_transit', 'completed')),
    driver_name TEXT,
    driver_phone TEXT,
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 16. ROADSIDE_ASSISTANCE_REQUESTS
CREATE TABLE IF NOT EXISTS roadside_assistance_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    vehicle_id INTEGER REFERENCES vehicles(id) ON DELETE SET NULL,
    workshop_id INTEGER REFERENCES workshops(id) ON DELETE SET NULL,
    booking_id INTEGER REFERENCES bookings(id) ON DELETE SET NULL,
    assigned_mechanic_id INTEGER REFERENCES mechanics(id) ON DELETE SET NULL,
    location_address TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    issue_description TEXT NOT NULL,
    contact_phone TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'requested' CHECK(status IN ('requested', 'accepted', 'mechanic_assigned', 'on_the_way', 'arrived', 'in_progress', 'completed', 'cancelled', 'pending', 'dispatched', 'on_site', 'resolved')),
    estimated_arrival_time TEXT,
    service_notes TEXT,
    completed_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 17. NOTIFICATIONS
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    notification_type TEXT NOT NULL DEFAULT 'info' CHECK(notification_type IN ('info', 'booking', 'payment', 'alert', 'system')),
    is_read INTEGER NOT NULL DEFAULT 0 CHECK(is_read IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 18. FEEDBACK
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    workshop_id INTEGER NOT NULL REFERENCES workshops(id) ON DELETE RESTRICT,
    rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
    comments TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 19. TYRES
CREATE TABLE IF NOT EXISTS tyres (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand TEXT NOT NULL,
    model TEXT NOT NULL,
    size TEXT NOT NULL,
    tyre_type TEXT NOT NULL CHECK(tyre_type IN ('Tubeless', 'Tube', 'Run-Flat')),
    season TEXT NOT NULL DEFAULT 'All-Season' CHECK(season IN ('All-Season', 'Summer', 'Winter')),
    vehicle_type TEXT NOT NULL CHECK(vehicle_type IN ('Car', 'Two-Wheeler', 'SUV', 'Bike', 'Truck')),
    price REAL NOT NULL CHECK(price > 0),
    stock_quantity INTEGER NOT NULL DEFAULT 0 CHECK(stock_quantity >= 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 20. ACCESSORIES
CREATE TABLE IF NOT EXISTS accessories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT,
    compatible_vehicles TEXT,
    price REAL NOT NULL CHECK(price > 0),
    stock_quantity INTEGER NOT NULL DEFAULT 0 CHECK(stock_quantity >= 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 21. ACCESSORY_ORDERS
CREATE TABLE IF NOT EXISTS accessory_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_number TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    total_amount REAL NOT NULL CHECK(total_amount >= 0),
    shipping_address TEXT NOT NULL,
    order_status TEXT NOT NULL DEFAULT 'placed' CHECK(order_status IN ('placed', 'processing', 'shipped', 'delivered', 'cancelled')),
    payment_status TEXT NOT NULL DEFAULT 'pending' CHECK(payment_status IN ('pending', 'paid', 'failed', 'refunded')),
    invoice_number TEXT,
    payment_method TEXT,
    payment_transaction_id TEXT,
    paid_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 22. ACCESSORY_ORDER_ITEMS
CREATE TABLE IF NOT EXISTS accessory_order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES accessory_orders(id) ON DELETE CASCADE,
    accessory_id INTEGER REFERENCES accessories(id) ON DELETE SET NULL,
    tyre_id INTEGER REFERENCES tyres(id) ON DELETE SET NULL,
    item_type TEXT NOT NULL CHECK(item_type IN ('accessory', 'tyre')),
    quantity INTEGER NOT NULL DEFAULT 1 CHECK(quantity > 0),
    unit_price REAL NOT NULL CHECK(unit_price >= 0),
    subtotal REAL NOT NULL CHECK(subtotal >= 0),
    CHECK((accessory_id IS NOT NULL AND tyre_id IS NULL) OR (accessory_id IS NULL AND tyre_id IS NOT NULL))
);

-- 23. PASSWORD_RESET_TOKENS
CREATE TABLE IF NOT EXISTS password_reset_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    expires_at TIMESTAMP NOT NULL,
    used INTEGER NOT NULL DEFAULT 0 CHECK(used IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    used_at TIMESTAMP
);

-- 24. ADMIN_LOGS
CREATE TABLE IF NOT EXISTS admin_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    action TEXT NOT NULL,
    target_entity TEXT NOT NULL,
    target_id INTEGER,
    details TEXT,
    ip_address TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- INDEXES
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_workshops_owner ON workshops(owner_id);
CREATE INDEX IF NOT EXISTS idx_workshops_city ON workshops(city);
CREATE INDEX IF NOT EXISTS idx_vehicles_user ON vehicles(user_id);
CREATE INDEX IF NOT EXISTS idx_vehicles_registration ON vehicles(registration_number);
CREATE INDEX IF NOT EXISTS idx_mechanics_workshop ON mechanics(workshop_id);
CREATE INDEX IF NOT EXISTS idx_services_category ON services(category_id);
CREATE INDEX IF NOT EXISTS idx_services_workshop ON services(workshop_id);
CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings(user_id);
CREATE INDEX IF NOT EXISTS idx_bookings_workshop ON bookings(workshop_id);
CREATE INDEX IF NOT EXISTS idx_bookings_vehicle ON bookings(vehicle_id);
CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings(status);
CREATE INDEX IF NOT EXISTS idx_booking_services_booking ON booking_services(booking_id);
CREATE INDEX IF NOT EXISTS idx_mechanic_assignments_booking ON mechanic_assignments(booking_id);
CREATE INDEX IF NOT EXISTS idx_mechanic_assignments_mechanic ON mechanic_assignments(mechanic_id);
CREATE INDEX IF NOT EXISTS idx_service_status_history_booking ON service_status_history(booking_id);
CREATE INDEX IF NOT EXISTS idx_vehicle_service_history_vehicle ON vehicle_service_history(vehicle_id);
CREATE INDEX IF NOT EXISTS idx_invoices_booking ON invoices(booking_id);
CREATE INDEX IF NOT EXISTS idx_invoices_user ON invoices(user_id);
CREATE INDEX IF NOT EXISTS idx_invoices_workshop ON invoices(workshop_id);
CREATE INDEX IF NOT EXISTS idx_invoice_items_invoice ON invoice_items(invoice_id);
CREATE INDEX IF NOT EXISTS idx_payments_invoice ON payments(invoice_id);
CREATE INDEX IF NOT EXISTS idx_payments_user ON payments(user_id);
CREATE INDEX IF NOT EXISTS idx_pickup_drop_booking ON pickup_drop_requests(booking_id);
CREATE INDEX IF NOT EXISTS idx_pickup_drop_user ON pickup_drop_requests(user_id);
CREATE INDEX IF NOT EXISTS idx_pickup_drop_workshop ON pickup_drop_requests(workshop_id);
CREATE INDEX IF NOT EXISTS idx_roadside_user ON roadside_assistance_requests(user_id);
CREATE INDEX IF NOT EXISTS idx_roadside_workshop ON roadside_assistance_requests(workshop_id);
CREATE INDEX IF NOT EXISTS idx_roadside_mechanic ON roadside_assistance_requests(assigned_mechanic_id);
CREATE INDEX IF NOT EXISTS idx_roadside_status ON roadside_assistance_requests(status);
CREATE INDEX IF NOT EXISTS idx_notifications_user_read ON notifications(user_id, is_read);
CREATE INDEX IF NOT EXISTS idx_feedback_workshop ON feedback(workshop_id);
CREATE INDEX IF NOT EXISTS idx_tyres_search ON tyres(brand, size);
CREATE INDEX IF NOT EXISTS idx_accessories_category ON accessories(category);
CREATE INDEX IF NOT EXISTS idx_accessory_orders_user ON accessory_orders(user_id);
CREATE INDEX IF NOT EXISTS idx_accessory_order_items_order ON accessory_order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_pwd_tokens_hash ON password_reset_tokens(token_hash);
CREATE INDEX IF NOT EXISTS idx_admin_logs_admin ON admin_logs(admin_user_id);
