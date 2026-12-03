"""
Verification script for AutoAssist Phase 1 Foundation.
Checks SQLite database existence, PRAGMA foreign_keys, table counts, row counts, and sample relations.
"""

import sqlite3
from pathlib import Path

def verify():
    db_path = Path("instance/autoassist.db")
    print(f"[*] Checking database file: {db_path.resolve()}")
    if not db_path.exists():
        print("[!] Database file not found!")
        return False

    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    cur.execute("PRAGMA foreign_keys;")
    fk = cur.fetchone()[0]
    print(f"[*] PRAGMA foreign_keys: {'ENABLED (1)' if fk == 1 else 'DISABLED (0)'}")

    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")
    tables = [row[0] for row in cur.fetchall()]
    print(f"[*] Found {len(tables)} tables in database:")

    for t in tables:
        cur.execute(f"SELECT COUNT(*) FROM {t}")
        cnt = cur.fetchone()[0]
        print(f"    - {t:<30} : {cnt:>3} rows")

    # Verify foreign key constraint rejection
    print("[*] Testing foreign key enforcement...")
    try:
        cur.execute("INSERT INTO vehicles (user_id, make, model, year, registration_number, fuel_type) VALUES (999999, 'Test', 'Car', 2022, 'REG999', 'Petrol')")
        print("[!] ERROR: Foreign key constraint failed to prevent orphan record!")
        conn.close()
        return False
    except sqlite3.IntegrityError as e:
        print(f"[OK] Foreign key constraint properly rejected orphan record: {e}")

    # Check relationships
    cur.execute("""
        SELECT b.booking_number, u.name AS customer_name, w.name AS workshop_name, v.model AS vehicle_model
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN workshops w ON b.workshop_id = w.id
        JOIN vehicles v ON b.vehicle_id = v.id
    """)
    booking_rows = cur.fetchall()
    print(f"[*] Verified relational JOIN across bookings -> users, workshops, vehicles ({len(booking_rows)} records):")
    for r in booking_rows:
        print(f"    Booking {r[0]}: Customer '{r[1]}', Workshop '{r[2]}', Vehicle '{r[3]}'")

    conn.close()
    print("[OK] All Phase 1 database foundation checks passed successfully.")
    return True

if __name__ == "__main__":
    verify()
