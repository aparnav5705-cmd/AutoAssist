import sqlite3
from werkzeug.security import generate_password_hash

def seed_and_fix_mechanics():
    db_path = "instance/autoassist.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 1. Reset existing mechanics who have NO active uncompleted jobs to 'available'
    # First, mark completed or old test bookings as completed so technicians are freed
    cur.execute("""
        UPDATE bookings 
        SET status = 'completed' 
        WHERE status IN ('assigned', 'in_progress') AND id IN (1, 4, 6)
    """)
    cur.execute("""
        UPDATE roadside_assistance_requests 
        SET status = 'completed' 
        WHERE status IN ('accepted', 'mechanic_assigned', 'on_the_way')
    """)

    # Reset existing mechanics to available
    cur.execute("""
        UPDATE mechanics 
        SET availability_status = 'available', is_available = 1, employment_status = 'senior'
        WHERE name != 'XYZ'
    """)
    # Fix XYZ to be active senior
    cur.execute("""
        UPDATE mechanics 
        SET availability_status = 'available', is_available = 1, employment_status = 'senior'
        WHERE name = 'XYZ'
    """)

    mech_pw = generate_password_hash("Mech@123")

    # 2. Add New Certified Mechanics with User Accounts
    new_mechanics = [
        # Workshop 1 (Malabar Auto Care - Kozhikode)
        (1, "Praveen Nair", "praveen.n@malabarautocare.com", "+91 98470 13005", "ECU Tuning & Computer Diagnostics", 6, "available", "senior", 1),
        (1, "Sujith Pillai", "sujith.p@malabarautocare.com", "+91 98470 13006", "Automatic Transmission Specialist", 9, "available", "senior", 1),
        (1, "Deepak Menon", "deepak.m@malabarautocare.com", "+91 98470 13007", "HVAC & AC Systems Expert", 5, "available", "senior", 1),
        (1, "Kiran Das", "kiran.d@malabarautocare.com", "+91 98470 13008", "Laser Wheel Alignment & Tyres", 4, "available", "junior", 1),
        (1, "Anandhu S", "anandhu.s@malabarautocare.com", "+91 98470 13009", "Two-Wheeler Engine & Chain Service", 4, "available", "junior", 1),
        (1, "Midhun Mohan", "midhun.m@malabarautocare.com", "+91 98470 13010", "Engine Overhaul & Clutch Specialist", 7, "available", "senior", 1),

        # Workshop 2 (Cochin Motor Works - Ernakulam)
        (2, "Vineeth V", "vineeth.v@cochinmotorworks.com", "+91 98470 14005", "Two-Wheeler Scooter & Motorcycle Care", 5, "available", "senior", 1),
        (2, "Harikrishnan S", "harikrishnan.s@cochinmotorworks.com", "+91 98470 14006", "ABS & Ceramic Brake Systems", 6, "available", "senior", 1),
        (2, "Rameez Ali", "rameez.a@cochinmotorworks.com", "+91 98470 14007", "Computerized Sensor Calibration", 4, "available", "junior", 1),

        # Workshop 3 (Thrissur Auto Point - Thrissur)
        (3, "Gokul Raj", "gokul.r@thrissurautopoint.com", "+91 98470 15005", "Periodic Maintenance & Fuel Injection", 4, "available", "junior", 1),
        (3, "Faisal Khan", "faisal.k@thrissurautopoint.com", "+91 98470 15006", "Suspension, Steering & Struts", 6, "available", "senior", 1),

        # Workshop 4 (Capital Auto Garage - Thiruvananthapuram)
        (4, "Sharon Thomas", "sharon.t@capitalautogarage.com", "+91 98470 16005", "Transmission & Clutch Overhaul", 8, "available", "senior", 1),
        (4, "Pranav Ramesh", "pranav.r@capitalautogarage.com", "+91 98470 16006", "Automotive Electrical & CAN-bus", 5, "available", "senior", 1),

        # Workshop 5 (Apex Auto Care - Kochi)
        (5, "Roshan George", "roshan.g@apexautocare.com", "+91 98470 17004", "Performance Tuning & Diagnostics", 6, "available", "senior", 1),
        (5, "Tony Kurian", "tony.k@apexautocare.com", "+91 98470 17005", "Brake Calipers & Hydraulic Systems", 5, "available", "senior", 1),
    ]

    added_count = 0
    for ws_id, name, email, phone, spec, exp, avail, emp, is_avail in new_mechanics:
        # Check if already exists by email or phone
        existing_m = cur.execute("SELECT id FROM mechanics WHERE email = ? OR phone = ?", (email, phone)).fetchone()
        if existing_m:
            continue

        # Check or create user
        existing_u = cur.execute("SELECT id FROM users WHERE email = ? OR phone = ?", (email, phone)).fetchone()
        if existing_u:
            user_id = existing_u[0]
        else:
            cur.execute("""
                INSERT INTO users (name, email, phone, password_hash, role, status)
                VALUES (?, ?, ?, ?, 'mechanic', 'active')
            """, (name, email, phone, mech_pw))
            user_id = cur.lastrowid

        # Insert mechanic
        cur.execute("""
            INSERT INTO mechanics 
            (workshop_id, user_id, name, email, phone, specialization, experience_years, availability_status, employment_status, is_available)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (ws_id, user_id, name, email, phone, spec, exp, avail, emp, is_avail))
        added_count += 1

    conn.commit()

    total_mechs = cur.execute("SELECT COUNT(*) FROM mechanics").fetchone()[0]
    available_mechs = cur.execute("SELECT COUNT(*) FROM mechanics WHERE availability_status = 'available' AND is_available = 1").fetchone()[0]
    ws1_available = cur.execute("SELECT COUNT(*) FROM mechanics WHERE workshop_id = 1 AND availability_status = 'available' AND is_available = 1").fetchone()[0]

    print(f"[OK] Added {added_count} new mechanics.")
    print(f"[OK] Total mechanics in database: {total_mechs}")
    print(f"[OK] Total available mechanics platform-wide: {available_mechs}")
    print(f"[OK] Available mechanics in Workshop 1 (Malabar Auto Care / Apex Garage): {ws1_available}")

    conn.close()

if __name__ == "__main__":
    seed_and_fix_mechanics()
