from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")  # 'workshop_admin', 'mechanic', 'customer'
    status = db.Column(db.String(20), nullable=False, default="active")   # 'active', 'inactive'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    vehicles = db.relationship("Vehicle", backref="customer", lazy=True, foreign_keys="Vehicle.user_id", cascade="all, delete-orphan")
    customer_bookings = db.relationship("Booking", backref="customer", lazy=True, foreign_keys="Booking.user_id", cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        if "full_name" in kwargs and "name" not in kwargs:
            kwargs["name"] = kwargs.pop("full_name")
        super().__init__(**kwargs)

    @property
    def full_name(self):
        return self.name

    @full_name.setter
    def full_name(self, value):
        self.name = value

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_workshop_admin(self):
        return self.role == "workshop_admin"

    @property
    def is_mechanic(self):
        return self.role == "mechanic"

    @property
    def is_customer(self):
        return self.role == "customer"

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.name,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<User {self.id}: {self.name} ({self.role})>"


class Vehicle(db.Model):
    __tablename__ = "vehicles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    vehicle_type = db.Column(db.String(30), nullable=False, default="Car")
    registration_number = db.Column(db.String(50), unique=True, nullable=False)
    brand = db.Column(db.String(100), nullable=False, default="")
    model = db.Column(db.String(100), nullable=False)
    year = db.Column(db.Integer, nullable=False, default=2015)
    variant = db.Column(db.String(100), nullable=True)
    fuel_type = db.Column(db.String(50), nullable=True, default="Petrol")
    color = db.Column(db.String(50), nullable=True)
    odometer = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    bookings = db.relationship("Booking", backref="vehicle", lazy=True, cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        if "customer_id" in kwargs and "user_id" not in kwargs:
            kwargs["user_id"] = kwargs.pop("customer_id")
        if "make" in kwargs and "brand" not in kwargs:
            kwargs["brand"] = kwargs.pop("make")
        super().__init__(**kwargs)

    @property
    def customer_id(self):
        return self.user_id

    @customer_id.setter
    def customer_id(self, value):
        self.user_id = value

    @property
    def make(self):
        return self.brand

    @make.setter
    def make(self, value):
        self.brand = value

    def to_dict(self):
        return {
            "id": self.id,
            "customer_id": self.user_id,
            "vehicle_type": self.vehicle_type or "Car",
            "registration_number": self.registration_number,
            "make": self.brand,
            "model": self.model,
            "year": self.year,
            "fuel_type": self.fuel_type,
            "color": self.color,
            "odometer": self.odometer
        }

    def __repr__(self):
        return f"<Vehicle {self.id}: [{self.vehicle_type}] {self.brand} {self.model} ({self.registration_number})>"


class Service(db.Model):
    __tablename__ = "services"

    id = db.Column(db.Integer, primary_key=True)
    workshop_id = db.Column(db.Integer, db.ForeignKey("workshops.id"), nullable=True)
    category_id = db.Column(db.Integer, nullable=True)
    vehicle_type = db.Column(db.String(30), nullable=False, default="Both")
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False, default=0.0)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    estimated_duration = db.Column(db.Integer, default=60)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    bookings = db.relationship("Booking", backref="service", lazy=True)

    def __init__(self, **kwargs):
        if "service_name" in kwargs and "name" not in kwargs:
            kwargs["name"] = kwargs.pop("service_name")
        super().__init__(**kwargs)

    @property
    def service_name(self):
        return self.name

    @service_name.setter
    def service_name(self, value):
        self.name = value

    def to_dict(self):
        return {
            "id": self.id,
            "workshop_id": self.workshop_id,
            "vehicle_type": self.vehicle_type or "Both",
            "service_name": self.name,
            "name": self.name,
            "description": self.description,
            "price": self.price,
            "is_active": self.is_active,
            "estimated_duration": self.estimated_duration
        }

    def __repr__(self):
        return f"<Service {self.id}: {self.name} (₹{self.price})>"


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    booking_number = db.Column(db.String(50), unique=True, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    workshop_id = db.Column(db.Integer, db.ForeignKey("workshops.id"), nullable=False, default=1)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey("services.id"), nullable=True)
    assigned_mechanic_id = db.Column(db.Integer, db.ForeignKey("mechanics.id"), nullable=True)
    booking_date = db.Column(db.String(50), nullable=False)
    preferred_time_slot = db.Column(db.String(50), default="10:00 AM")
    status = db.Column(db.String(50), nullable=False, default="pending")
    notes = db.Column(db.Text, nullable=True)
    inspection_findings = db.Column(db.Text, nullable=True)
    work_performed = db.Column(db.Text, nullable=True)
    mechanic_notes = db.Column(db.Text, nullable=True)
    review_notes = db.Column(db.Text, nullable=True)
    service_start_time = db.Column(db.DateTime, nullable=True)
    completion_time = db.Column(db.DateTime, nullable=True)
    total_estimated_cost = db.Column(db.Float, default=0.0)
    final_amount = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    workshop = db.relationship("Workshop", backref="workshop_bookings", lazy=True, foreign_keys=[workshop_id])
    assigned_mechanic = db.relationship("Mechanic", backref="mechanic_bookings", lazy=True, foreign_keys=[assigned_mechanic_id])

    def __init__(self, **kwargs):
        if "customer_id" in kwargs and "user_id" not in kwargs:
            kwargs["user_id"] = kwargs.pop("customer_id")
        if "mechanic_id" in kwargs and "assigned_mechanic_id" not in kwargs:
            kwargs["assigned_mechanic_id"] = kwargs.pop("mechanic_id")
        super().__init__(**kwargs)
        if not self.booking_number:
            import time
            self.booking_number = f"BK-{int(time.time())}"

    @property
    def customer_id(self):
        return self.user_id

    @customer_id.setter
    def customer_id(self, value):
        self.user_id = value

    @property
    def mechanic_id(self):
        return self.assigned_mechanic_id

    @mechanic_id.setter
    def mechanic_id(self, value):
        self.assigned_mechanic_id = value

    def to_dict(self):
        return {
            "id": self.id,
            "booking_number": self.booking_number,
            "customer_id": self.user_id,
            "vehicle_id": self.vehicle_id,
            "service_id": self.service_id,
            "mechanic_id": self.assigned_mechanic_id,
            "booking_date": self.booking_date,
            "status": self.status,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<Booking {self.id} ({self.booking_number}): {self.status}>"


class Workshop(db.Model):
    __tablename__ = "workshops"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    address = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    pincode = db.Column(db.String(20), nullable=True)
    postal_code = db.Column(db.String(20), nullable=True)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    opening_time = db.Column(db.String(50), default="08:00 AM")
    closing_time = db.Column(db.String(50), default="06:00 PM")
    approval_status = db.Column(db.String(20), default="approved")
    active_status = db.Column(db.String(20), default="active")
    status = db.Column(db.String(20), default="active")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Workshop {self.id}: {self.name}>"


class Mechanic(db.Model):
    __tablename__ = "mechanics"

    id = db.Column(db.Integer, primary_key=True)
    workshop_id = db.Column(db.Integer, db.ForeignKey("workshops.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    specialization = db.Column(db.String(150), nullable=True)
    experience_years = db.Column(db.Integer, default=0)
    availability_status = db.Column(db.String(20), default="available")
    employment_status = db.Column(db.String(20), default="active")
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Mechanic {self.id}: {self.name}>"
