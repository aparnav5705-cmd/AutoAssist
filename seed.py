"""
AutoAssist - Database Seeder
Populates the database with sample data for Kerala, India workshops and mechanics.
Supports EXACTLY THREE APPLICATION USER ROLES:
1. CUSTOMER
2. WORKSHOP ADMIN
3. MECHANIC
"""

from pathlib import Path
import sqlite3
from werkzeug.security import generate_password_hash
from database import get_db, init_db
from config import DevelopmentConfig

def seed_database(db_path=None, force=False):
    """Seed all required tables with Kerala, India workshop and mechanic fixtures."""
    if force:
        conn = get_db(db_path=db_path)
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys = OFF;")
        tables = ["feedback", "notifications", "roadside_assistance_requests", "pickup_drop_requests",
                  "payments", "invoice_items", "invoices", "vehicle_service_history",
                  "service_status_history", "mechanic_assignments", "booking_services",
                  "bookings", "services", "service_categories", "mechanics",
                  "vehicles", "workshops", "password_reset_tokens", "accessory_order_items",
                  "accessory_orders", "accessories", "tyres", "admin_logs", "users"]
        for t in tables:
            try:
                cur.execute(f"DROP TABLE IF EXISTS {t}")
            except Exception:
                pass
        cur.execute("PRAGMA foreign_keys = ON;")
        conn.commit()

    init_db(db_path=db_path)

    conn = get_db(db_path=db_path)
    cur = conn.cursor()

    if not force:
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] > 0:
            return

    # Passwords:
    ws_pw = generate_password_hash("Workshop@123")
    mech_pw = generate_password_hash("Mech@123")
    cust_pw = generate_password_hash("Customer@123")

    # 1. USERS (Roles: workshop_admin, mechanic, customer)
    # IDs 1-4: Workshop Admins
    # ID 5: Lead Mechanic W1
    # IDs 6-7: Customers (Emily Watson, James Rodriguez)
    # IDs 8-22: Mechanics for W1, W2, W3, W4
    users_data = [
        # ID 1: Workshop Admin Malabar Auto Care (Kozhikode)
        ("Marcus Vance (Malabar Auto Care)", "marcus@apexgarage.com", "+91 98470 11001", ws_pw, "workshop_admin", "active"),
        # ID 2: Workshop Admin Cochin Motor Works (Ernakulam)
        ("Sarah Jenkins (Cochin Motor Works)", "sarah@precisionauto.com", "+91 98470 11002", ws_pw, "workshop_admin", "active"),
        # ID 3: Workshop Admin Thrissur Auto Point (Thrissur)
        ("Alex Rivera (Thrissur Auto Point)", "alex@speedcare.com", "+91 98470 11003", ws_pw, "workshop_admin", "active"),
        # ID 4: Workshop Admin Capital Auto Garage (Thiruvananthapuram)
        ("Kiran Varma (Capital Auto Garage)", "admin.capital@capitalautogarage.com", "+91 98470 11004", ws_pw, "workshop_admin", "active"),

        # ID 5: Lead Mechanic for Workshop 1 (Arun Kumar)
        ("Arun Kumar", "arun.kumar@malabarautocare.com", "+91 98470 13001", mech_pw, "mechanic", "active"),

        # ID 6: Customer Emily Watson
        ("Emily Watson", "emily.watson@gmail.com", "+91 98470 10001", cust_pw, "customer", "active"),
        # ID 7: Customer James Rodriguez
        ("James Rodriguez", "james.rodriguez@gmail.com", "+91 98470 10002", cust_pw, "customer", "active"),

        # Mechanics for Workshop 1 (Malabar Auto Care)
        ("Nikhil Raj", "nikhil.r@malabarautocare.com", "+91 98470 13002", mech_pw, "mechanic", "active"), # ID 8
        ("Rahul Das", "rahul.d@malabarautocare.com", "+91 98470 13003", mech_pw, "mechanic", "active"), # ID 9
        ("Vishnu Prasad", "vishnu.p@malabarautocare.com", "+91 98470 13004", mech_pw, "mechanic", "active"), # ID 10

        # Mechanics for Workshop 2 (Cochin Motor Works)
        ("Akhil Mathew", "akhil.m@cochinmotorworks.com", "+91 98470 14001", mech_pw, "mechanic", "active"), # ID 11
        ("Sreejith Nair", "sreejith.n@cochinmotorworks.com", "+91 98470 14002", mech_pw, "mechanic", "active"), # ID 12
        ("Adarsh Mohan", "adarsh.m@cochinmotorworks.com", "+91 98470 14003", mech_pw, "mechanic", "active"), # ID 13
        ("Jithin Joseph", "jithin.j@cochinmotorworks.com", "+91 98470 14004", mech_pw, "mechanic", "active"), # ID 14

        # Mechanics for Workshop 3 (Thrissur Auto Point)
        ("Sandeep Kumar", "sandeep.k@thrissurautopoint.com", "+91 98470 15001", mech_pw, "mechanic", "active"), # ID 15
        ("Manu Krishnan", "manu.k@thrissurautopoint.com", "+91 98470 15002", mech_pw, "mechanic", "active"), # ID 16
        ("Abhinav Raj", "abhinav.r@thrissurautopoint.com", "+91 98470 15003", mech_pw, "mechanic", "active"), # ID 17
        ("Nithin Babu", "nithin.b@thrissurautopoint.com", "+91 98470 15004", mech_pw, "mechanic", "active"), # ID 18

        # Mechanics for Workshop 4 (Capital Auto Garage)
        ("Vivek Menon", "vivek.m@capitalautogarage.com", "+91 98470 16001", mech_pw, "mechanic", "active"), # ID 19
        ("Hari Krishnan", "hari.k@capitalautogarage.com", "+91 98470 16002", mech_pw, "mechanic", "active"), # ID 20
        ("Amal Dev", "amal.d@capitalautogarage.com", "+91 98470 16003", mech_pw, "mechanic", "active"), # ID 21
        ("Ajay Kumar", "ajay.k@capitalautogarage.com", "+91 98470 16004", mech_pw, "mechanic", "active"), # ID 22
    ]
    cur.executemany(
        "INSERT INTO users (name, email, phone, password_hash, role, status) VALUES (?, ?, ?, ?, ?, ?)",
        users_data
    )

    # 2. WORKSHOPS (4 Kerala Multi-Brand Local Workshops)
    workshops_data = [
        (1, "Malabar Auto Care", "Trusted independent multi-brand garage for older passenger cars and two-wheelers in Kozhikode.",
         "Mavoor Road", "Kozhikode", "Kerala", "673001", "673001", 11.2588, 75.7804, "+91 98470 12001", "service@malabarautocare.com",
         "08:30 AM", "06:30 PM", "approved", "active", "active"),
        (2, "Cochin Motor Works", "Multi-brand car and two-wheeler mechanical repair, electrical, and AC workshop in Ernakulam.",
         "MG Road", "Ernakulam", "Kerala", "682016", "682016", 9.9816, 76.2999, "+91 98470 12002", "service@cochinmotorworks.com",
         "09:00 AM", "07:00 PM", "approved", "active", "active"),
        (3, "Thrissur Auto Point", "Everyday car and bike general servicing, oil change, brake work, and tyre replacement in Thrissur.",
         "Swaraj Round", "Thrissur", "Kerala", "680001", "680001", 10.5276, 76.2144, "+91 98470 12003", "service@thrissurautopoint.com",
         "08:00 AM", "08:00 PM", "approved", "active", "active"),
        (4, "Capital Auto Garage", "Experienced independent mechanics for older Maruti, Hyundai, Tata, Toyota cars and motorcycles in Thiruvananthapuram.",
         "Kowdiar", "Thiruvananthapuram", "Kerala", "695003", "695003", 8.5241, 76.9366, "+91 98470 12004", "service@capitalautogarage.com",
         "08:30 AM", "07:00 PM", "approved", "active", "active"),
    ]
    cur.executemany(
        """INSERT INTO workshops (owner_id, name, description, address, city, state, pincode, postal_code, latitude, longitude, phone, email, opening_time, closing_time, approval_status, active_status, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        workshops_data
    )

    # 3. VEHICLES (Older Passenger Cars and Popular Two-Wheelers belonging to Customers 6 and 7)
    vehicles_data = [
        (6, "Car", "Maruti Suzuki", "Maruti Suzuki", "Swift (Older Generations)", "VXi", 2012, 2012, "KL-11-CA-1234", "MA3EJKD1S00100101", "Petrol", "Metallic Silver", 64500, 64500),
        (6, "Two-Wheeler", "Honda", "Honda", "Activa", "3G Scooter", 2015, 2015, "KL-07-TW-5678", "ME4JF502AF000202", "Petrol", "Pearl White", 28200, 28200),
        (7, "Car", "Toyota", "Toyota", "Innova (Older Models)", "G4 Diesel", 2013, 2013, "KL-01-DL-9012", "MBJ11JV400700303", "Diesel", "Silky Silver", 112800, 112800),
        (7, "Two-Wheeler", "Hero", "Hero", "Splendor", "Plus", 2014, 2014, "KL-01-MC-3344", "MBLHA10EWE000404", "Petrol", "Black with Silver", 41200, 41200),
    ]
    cur.executemany(
        """INSERT INTO vehicles (user_id, vehicle_type, brand, make, model, variant, manufacturing_year, year, registration_number, vin, fuel_type, color, odometer, mileage_km)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        vehicles_data
    )

    # 4. MECHANICS (Exactly 4 per Workshop = 16 Mechanics)
    mechanics_data = [
        # Workshop 1: Malabar Auto Care (Kozhikode)
        (1, 5, "Arun Kumar", "arun.kumar@malabarautocare.com", "+91 98470 13001", "Engine Diagnostics", 8, "available", "senior", 1),
        (1, 8, "Nikhil Raj", "nikhil.r@malabarautocare.com", "+91 98470 13002", "Brake & Suspension", 7, "available", "senior", 1),
        (1, 9, "Rahul Das", "rahul.d@malabarautocare.com", "+91 98470 13003", "General Service", 3, "available", "junior", 1),
        (1, 10, "Vishnu Prasad", "vishnu.p@malabarautocare.com", "+91 98470 13004", "Electrical & Battery Service", 2, "available", "junior", 1),

        # Workshop 2: Cochin Motor Works (Ernakulam)
        (2, 11, "Akhil Mathew", "akhil.m@cochinmotorworks.com", "+91 98470 14001", "Engine Repair", 9, "available", "senior", 1),
        (2, 12, "Sreejith Nair", "sreejith.n@cochinmotorworks.com", "+91 98470 14002", "Transmission Service", 6, "available", "senior", 1),
        (2, 13, "Adarsh Mohan", "adarsh.m@cochinmotorworks.com", "+91 98470 14003", "General Maintenance", 3, "available", "junior", 1),
        (2, 14, "Jithin Joseph", "jithin.j@cochinmotorworks.com", "+91 98470 14004", "AC & Electrical", 2, "available", "junior", 1),

        # Workshop 3: Thrissur Auto Point (Thrissur)
        (3, 15, "Sandeep Kumar", "sandeep.k@thrissurautopoint.com", "+91 98470 15001", "Engine Diagnostics", 8, "available", "senior", 1),
        (3, 16, "Manu Krishnan", "manu.k@thrissurautopoint.com", "+91 98470 15002", "Suspension & Steering", 7, "available", "senior", 1),
        (3, 17, "Abhinav Raj", "abhinav.r@thrissurautopoint.com", "+91 98470 15003", "Oil & Filter Service", 2, "available", "junior", 1),
        (3, 18, "Nithin Babu", "nithin.b@thrissurautopoint.com", "+91 98470 15004", "Brake Service", 3, "available", "junior", 1),

        # Workshop 4: Capital Auto Garage (Thiruvananthapuram)
        (4, 19, "Vivek Menon", "vivek.m@capitalautogarage.com", "+91 98470 16001", "Advanced Engine Repair", 10, "available", "senior", 1),
        (4, 20, "Hari Krishnan", "hari.k@capitalautogarage.com", "+91 98470 16002", "Transmission & Clutch", 7, "available", "senior", 1),
        (4, 21, "Amal Dev", "amal.d@capitalautogarage.com", "+91 98470 16003", "General Service", 3, "available", "junior", 1),
        (4, 22, "Ajay Kumar", "ajay.k@capitalautogarage.com", "+91 98470 16004", "Electrical Service", 2, "available", "junior", 1),
    ]
    cur.executemany(
        """INSERT INTO mechanics (workshop_id, user_id, name, email, phone, specialization, experience_years, availability_status, employment_status, is_available)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        mechanics_data
    )

    # 5. SERVICE_CATEGORIES
    categories_data = [
        ("Scheduled Maintenance", "General service, oil changes, and periodic maintenance", "wrench", 1),
        ("Brakes & Safety", "Brake pad & shoe replacement, drum cleaning, and puncture repair", "shield-check", 1),
        ("Electrical & Battery", "Battery replacement, starter motor, alternator, and wiring repairs", "battery-charging", 1),
        ("HVAC & AC Service", "Car air conditioning repair, gas refill, and cooling coil cleaning", "snow", 1),
        ("Tyres & Alignment", "Car and two-wheeler tyre replacement, balancing, and puncture repair", "disc", 1),
        ("Body, Clutch & Engine", "Engine repair, denting & painting, clutch, gearbox & chain service", "gear-wide-connected", 1),
    ]
    cur.executemany(
        """INSERT INTO service_categories (name, description, icon, is_active)
           VALUES (?, ?, ?, ?)""",
        categories_data
    )

    # 6. SERVICES (Preserve IDs 1-3=W1, 4-5=W2, 6=W1, 7=W2 for original test expectations, plus full Car & Two-Wheeler catalog)
    services_data = [
        # IDs 1-3: Workshop 1 (Malabar Auto Care)
        (1, 1, "Car", "Oil Change", "Engine oil replacement with multi-grade oil and OEM oil filter for older cars", 2499.00, 2499.00, 45, 45, 1, 1),
        (1, 1, "Car", "General Service", "Complete periodic car inspection, fluid top-ups, filter clean, and road test", 1499.00, 1499.00, 60, 60, 1, 1),
        (1, 2, "Car", "Brake Repair", "Front brake pad & rear shoe replacement, drum cleaning, and brake oil bleed", 4499.00, 4499.00, 75, 75, 1, 1),

        # IDs 4-5: Workshop 2 (Cochin Motor Works)
        (2, 1, "Car", "General Service", "Complete multi-brand car periodic service and 40-point check", 1599.00, 1599.00, 90, 90, 1, 1),
        (2, 4, "Car", "AC Repair", "Refrigerant recovery, leak test, and AC cooling overhaul", 2199.00, 2199.00, 90, 90, 1, 1),

        # ID 6: Workshop 1 (Malabar Auto Care)
        (1, 5, "Car", "Tyre Replacement", "New car tyre fitment, valve replacement, and wheel balancing", 3299.00, 3299.00, 60, 60, 1, 1),

        # ID 7: Workshop 2 (Cochin Motor Works)
        (2, 6, "Car", "Clutch and Gearbox Repair", "Complete clutch kit replacement and manual gearbox overhaul", 4699.00, 4699.00, 180, 180, 1, 1),

        # Remaining Workshop 1 Car + Two-Wheeler Services
        (1, 6, "Car", "Engine Repair", "Timing belt/chain inspection, gasket repair, and cooling system overhaul", 3499.00, 3499.00, 180, 180, 1, 1),
        (1, 3, "Car", "Battery Replacement", "Car battery load testing, terminal cleaning, and new 12V battery fitment", 3999.00, 3999.00, 45, 45, 1, 1),
        (1, 4, "Car", "AC Repair", "Car AC gas recharge, compressor check, cooling coil wash, and blower clean", 1899.00, 1899.00, 90, 90, 1, 1),
        (1, 6, "Car", "Denting and Painting", "Panel dent pulling, putty finishing, primer, and colour-matched painting", 2999.00, 2999.00, 240, 240, 1, 1),
        (1, 6, "Car", "Clutch and Gearbox Repair", "Clutch plate & pressure plate replacement, gear oil top-up, cable tuning", 4499.00, 4499.00, 180, 180, 1, 1),
        (1, 1, "Two-Wheeler", "General Service", "Complete bike/scooter tune-up, carburettor cleaning, air filter wash & brake check", 499.00, 499.00, 60, 60, 1, 1),
        (1, 6, "Two-Wheeler", "Chain Adjustment and Lubrication", "Drive chain tightening, sprocket cleaning, and chain lube application", 249.00, 249.00, 30, 30, 1, 1),
        (1, 1, "Two-Wheeler", "Oil Change", "4T two-wheeler engine oil change, strainer cleaning, and scooter gear oil top-up", 449.00, 449.00, 30, 30, 1, 1),
        (1, 5, "Two-Wheeler", "Puncture Repair", "Tubeless plug or tube patch repair and rim leak inspection", 149.00, 149.00, 20, 20, 1, 1),

        # Remaining Workshop 2 (Cochin Motor Works) Two-Wheeler Services
        (2, 1, "Two-Wheeler", "General Service", "Comprehensive motorcycle & scooter servicing, spark plug & filter service", 549.00, 549.00, 60, 60, 1, 1),
        (2, 6, "Two-Wheeler", "Engine Repair", "Two-wheeler piston ring, timing chain, and valve tappet repair", 1499.00, 1499.00, 150, 150, 1, 1),
        (2, 2, "Two-Wheeler", "Brake Repair", "Two-wheeler brake shoe / disc pad replacement and cable adjustment", 399.00, 399.00, 45, 45, 1, 1),
        (2, 3, "Two-Wheeler", "Battery Replacement", "12V bike/scooter battery check and replacement", 1299.00, 1299.00, 30, 30, 1, 1),
        (2, 5, "Two-Wheeler", "Tyre Replacement", "Motorcycle & scooter tyre and tube replacement with rim check", 1399.00, 1399.00, 45, 45, 1, 1),
        (2, 6, "Two-Wheeler", "Clutch and Gear Repair", "Bike clutch plate replacement, CVT roller belt check, and gear tuning", 1199.00, 1199.00, 90, 90, 1, 1),

        # Workshop 3 (Thrissur Auto Point) - Car & Two-Wheeler Services
        (3, 1, "Car", "General Service", "Periodic tune-up, oil top-up, spark plug clean, and filter check", 1399.00, 1399.00, 75, 75, 1, 1),
        (3, 5, "Car", "Tyre Replacement", "Car tyre replacement, balancing, and wheel alignment check", 2999.00, 2999.00, 60, 60, 1, 1),
        (3, 1, "Two-Wheeler", "Oil Change", "Two-wheeler 4T engine oil & filter change service", 399.00, 399.00, 30, 30, 1, 1),
        (3, 6, "Two-Wheeler", "Chain Adjustment and Lubrication", "Chain slack tensioning, sprocket cleaning, and lubrication", 229.00, 229.00, 30, 30, 1, 1),
        (3, 5, "Two-Wheeler", "Puncture Repair", "Quick bike/scooter tyre puncture fix and air check", 129.00, 129.00, 20, 20, 1, 1),

        # Workshop 4 (Capital Auto Garage) - Car & Two-Wheeler Services
        (4, 2, "Car", "Brake Repair", "Complete car brake fluid flush, pad/shoe change, and caliper clean", 1799.00, 1799.00, 90, 90, 1, 1),
        (4, 6, "Car", "Engine Repair", "Full engine mechanical repair, head overhaul, and radiator flush", 3899.00, 3899.00, 180, 180, 1, 1),
        (4, 6, "Car", "Denting and Painting", "Body panel dent repair and matching workshop paint finish", 3199.00, 3199.00, 240, 240, 1, 1),
        (4, 1, "Two-Wheeler", "General Service", "Complete bike & scooter checkup, oil top-up, and brake tuning", 499.00, 499.00, 60, 60, 1, 1),
        (4, 6, "Two-Wheeler", "Clutch and Gear Repair", "Motorcycle clutch overhaul and scooter variator belt service", 1249.00, 1249.00, 90, 90, 1, 1),
    ]
    cur.executemany(
        """INSERT INTO services (workshop_id, category_id, vehicle_type, name, description, price, base_price, estimated_duration, estimated_duration_minutes, active, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        services_data
    )

    # 7. BOOKINGS
    bookings_data = [
        ("BK-2026-0001", 6, 1, 1, "2026-10-05", "10:00 AM", "confirmed", "Customer noticed slight squeaking when braking", 6998.00, None),
        ("BK-2026-0002", 7, 1, 3, "2026-09-20", "02:00 PM", "completed", "Routine 40,000 km maintenance service", 3998.00, 3998.00),
    ]
    cur.executemany(
        """INSERT INTO bookings (booking_number, user_id, workshop_id, vehicle_id, booking_date, preferred_time_slot, status, notes, total_estimated_cost, final_amount)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        bookings_data
    )

    # 8. BOOKING_SERVICES
    booking_services_data = [
        (1, 1, 2499.00, 1, 2499.00, "Oil change requested"),
        (1, 3, 4499.00, 1, 4499.00, "Front brake repair"),
        (2, 1, 2499.00, 1, 2499.00, "Oil change and filter service"),
        (2, 2, 1499.00, 1, 1499.00, "General periodic car service"),
    ]
    cur.executemany(
        """INSERT INTO booking_services (booking_id, service_id, unit_price, quantity, subtotal, notes)
           VALUES (?, ?, ?, ?, ?, ?)""",
        booking_services_data
    )

    # 9. MECHANIC_ASSIGNMENTS
    cur.execute(
        """INSERT INTO mechanic_assignments (booking_id, mechanic_id, status, notes)
           VALUES (1, 1, 'assigned', 'Assigned lead senior mechanic Arun Kumar')"""
    )
    cur.execute(
        """INSERT INTO mechanic_assignments (booking_id, mechanic_id, status, completed_at, notes)
           VALUES (2, 1, 'completed', '2026-09-20 16:30:00', 'Service finished successfully without issues')"""
    )

    # 10. SERVICE_STATUS_HISTORY
    status_history_data = [
        (1, "pending", 6, "Booking submitted by customer"),
        (1, "confirmed", 1, "Workshop confirmed appointment"),
        (2, "pending", 7, "Booking submitted by customer"),
        (2, "confirmed", 1, "Workshop confirmed appointment"),
        (2, "in_progress", 5, "Mechanic commenced inspection"),
        (2, "ready_for_delivery", 1, "Vehicle ready for pickup"),
        (2, "completed", 1, "Delivered and paid"),
    ]
    cur.executemany(
        """INSERT INTO service_status_history (booking_id, status, changed_by_user_id, notes)
           VALUES (?, ?, ?, ?)""",
        status_history_data
    )

    # 11. VEHICLE_SERVICE_HISTORY
    cur.execute(
        """INSERT INTO vehicle_service_history (vehicle_id, booking_id, service_date, mileage_at_service, summary, total_cost)
           VALUES (3, 2, '2026-09-20', 112800, 'Scheduled Car Maintenance: Oil Change + General Service', 4397.80)"""
    )

    # 12. INVOICES
    cur.execute(
        """INSERT INTO invoices (invoice_number, booking_id, user_id, workshop_id, subtotal, tax_amount, discount_amount, grand_total, status, due_date)
           VALUES ('INV-2026-0001', 2, 7, 1, 3998.00, 399.80, 0.00, 4397.80, 'paid', '2026-09-20')"""
    )

    # 13. INVOICE_ITEMS
    cur.executemany(
        """INSERT INTO invoice_items (invoice_id, description, quantity, unit_price, total_price)
           VALUES (?, ?, ?, ?, ?)""",
        [
            (1, "Oil Change", 1, 2499.00, 2499.00),
            (1, "General Service", 1, 1499.00, 1499.00),
        ]
    )

    # 14. PAYMENTS
    cur.execute(
        """INSERT INTO payments (payment_reference, invoice_id, user_id, amount, payment_method, payment_status, transaction_id)
           VALUES ('PAY-REF-99881', 1, 7, 4397.80, 'card', 'completed', 'txn_stripe_demo_9823412')"""
    )

    # 15. PICKUP_DROP_REQUESTS
    cur.execute(
        """INSERT INTO pickup_drop_requests (booking_id, user_id, workshop_id, vehicle_id, request_type, pickup_address, drop_address, status, driver_name, driver_phone)
           VALUES (1, 6, 1, 1, 'both', 'Mavoor Road, Kozhikode, Kerala', 'Mavoor Road, Kozhikode, Kerala', 'confirmed', 'Robert Fox', '+91 98470 99001')"""
    )

    # 16. ROADSIDE_ASSISTANCE_REQUESTS
    cur.execute(
        """INSERT INTO roadside_assistance_requests (user_id, vehicle_id, workshop_id, location_address, latitude, longitude, issue_description, contact_phone, status, assigned_mechanic_id)
           VALUES (6, 1, 1, 'NH 66 Kozhikode Bypass, Kerala', 11.2588, 75.7804, 'Flat tyre on passenger front side, spare tyre available in boot', '+91 98470 10001', 'accepted', 1)"""
    )

    # 17. NOTIFICATIONS
    cur.executemany(
        """INSERT INTO notifications (user_id, title, message, notification_type, is_read)
           VALUES (?, ?, ?, ?, ?)""",
        [
            (6, "Booking Confirmed", "Your appointment BK-2026-0001 has been confirmed for Oct 5, 2026 at 10:00 AM.", "booking", 0),
            (7, "Service Completed", "Your Toyota Innova service BK-2026-0002 has completed. Thank you for choosing AutoAssist!", "booking", 1),
            (1, "New Booking Received", "Booking BK-2026-0001 requires workshop processing.", "booking", 0),
        ]
    )

    # 18. FEEDBACK
    cur.execute(
        """INSERT INTO feedback (booking_id, user_id, workshop_id, rating, comments)
           VALUES (2, 7, 1, 5, 'Exceptional experience at Malabar Auto Care! Transparent pricing and fast turnaround.')"""
    )

    # 19. TYRES
    tyres_data = [
        ("MRF", "ZLX Passenger", "165/80 R14", "Tubeless", "All-Season", "Car", 3850.00, 28, 1),
        ("Apollo", "Amazer 4G Life", "145/80 R12", "Tubeless", "All-Season", "Car", 2950.00, 32, 1),
        ("MRF", "Nylogrip Zapper", "90/90-12", "Tubeless", "All-Season", "Two-Wheeler", 1350.00, 40, 1),
        ("CEAT", "Gripp XL", "100/90-17", "Tube", "All-Season", "Two-Wheeler", 1750.00, 24, 1),
        ("Continental", "CrossContact", "205/65 R15", "Tubeless", "All-Season", "SUV", 6400.00, 16, 1),
        ("Bridgestone", "B290", "155/65 R13", "Tubeless", "Summer", "Car", 3400.00, 20, 1),
    ]
    cur.executemany(
        """INSERT INTO tyres (brand, model, size, tyre_type, season, vehicle_type, price, stock_quantity, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        tyres_data
    )

    # 20. ACCESSORIES
    accessories_data = [
        ("Smart 4K Front & Rear Dash Cam", "Electronics", "Ultra HD dual recording with GPS, Wi-Fi, and 24h parking surveillance mode", "Universal", 4999.00, 40, 1),
        ("Digital Cordless Tyre Inflator", "Maintenance Tools", "Rechargeable 150 PSI auto-shutoff electric air compressor with LED light", "Universal", 2499.00, 65, 1),
        ("Heavy Duty All-Weather Trunk Cargo Liner", "Interior Protection", "Laser measured waterproof odorless TPE cargo tray", "SUV / Sedan", 1999.00, 25, 1),
        ("Bluetooth 5.3 OBD2 Diagnostic Scanner", "Electronics", "Wireless vehicle fault code scanner compatible with iOS and Android", "Universal OBD2", 1299.00, 80, 1),
    ]
    cur.executemany(
        """INSERT INTO accessories (name, category, description, compatible_vehicles, price, stock_quantity, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        accessories_data
    )

    # 21. ACCESSORY_ORDERS
    cur.execute(
        """INSERT INTO accessory_orders (order_number, user_id, total_amount, shipping_address, order_status, payment_status)
           VALUES ('ORD-2026-0001', 6, 7498.00, 'Mavoor Road, Kozhikode, Kerala 673001', 'delivered', 'paid')"""
    )

    # 22. ACCESSORY_ORDER_ITEMS
    cur.executemany(
        """INSERT INTO accessory_order_items (order_id, accessory_id, tyre_id, item_type, quantity, unit_price, subtotal)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        [
            (1, 1, None, 'accessory', 1, 4999.00, 4999.00),
            (1, 2, None, 'accessory', 1, 2499.00, 2499.00),
        ]
    )

    # 23. PASSWORD_RESET_TOKENS
    import hashlib
    sample_seed_token_hash = hashlib.sha256(b"demo-sample-reset-token-used-99124").hexdigest()
    cur.execute(
        """INSERT INTO password_reset_tokens (user_id, token_hash, expires_at, used, used_at)
           VALUES (7, ?, '2026-09-01 12:00:00', 1, '2026-09-01 12:15:00')""",
        (sample_seed_token_hash,)
    )

    conn.commit()
    print("[OK] Successfully seeded all tables with Kerala, India development fixtures (4 Workshops, 16 Mechanics).")

if __name__ == "__main__":
    seed_database(force=True)
