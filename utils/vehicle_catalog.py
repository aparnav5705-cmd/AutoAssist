"""
Centralized Vehicle & Service Catalog for AutoAssist.
Targets practical multi-brand independent workshops servicing older passenger cars
and everyday two-wheelers (motorcycles and scooters).
"""

VEHICLE_CATEGORIES = [
    {"id": "Car", "label": "Cars", "plural": "Cars", "icon": "bi-car-front-fill"},
    {"id": "Two-Wheeler", "label": "Two-Wheelers", "plural": "Two-Wheelers", "icon": "bi-bicycle"},
]

# Category -> Brand -> List of Model definitions
VEHICLE_CATALOG = {
    "Car": {
        "Maruti Suzuki": [
            {"model": "Maruti 800", "type": "Hatchback"},
            {"model": "Alto", "type": "Hatchback"},
            {"model": "Wagon R", "type": "Hatchback"},
            {"model": "Swift (Older Generations)", "type": "Hatchback"},
            {"model": "Zen", "type": "Hatchback"},
            {"model": "Omni", "type": "Van / MPV"},
            {"model": "Esteem", "type": "Sedan"},
        ],
        "Hyundai": [
            {"model": "Santro", "type": "Hatchback"},
            {"model": "Getz", "type": "Hatchback"},
            {"model": "i10", "type": "Hatchback"},
            {"model": "i20 (Older Generations)", "type": "Hatchback"},
            {"model": "Accent", "type": "Sedan"},
        ],
        "Tata": [
            {"model": "Indica", "type": "Hatchback"},
            {"model": "Nano", "type": "Hatchback"},
            {"model": "Indigo", "type": "Sedan"},
        ],
        "Toyota": [
            {"model": "Qualis", "type": "MUV"},
            {"model": "Innova (Older Models)", "type": "MPV"},
        ],
        "Mahindra": [
            {"model": "Bolero", "type": "SUV / MUV"},
            {"model": "Scorpio (Older Models)", "type": "SUV"},
        ],
        "Honda": [
            {"model": "City (Older Generations)", "type": "Sedan"},
        ],
    },
    "Two-Wheeler": {
        "Hero": [
            {"model": "Splendor", "type": "Motorcycle"},
            {"model": "Passion", "type": "Motorcycle"},
            {"model": "Pleasure", "type": "Scooter"},
        ],
        "Honda": [
            {"model": "Shine", "type": "Motorcycle"},
            {"model": "Unicorn", "type": "Motorcycle"},
            {"model": "Activa", "type": "Scooter"},
        ],
        "Bajaj": [
            {"model": "Pulsar", "type": "Motorcycle"},
            {"model": "Discover", "type": "Motorcycle"},
        ],
        "TVS": [
            {"model": "Apache", "type": "Motorcycle"},
            {"model": "Jupiter", "type": "Scooter"},
            {"model": "Scooty Pep+", "type": "Scooter"},
        ],
        "Royal Enfield": [
            {"model": "Classic 350", "type": "Motorcycle"},
        ],
        "Yamaha": [
            {"model": "FZ", "type": "Motorcycle"},
        ],
        "Suzuki": [
            {"model": "Access", "type": "Scooter"},
        ],
    },
}

FUEL_TYPES_BY_CATEGORY = {
    "Car": ["Petrol", "Diesel", "CNG", "LPG"],
    "Two-Wheeler": ["Petrol"],
}

# Standard service options tailored by vehicle category
SERVICE_OPTIONS_BY_CATEGORY = {
    "Car": [
        {
            "name": "General Service",
            "category": "Scheduled Maintenance",
            "description": "Complete periodic car inspection, fluid top-ups, spark plug & air filter cleaning, and road test.",
            "price": 1499.00,
            "duration": 90,
            "icon": "wrench",
        },
        {
            "name": "Engine Repair",
            "category": "Engine & Mechanical",
            "description": "Timing belt/chain check, gasket & seal repair, compression testing, cooling & overheating diagnostics.",
            "price": 3499.00,
            "duration": 180,
            "icon": "gear-wide-connected",
        },
        {
            "name": "Oil Change",
            "category": "Scheduled Maintenance",
            "description": "Engine oil drain and refill with multi-grade mineral/semi-synthetic oil and new oil filter.",
            "price": 1299.00,
            "duration": 45,
            "icon": "droplet-fill",
        },
        {
            "name": "Brake Repair",
            "category": "Brakes & Safety",
            "description": "Front brake pad & rear shoe replacement, drum/disc cleaning, caliper greasing, and brake oil bleed.",
            "price": 1699.00,
            "duration": 75,
            "icon": "disc",
        },
        {
            "name": "Battery Replacement",
            "category": "Electrical & Battery",
            "description": "Battery load test, alternator charging check, terminal cleaning, and new OEM battery fitment.",
            "price": 3999.00,
            "duration": 45,
            "icon": "battery-charging",
        },
        {
            "name": "AC Repair",
            "category": "HVAC & AC Service",
            "description": "AC gas refill, compressor & condenser inspection, cooling coil wash, and cabin blower servicing.",
            "price": 1899.00,
            "duration": 90,
            "icon": "snow",
        },
        {
            "name": "Tyre Replacement",
            "category": "Tyres & Alignment",
            "description": "Tyre unmounting, new tyre fitment, valve stem check, wheel balancing, and alignment inspection.",
            "price": 3299.00,
            "duration": 60,
            "icon": "circle",
        },
        {
            "name": "Denting and Painting",
            "category": "Body & Paint Care",
            "description": "Panel dent removal, rust treatment, putty leveling, primer coat, and colour-matched spray painting.",
            "price": 2999.00,
            "duration": 240,
            "icon": "brush",
        },
        {
            "name": "Clutch and Gearbox Repair",
            "category": "Clutch & Transmission",
            "description": "Clutch plate, pressure plate & release bearing replacement, gear oil top-up, and linkage tuning.",
            "price": 4499.00,
            "duration": 180,
            "icon": "sliders",
        },
    ],
    "Two-Wheeler": [
        {
            "name": "General Service",
            "category": "Scheduled Maintenance",
            "description": "Complete bike/scooter tune-up, carburettor/throttle cleaning, air filter wash, cable & brake adjustment.",
            "price": 499.00,
            "duration": 60,
            "icon": "wrench",
        },
        {
            "name": "Engine Repair",
            "category": "Engine & Mechanical",
            "description": "Piston ring & valve clearance tuning, head gasket service, timing chain check, and smoke/noise fix.",
            "price": 1499.00,
            "duration": 150,
            "icon": "gear-wide-connected",
        },
        {
            "name": "Oil Change",
            "category": "Scheduled Maintenance",
            "description": "4T engine oil replacement, strainer screen cleaning, and gear oil top-up (for scooters).",
            "price": 449.00,
            "duration": 30,
            "icon": "droplet-fill",
        },
        {
            "name": "Brake Repair",
            "category": "Brakes & Safety",
            "description": "Brake shoe / disc pad replacement, drum cleaning, cable lubrication, and lever play adjustment.",
            "price": 399.00,
            "duration": 45,
            "icon": "disc",
        },
        {
            "name": "Chain Adjustment and Lubrication",
            "category": "Drive Chain & Transmission",
            "description": "Drive chain slack tightening, sprocket wear check, kerosene wash, and anti-fling chain lube spray.",
            "price": 249.00,
            "duration": 30,
            "icon": "link-45deg",
        },
        {
            "name": "Battery Replacement",
            "category": "Electrical & Battery",
            "description": "12V two-wheeler battery health check, rectifier/regulator test, and new sealed battery installation.",
            "price": 1299.00,
            "duration": 30,
            "icon": "battery-charging",
        },
        {
            "name": "Tyre Replacement",
            "category": "Tyres & Alignment",
            "description": "Front/rear two-wheeler tyre & tube replacement, rim bend check, and air pressure calibration.",
            "price": 1399.00,
            "duration": 45,
            "icon": "circle",
        },
        {
            "name": "Puncture Repair",
            "category": "Tyres & Alignment",
            "description": "Tubeless mushroom plug or tube patch repair, valve pin replacement, and rim leak testing.",
            "price": 149.00,
            "duration": 20,
            "icon": "tools",
        },
        {
            "name": "Clutch and Gear Repair",
            "category": "Clutch & Transmission",
            "description": "Clutch plate replacement, clutch cable renewal, CVT roller/belt check (scooters), and gear shift tuning.",
            "price": 1199.00,
            "duration": 90,
            "icon": "sliders",
        },
    ],
}

# Build fast lookup sets for category inference
_TWO_WHEELER_BRANDS = {b.lower() for b in VEHICLE_CATALOG["Two-Wheeler"]}
_TWO_WHEELER_MODELS = {
    m["model"].lower()
    for models in VEHICLE_CATALOG["Two-Wheeler"].values()
    for m in models
}
_CAR_ONLY_BRANDS = {b.lower() for b in VEHICLE_CATALOG["Car"] if b.lower() != "honda"}
_CAR_MODELS = {
    m["model"].lower()
    for models in VEHICLE_CATALOG["Car"].values()
    for m in models
}


def normalize_vehicle_type(value: str, brand: str = "", model: str = "") -> str:
    """
    Normalize vehicle category strings into 'Car' or 'Two-Wheeler'.
    Infers from brand/model if value is blank or unrecognized.
    """
    if value:
        v = value.strip().lower()
        if v in ("two-wheeler", "two-wheelers", "two wheeler", "two wheelers", "bike", "scooter", "motorcycle"):
            return "Two-Wheeler"
        if v in ("car", "cars", "sedan", "hatchback", "suv", "mpv", "muv", "van"):
            return "Car"

    m_low = (model or "").strip().lower()
    b_low = (brand or "").strip().lower()

    if m_low in _TWO_WHEELER_MODELS or any(kw in m_low for kw in ("activa", "splendor", "passion", "pulsar", "discover", "apache", "jupiter", "scooty", "classic 350", "access", "pleasure", "shine", "unicorn")):
        return "Two-Wheeler"
    if b_low in ("hero", "bajaj", "tvs", "royal enfield", "yamaha", "suzuki"):
        return "Two-Wheeler"
    if m_low in _CAR_MODELS or b_low in _CAR_ONLY_BRANDS:
        return "Car"
    return "Car"


def get_catalog_payload() -> dict:
    """Return full JSON-safe vehicle and service catalog for templates."""
    return {
        "categories": VEHICLE_CATEGORIES,
        "catalog": VEHICLE_CATALOG,
        "fuel_types": FUEL_TYPES_BY_CATEGORY,
        "services": SERVICE_OPTIONS_BY_CATEGORY,
    }
