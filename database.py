import sqlite3
import os
from pathlib import Path
from flask import current_app, g

def get_db(db_path=None):
    """
    Get a database connection for the current request context or standalone usage.
    Enforces foreign keys and returns sqlite3.Row objects.
    """
    if db_path is None:
        if current_app:
            db_path = current_app.config.get("DATABASE")
        else:
            from config import DevelopmentConfig
            db_path = DevelopmentConfig.DATABASE

    # If within a Flask application context, cache connection on `g`
    if current_app:
        if "db" not in g:
            # Ensure the directory exists
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(db_path, timeout=30.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA busy_timeout = 30000;")
            ensure_booking_columns(conn)
            g.db = conn
        return g.db

    # Standalone connection (e.g. for scripts, seed, migrations)
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    ensure_booking_columns(conn)
    return conn

def close_db(e=None):
    """Close the database connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()

def ensure_booking_columns(conn):
    """Ensure all workflow, invoice, and payment columns exist across database tables."""
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bookings'")
        if cur.fetchone():
            existing = [r[1] for r in conn.execute("PRAGMA table_info(bookings)").fetchall()]
            cols = [
                ("inspection_findings", "TEXT"),
                ("work_performed", "TEXT"),
                ("mechanic_notes", "TEXT"),
                ("review_notes", "TEXT"),
                ("service_start_time", "TIMESTAMP"),
                ("completion_time", "TIMESTAMP")
            ]
            for col, col_type in cols:
                if col not in existing:
                    conn.execute(f"ALTER TABLE bookings ADD COLUMN {col} {col_type};")

        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='mechanics'")
        if cur.fetchone():
            existing_m = [r[1] for r in conn.execute("PRAGMA table_info(mechanics)").fetchall()]
            if "updated_at" not in existing_m:
                conn.execute("ALTER TABLE mechanics ADD COLUMN updated_at TIMESTAMP;")

        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='invoices'")
        if cur.fetchone():
            existing_i = [r[1] for r in conn.execute("PRAGMA table_info(invoices)").fetchall()]
            if "paid_at" not in existing_i:
                conn.execute("ALTER TABLE invoices ADD COLUMN paid_at TIMESTAMP;")
            # Backfill paid_at for existing paid invoices
            conn.execute("UPDATE invoices SET paid_at = issued_at WHERE status = 'paid' AND paid_at IS NULL;")

        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='accessory_orders'")
        if cur.fetchone():
            existing_o = [r[1] for r in conn.execute("PRAGMA table_info(accessory_orders)").fetchall()]
            o_cols = [
                ("invoice_number", "TEXT"),
                ("payment_method", "TEXT"),
                ("payment_transaction_id", "TEXT"),
                ("paid_at", "TIMESTAMP")
            ]
            for col, col_type in o_cols:
                if col not in existing_o:
                    conn.execute(f"ALTER TABLE accessory_orders ADD COLUMN {col} {col_type};")

            # Backfill invoice_number and payment details for existing orders
            conn.execute("""
                UPDATE accessory_orders 
                SET invoice_number = 'INV-' || order_number 
                WHERE invoice_number IS NULL OR invoice_number = '';
            """)
            conn.execute("""
                UPDATE accessory_orders 
                SET payment_method = 'card', paid_at = created_at, payment_transaction_id = 'TXN-' || order_number 
                WHERE payment_status = 'paid' AND (payment_method IS NULL OR payment_method = '');
            """)

        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='vehicles'")
        if cur.fetchone():
            existing_v = [r[1] for r in conn.execute("PRAGMA table_info(vehicles)").fetchall()]
            if "vehicle_type" not in existing_v:
                conn.execute("ALTER TABLE vehicles ADD COLUMN vehicle_type TEXT NOT NULL DEFAULT 'Car';")

        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='services'")
        if cur.fetchone():
            existing_s = [r[1] for r in conn.execute("PRAGMA table_info(services)").fetchall()]
            if "vehicle_type" not in existing_s:
                conn.execute("ALTER TABLE services ADD COLUMN vehicle_type TEXT NOT NULL DEFAULT 'Both';")

        cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='tyres'")
        tyres_row = cur.fetchone()
        if tyres_row and tyres_row[0] and "Two-Wheeler" not in tyres_row[0]:
            conn.execute("PRAGMA foreign_keys = OFF;")
            conn.execute("""
                CREATE TABLE tyres_new (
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
            """)
            conn.execute("""
                INSERT INTO tyres_new (id, brand, model, size, tyre_type, season, vehicle_type, price, stock_quantity, is_active, created_at)
                SELECT id, brand, model, size, tyre_type, season, vehicle_type, price, stock_quantity, is_active, created_at FROM tyres;
            """)
            conn.execute("DROP TABLE tyres;")
            conn.execute("ALTER TABLE tyres_new RENAME TO tyres;")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tyres_search ON tyres(brand, model, size, vehicle_type, is_active);")
            conn.execute("PRAGMA foreign_keys = ON;")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS maintenance_reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
                workshop_id INTEGER REFERENCES workshops(id) ON DELETE SET NULL,
                reminder_type TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                due_date DATE NOT NULL,
                notes TEXT,
                status TEXT NOT NULL DEFAULT 'upcoming',
                is_completed INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """)

        conn.commit()
    except Exception:
        pass

def init_db(db_path=None, schema_path=None):
    """
    Initialize the database using schema.sql.
    Automatically creates the instance directory and database file.
    """
    base_dir = Path(__file__).resolve().parent
    if schema_path is None:
        schema_path = base_dir / "schema.sql"
    if db_path is None:
        if current_app:
            db_path = current_app.config.get("DATABASE")
        else:
            from config import DevelopmentConfig
            db_path = DevelopmentConfig.DATABASE

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = get_db(db_path)
    conn.executescript(schema_sql)
    conn.commit()
    ensure_booking_columns(conn)

    if not current_app:
        conn.close()

def query_db(query, args=(), one=False, db=None):
    """
    Execute a parameterized SELECT query.
    Returns a single row or list of rows (sqlite3.Row).
    """
    conn = db or get_db()
    cur = conn.execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

def execute_db(query, args=(), commit=True, db=None):
    """
    Execute an INSERT, UPDATE, or DELETE parameterized query.
    Returns cursor with lastrowid and rowcount.
    """
    conn = db or get_db()
    cur = conn.execute(query, args)
    if commit:
        conn.commit()
    return cur
