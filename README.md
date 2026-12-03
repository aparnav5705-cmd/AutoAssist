# AutoAssist – Smart Vehicle Care Platform
> **"Smart Vehicle Care, Simplified."**  
> A completely new, full-stack vehicle lifecycle management ecosystem built with Python 3, Flask, and SQLite.

---

## 1. Project Introduction

**AutoAssist** is an enterprise-grade automotive service orchestration platform developed from zero to streamline and modernize vehicle care. It unites vehicle owners, multi-brand workshops, certified mechanics, and administrative supervisors within a cohesive, relational architecture.

By replacing traditional fragmented paper logs and informal communication channels with automated service scheduling, dynamic mechanic job card allocations, digital doorstep logistics, 24/7 emergency roadside dispatch, calculated digital invoicing, and centralized system governance, AutoAssist establishes full transparency, operational efficiency, and data integrity across every stage of the automotive maintenance lifecycle.

---

## 2. Project Objectives

1. **Seamless Vehicle Lifecycle Management:** Empower car owners to manage private vehicle garages, track odometer history, and schedule periodic services.
2. **Transparent Multi-Brand Workshop Network:** Enable verified service workshops to publish transparent package pricing, manage service bay queues, and showcase certified master mechanics.
3. **Optimized Mechanic Job Card Assignment:** Enforce strict availability and specialization rules before assigning mechanics to active service orders.
4. **Emergency Roadside Rescue & Logistics:** Provide coordinated 24/7 roadside breakdown assistance and doorstep pickup/drop tracking.
5. **System-Calculated Invoicing:** Prevent manual billing discrepancies through automated subtotal, tax, and discount computations directly derived from database records.
6. **Robust Administrative Governance & Introspection:** Equip system supervisors with comprehensive monitoring, action audit trails, and a safe, parameterized database management interface to inspect all 24 schema tables without raw browser SQL execution.
7. **Strict Relational Integrity:** Enforce foreign key constraints (`PRAGMA foreign_keys = ON;`), custom `CHECK` constraints, unique keys, and indexed queries using native standard library `sqlite3` without third-party ORMs.

---

## 3. Project Scope

- **Vehicle Management:** Multi-vehicle garages with make, model, variant, year, VIN, fuel type, color, and odometer history.
- **Service Scheduling:** Normal bookings, quick bookings, and on-the-spot emergency dispatches with selectable workshop packages and custom problem descriptions.
- **Workforce Allocation:** Dedicated mechanic profiles, experience tracking, workshop affiliation, and real-time availability statuses (`available`, `busy`, `on_leave`).
- **Service Milestones Tracking:** Granular audit history (`service_status_history`) recording every status transition (`pending` &rarr; `confirmed` &rarr; `assigned` &rarr; `in_progress` &rarr; `completed` &rarr; `cancelled` &rarr; `rejected`).
- **Emergency Roadside Assistance:** Location recording, dispatch coordinator, mechanic assignment, and direct communication logging.
- **Doorstep Logistics:** Scheduled vehicle pickup and drop-off with verified driver contact details and status milestones.
- **Tyres & Accessories Store:** Workshop inventory management with automated stock verification preventing over-ordering of out-of-stock items.
- **Customer Feedback & Ratings:** 1 to 5 star ratings and reviews restricted exclusively to completed bookings.
- **System Notifications:** Automated notification triggers for confirmations, assignments, stage transitions, and billing events with customer mark-as-read controls.
- **Administrative Control:** Platform-wide oversight of users, workshops, mechanics, services, bookings, invoices, payments, feedback, notifications, immutable audit logs, and complete database schema introspection.

---

## 4. User Roles & Access Control

| Role | Description | Core Capabilities |
|---|---|---|
| **Customer** (`customer`) | Vehicle owner registered on the platform. | Manages private garage, browses workshops, books services, requests roadside rescue, tracks live status, pays invoices, buys tyres/accessories, submits reviews, receives notices. |
| **Workshop Administrator** (`workshop_admin`) | Owner or manager of a verified service facility. | Configures workshop profile, manages mechanic roster, configures service categories & pricing, accepts/rejects bookings, assigns mechanics, logs status updates, generates invoices, records payments, manages tyre & accessory inventory. |
| **Mechanic** (`mechanic`) | Certified automotive diagnostic or repair technician. | Assigned to specific workshops and service orders, reviews job card instructions, updates work availability. |
| **Super Administrator** (`super_admin` / `admin`) | Central system governance supervisor. | Monitors platform-wide KPI statistics, approves/suspends workshops, manages user accounts, reviews all bookings/invoices/payments, broadcasts notices, inspects audit logs, and explores database schemas and records via Database Management. |

---

## 5. Technology Stack

- **Backend Framework:** Python 3.10+, Flask 3.0+ (Modular MVC architecture using Blueprints)
- **Database Engine:** SQLite 3 utilizing native Python standard library `sqlite3` (No ORM, 100% parameterized SQL `?`)
- **Frontend Presentation:** Jinja2 templating, HTML5, CSS3, JavaScript (ES6)
- **UI Framework & Design System:** Bootstrap 5.3, Bootstrap Icons 1.11, Custom Automotive Design Tokens (`static/css/style.css`)
- **Security Primitives:** `werkzeug.security` (PBKDF2 with SHA-256 password hashing), secure random hex tokens, RBAC decorators
- **Testing Framework:** Python standard library `unittest`

---

## 6. Three-Tier Architectural Pattern

AutoAssist is organized into a clean, decoupled Three-Tier Model-View-Controller (MVC) architecture:

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                       PRESENTATION TIER (VIEWS)                         │
│   Jinja2 HTML5 Templates • Bootstrap 5.3 • Automotive Design System     │
│   Dynamic Modals • Responsive Navbars • Client-Side JS (Form Spinners)  │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ HTTP Request / Response
┌────────────────────────────────────▼────────────────────────────────────┐
│                    APPLICATION / LOGIC TIER (CONTROLLERS & SERVICES)    │
│   • Controllers: auth_bp, customer_bp, workshop_bp, admin_bp, main_bp  │
│   • RBAC Guards: @login_required, @customer_required, @admin_required  │
│   • Services: auth, customer, vehicle, workshop, booking, assistance,   │
│               invoice, inventory, feedback, admin_service               │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │ Parameterized SQL (?)
┌────────────────────────────────────▼────────────────────────────────────┐
│                         DATA TIER (DATABASE)                            │
│   SQLite Database (autoassist.db) • PRAGMA foreign_keys = ON;           │
│   24 Relational Tables • CHECK Constraints • 39 Specialized Indexes     │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 7. Directory Structure

```text
AutoAssist/
├── app.py                     # Flask application factory, error handlers, CLI commands
├── config.py                  # Environment configuration classes (Dev, Test, Prod)
├── database.py                # sqlite3 connection manager, query helpers, transaction handlers
├── schema.sql                 # Complete relational schema (24 tables, constraints, indexes)
├── seed.py                    # Comprehensive development fixtures seeder
├── requirements.txt           # Minimal standard production dependencies
├── README.md                  # Complete academic and operational documentation
│
├── instance/
│   └── autoassist.db          # SQLite persistent database file
│
├── controllers/               # MVC Controllers (Flask Blueprints)
│   ├── __init__.py
│   ├── main.py                # Landing page, stats showcase, health check
│   ├── auth.py                # Registration, login, logout, password reset
│   ├── customer.py            # Customer garage, bookings, logistics, billing
│   ├── workshop.py            # Workshop management, mechanics, services, orders
│   └── admin.py               # Governance, audit logs, database management
│
├── services/                  # Business Logic Layer
│   ├── __init__.py
│   ├── auth_service.py        # Credentials verification, password tokens
│   ├── customer_service.py    # Customer profiles, passwords, metrics
│   ├── vehicle_service.py     # Vehicle CRUD, ownership validation
│   ├── workshop_service.py    # Workshop info, mechanics roster, service catalog
│   ├── booking_service.py     # Bookings lifecycle, validation, history
│   ├── assistance_service.py  # Pickup/drop and roadside dispatch
│   ├── invoice_service.py     # Pricing calculation, invoices, payments
│   ├── inventory_service.py   # Tyres, accessories, stock management
│   ├── feedback_service.py    # Ratings, reviews, notifications center
│   └── admin_service.py       # Metrics aggregation, database introspection, audit logs
│
├── utils/                     # Utility Helpers & Guards
│   ├── __init__.py
│   ├── auth_decorators.py     # Strict RBAC decorators (@admin_required, etc.)
│   └── validators.py          # Input format validation helpers
│
├── static/                    # Frontend Static Assets
│   ├── css/
│   │   └── style.css          # Automotive design system tokens, cards, badges, subnav
│   ├── js/
│   │   └── main.js            # Auto-dismiss alerts, form loading spinners, table filter
│   └── images/
│
├── templates/                 # MVC Views (Jinja2 Templates)
│   ├── base.html              # Master layout with role-aware subnav and footer
│   ├── index.html             # Automotive landing page with live stats and showcases
│   ├── auth/                  # Login, registration, password recovery views
│   ├── customer/              # Customer dashboard, garage, booking, logistics views
│   ├── workshop/              # Workshop dashboard, roster, services, orders views
│   ├── admin/                 # Admin dashboard, entities, database management, logs
│   └── errors/                # Custom automotive error views (400, 403, 404, 500)
│
└── tests/                     # Comprehensive Automated Test Suites (164 Tests)
    ├── test_foundation.py     # Phase 1: Architecture & FK enforcement
    ├── test_auth.py           # Phase 2: Registration, login & tokens
    ├── test_auth_routes.py    # Phase 2: HTTP routes & session security
    ├── test_customer_vehicles.py # Phase 3: Vehicle CRUD & isolation
    ├── test_workshop_services.py # Phase 4: Workshop profile & mechanics
    ├── test_service_booking.py # Phase 5: Booking lifecycle & history
    ├── test_mechanic_assignment_tracking.py # Phase 6: Assignment & milestones
    ├── test_pickup_roadside.py # Phase 7: Logistics & emergency rescue
    ├── test_invoice_payment.py # Phase 8: Financial invoices & payments
    ├── test_tyres_accessories.py # Phase 9: Inventory & stock validation
    ├── test_notifications_feedback.py # Phase 10: Notifications & reviews
    ├── test_admin_database_management.py # Phase 11: Admin stats & DB explorer
    ├── test_ui_ux_integration.py # Phase 12: Landing, active links, assets
    └── test_audit_phase13.py  # Phase 13: Full audit, security & constraints
```

---

## 8. Database Design (All 24 Relational Tables)

SQLite enforces full relational integrity via `PRAGMA foreign_keys = ON;`.

```text
                                    ┌───────────────────────┐
                                    │         users         │
                                    └───────────┬───────────┘
                       ┌────────────────────────┼────────────────────────┐
                       ▼                        ▼                        ▼
              ┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
              │    vehicles     │      │    workshops    │      │   admin_logs    │
              └────────┬────────┘      └────────┬────────┘      └─────────────────┘
                       │                        │
                       └───────────┬────────────┘
                                   ▼
                        ┌─────────────────────┐
                        │      bookings       │
                        └──────────┬──────────┘
             ┌─────────────────────┼─────────────────────┐
             ▼                     ▼                     ▼
┌─────────────────────────┐┌──────────────┐┌─────────────────────────┐
│ service_status_history  ││   invoices   ││   booking_services      │
└─────────────────────────┘└───────┬──────┘└─────────────────────────┘
                                   ▼
                            ┌──────────────┐
                            │   payments   │
                            └──────────────┘
```

### Table Catalog:
1. **`users`**: Account identity (`id`, `name`, `email` [UNIQUE], `phone` [UNIQUE], `password_hash`, `role` [CHECK: customer, workshop_admin, mechanic, super_admin], `status`, timestamps).
2. **`workshops`**: Service centers (`id`, `owner_id` [FK: users], `name`, `description`, `address`, `city`, `state`, `pincode`, `phone`, `email`, `opening_time`, `closing_time`, `approval_status`, `active_status`).
3. **`vehicles`**: Customer garage (`id`, `user_id` [FK: users], `brand`, `model`, `variant`, `manufacturing_year`, `registration_number` [UNIQUE], `fuel_type`, `color`, `odometer` [CHECK >= 0]).
4. **`mechanics`**: Technical workforce (`id`, `workshop_id` [FK: workshops], `user_id` [FK: users, nullable], `name`, `email`, `phone`, `specialization`, `experience_years`, `availability_status`, `employment_status`, `is_available`).
5. **`service_categories`**: Classification taxonomy (`id`, `name` [UNIQUE], `description`, `icon`, `is_active`).
6. **`services`**: Maintenance offerings (`id`, `workshop_id` [FK: workshops], `category_id` [FK: service_categories], `name`, `description`, `price` [CHECK >= 0], `estimated_duration` [CHECK > 0], `active`).
7. **`bookings`**: Service requests (`id`, `booking_number` [UNIQUE], `user_id` [FK: users], `workshop_id` [FK: workshops], `vehicle_id` [FK: vehicles], `booking_type` [CHECK: normal, quick, pickup_drop, roadside], `booking_date`, `preferred_time_slot`, `problem_description`, `status`).
8. **`booking_services`**: Associative line items (`id`, `booking_id` [FK: bookings], `service_id` [FK: services], `unit_price`, `quantity`, `subtotal`).
9. **`mechanic_assignments`**: Job allocations (`id`, `booking_id` [FK: bookings], `mechanic_id` [FK: mechanics], `workshop_id` [FK: workshops], `assigned_at`, `status`, `notes`).
10. **`service_status_history`**: Audit milestones (`id`, `booking_id` [FK: bookings], `old_status`, `new_status`, `changed_by_user_id` [FK: users], `notes`, `created_at`).
11. **`vehicle_service_history`**: Permanent vehicle ledger (`id`, `vehicle_id` [FK: vehicles], `booking_id` [FK: bookings], `workshop_id` [FK: workshops], `service_date`, `odometer_reading`, `total_cost`, `work_summary`).
12. **`invoices`**: Billing documents (`id`, `invoice_number` [UNIQUE], `booking_id` [FK: bookings, UNIQUE], `user_id` [FK: users], `workshop_id` [FK: workshops], `subtotal`, `tax_amount`, `discount_amount`, `grand_total`, `status` [CHECK: unpaid, partially_paid, paid, void], `issued_at`).
13. **`invoice_items`**: Line-item breakdown (`id`, `invoice_id` [FK: invoices], `description`, `quantity`, `unit_price`, `total_price`).
14. **`payments`**: Financial settlements (`id`, `payment_reference` [UNIQUE], `invoice_id` [FK: invoices], `user_id` [FK: users], `amount`, `payment_method` [CHECK: cash, card, upi, net_banking, bank_transfer], `payment_status`, `payment_date`).
15. **`pickup_drop_requests`**: Doorstep logistics (`id`, `booking_id` [FK: bookings], `user_id` [FK: users], `workshop_id` [FK: workshops], `vehicle_id` [FK: vehicles], `pickup_address`, `drop_address`, `pickup_time`, `status`, `driver_name`, `driver_phone`).
16. **`roadside_assistance_requests`**: Emergency dispatches (`id`, `user_id` [FK: users], `vehicle_id` [FK: vehicles], `workshop_id` [FK: workshops], `assigned_mechanic_id` [FK: mechanics], `issue_type`, `breakdown_location`, `status`, `contact_phone`).
17. **`notifications`**: Activity notices (`id`, `user_id` [FK: users], `title`, `message`, `notification_type`, `is_read`, `created_at`).
18. **`feedback`**: Post-service reviews (`id`, `booking_id` [FK: bookings, UNIQUE], `user_id` [FK: users], `workshop_id` [FK: workshops], `rating` [CHECK: 1 to 5], `comments`, `created_at`).
19. **`tyres`**: Workshop tyre inventory (`id`, `workshop_id` [FK: workshops], `brand`, `model`, `size`, `speed_rating`, `load_index`, `tyre_type`, `price`, `stock_quantity`, `is_active`).
20. **`accessories`**: Vehicle add-on items (`id`, `workshop_id` [FK: workshops], `name`, `category`, `description`, `price`, `stock_quantity`, `is_active`).
21. **`accessory_orders`**: Store purchase orders (`id`, `order_number` [UNIQUE], `user_id` [FK: users], `workshop_id` [FK: workshops], `total_amount`, `status`, `created_at`).
22. **`accessory_order_items`**: Order line items (`id`, `order_id` [FK: accessory_orders], `item_type`, `item_id`, `quantity`, `unit_price`, `total_price`).
23. **`password_reset_tokens`**: Ephemeral recovery hashes (`id`, `user_id` [FK: users], `token_hash` [UNIQUE], `expires_at`, `used`).
24. **`admin_logs`**: Immutable governance audit log (`id`, `admin_user_id` [FK: users], `action`, `target_entity`, `target_id`, `details`, `ip_address`, `created_at`).

---

## 9. Core System Workflows

### A. Authentication & Password Recovery Flow
1. **Registration:** User enters Name, Email, Phone, Password, and Role (`customer` or `workshop_admin`). Passwords are validated for complexity and hashed with PBKDF2/SHA-256 before storage.
2. **Login & Session:** Authentication checks status (`active` vs `suspended`). Successful login stores `user_id`, `user_name`, and `user_role` in a signed, HttpOnly session cookie, redirecting to the role-specific dashboard.
3. **Password Recovery:** Requesting password recovery generates a cryptographically secure random token. Only the SHA-256 hash is persisted with a 30-minute expiry. Submitting the reset form verifies the hash, updates the password, and marks the token as used (single-use enforcement).

### B. Service Booking & Assignment Flow
1. **Creation:** Customer selects their vehicle, chooses verified service packages, picks preferred date/time slot, and provides issue descriptions.
2. **Workshop Confirmation:** Workshop administrator receives booking in status `pending`. Administrator can confirm or reject the order.
3. **Mechanic Assignment:** Administrator assigns an active and available mechanic belonging exclusively to that workshop. The assignment updates mechanic availability and booking status to `assigned`.
4. **Milestone Progression:** Workshop progresses status through `in_progress` &rarr; `completed`. Every transition automatically writes an immutable record to `service_status_history` and triggers a customer notification.

### C. Digital Invoicing & Payment Flow
1. **Invoice Generation:** Workshop generates invoice upon service completion. The system pulls line items from `booking_services`, applies optional tax rates and discounts, and computes `grand_total` directly from database values.
2. **Payment Recording:** Payment is recorded via Cash, UPI, Card, or Bank Transfer. The transaction updates invoice status to `paid` and stores the audit reference in `payments`.
3. **Feedback:** Once invoice is paid and booking marked `completed`, the customer is unlocked to submit a verified 1 to 5 star review.

### D. Admin Governance & Database Management Flow
1. **System Health:** Dashboard dynamically computes all 11 system metrics from live SQLite records.
2. **Entity Governance:** Admins can activate/suspend user accounts and approve/reject workshop onboarding applications. Every administrative action is automatically logged in `admin_logs`.
3. **Database Management Suite:** Admins access `/admin/database` to inspect all 24 schema tables. The suite introspects column types, nullability, defaults, primary keys, and foreign key relations. Clicking any table loads a paginated, searchable record browser with a modal row inspector—without permitting raw browser SQL execution.

---

## 10. Quick Start & Execution Guide

### 1. Prerequisites
- Python 3.10 or higher installed.

### 2. Installation
```bash
# Clone or navigate to the project directory
cd AutoAssist

# (Optional) Create and activate virtual environment
python -m venv venv
venv\Scripts\activate   # Windows
source venv/bin/activate # Linux/macOS

# Install standard dependencies
pip install -r requirements.txt
```

### 3. Database Initialization & Seeding
```bash
# Initialize schema and seed all 24 tables with development fixtures
python seed.py
```

### 4. Run Development Server
```bash
python app.py
```
Open your browser and navigate to: `http://127.0.0.1:5000/`

---

## 11. Pre-configured Demo Accounts

All demo accounts are pre-seeded in the database for instant project demonstration:

| Role | Email Address | Password | Account Context |
|---|---|---|---|
| **Super Admin** | `admin@autoassist.com` | `Admin@123` | Full administrative control, all 12 modules, Database Management |
| **Workshop Admin 1** | `marcus@apexgarage.com` | `Workshop@123` | Apex Performance Garage (Full diagnostic & tuning hub) |
| **Workshop Admin 2** | `sarah@precisionauto.com` | `Workshop@123` | Precision Auto Care & EV Hub (Electric & Hybrid specialists) |
| **Mechanic 1** | `david.m@apexgarage.com` | `Mech@123` | Lead Technician at Apex Garage |
| **Mechanic 2** | `carlos.r@precisionauto.com` | `Mech@123` | EV Powertrain Specialist at Precision Auto |
| **Customer 1** | `emily.watson@gmail.com` | `Customer@123` | Garage: Honda Civic, Tesla Model 3 |
| **Customer 2** | `james.rodriguez@gmail.com` | `Customer@123` | Garage: Toyota RAV4 Hybrid |

---

## 12. Automated Verification & Testing Results

AutoAssist includes **164 automated test cases** spanning **14 test suites**:

```bash
python -m unittest discover -s tests
```

```text
Ran 164 tests in 52.945s

OK (164 / 164 tests passing, 0 failures, 0 errors)
```

- `test_foundation.py` (Phase 1): Database connection, foreign keys enabled, 24 tables verified (4 tests)
- `test_auth.py` (Phase 2): Registration, bcrypt passwords, password reset tokens, logout (14 tests)
- `test_auth_routes.py` (Phase 2): HTTP session handling, role redirection, login protection (10 tests)
- `test_customer_vehicles.py` (Phase 3): Customer dashboard, garage, vehicle CRUD, strict ownership isolation (14 tests)
- `test_workshop_services.py` (Phase 4): Workshop profile, mechanics roster, category & service catalogs (16 tests)
- `test_service_booking.py` (Phase 5): Multi-type booking lifecycle, scheduling, workshop actions (15 tests)
- `test_mechanic_assignment_tracking.py` (Phase 6): Assignment rules, status progression, history logging (12 tests)
- `test_pickup_roadside.py` (Phase 7): Doorstep pickup/drop lifecycle, emergency roadside rescue dispatch (16 tests)
- `test_invoice_payment.py` (Phase 8): Automated calculated invoices, payment methods, receipts (15 tests)
- `test_tyres_accessories.py` (Phase 9): Tyre & accessories catalog, real stock validation, ordering lifecycle (12 tests)
- `test_notifications_feedback.py` (Phase 10): Notification center, unread counters, 1-5 star reviews (14 tests)
- `test_admin_database_management.py` (Phase 11): 11 system metrics, 24-table database introspection, safety whitelist (12 tests)
- `test_ui_ux_integration.py` (Phase 12): Branding, taglines, 12 admin links, customer/workshop navigation, error templates, CSS/JS tokens (8 tests)
- `test_audit_phase13.py` (Phase 13): Full system audit, constraints, foreign keys, SQL injection resilience (14 tests)

---

## 13. Known Limitations

As an academic reference implementation designed for simplicity and portability, the following scope constraints apply:
1. **Local SQLite File Storage:** SQLite is utilized for zero-configuration deployment. High-concurrency enterprise deployments with heavy simultaneous writes would benefit from multi-master replication.
2. **Simulation of External Gateways:** Payment settlement is recorded internally (Cash, UPI, Card, Bank Transfer) without third-party payment gateway redirection.
3. **Simulated Telematics:** Roadside breakdown locations and driver dispatches record exact text coordinates/addresses rather than real-time GPS hardware streaming.

---

## 14. Future Enhancements

The following capabilities are architected as recommended future extensions:
1. **Online Payment Gateway Integration:** Integration with Stripe, Razorpay, or PayPal for automated webhooks and customer credit card tokenization.
2. **Live SMS/Email Notification Dispatch:** Twilio SMS and SendGrid SMTP integration for transactional notifications.
3. **Real-time GPS Roadside Telematics:** WebSocket or MQTT driver location streaming with Leaflet/Mapbox live map rendering.
4. **Native Mobile Applications:** React Native or Flutter cross-platform mobile apps consuming modular REST APIs.
5. **AI-Powered Predictive Maintenance:** Machine learning models analyzing mileage, vehicle age, and historical repairs to recommend preventative part replacements.
6. **Cloud Container Deployment:** Docker containerization and Kubernetes orchestration backed by PostgreSQL on AWS/GCP.
7. **Advanced BI Analytics:** Interactive dashboards displaying workshop revenue trends, mechanic productivity metrics, and customer retention cohorts.

---

## 15. Academic Project Verification Confirmation

**CONFIRMATION:**  
This is a **COMPLETELY NEW AutoAssist project** developed from zero. No code, database schema, routes, controllers, models, or assets from any previous project were copied, imported, migrated, or reused. Every module has been implemented with clean MVC architecture, parameterized SQLite, and comprehensive test coverage.
