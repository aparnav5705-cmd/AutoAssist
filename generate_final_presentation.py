import pptx
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

def create_presentation():
    prs = pptx.Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Color Palette matching AutoAssist dark theme
    C_BG = RGBColor(11, 17, 32)         # #0B1120 deep navy
    C_CARD = RGBColor(21, 31, 48)       # #151F30 elevated navy
    C_CARD_ALT = RGBColor(14, 23, 38)   # #0E1726 input navy
    C_BORDER = RGBColor(42, 59, 83)     # #2A3B53 border
    C_GOLD = RGBColor(245, 179, 1)      # #F5B301 accent gold
    C_WHITE = RGBColor(255, 255, 255)
    C_MUTED = RGBColor(148, 163, 184)   # Slate 400
    C_GREEN = RGBColor(16, 185, 129)    # Emerald 500
    C_BLUE = RGBColor(59, 130, 246)     # Blue 500
    C_RED = RGBColor(239, 68, 68)       # Red 500

    def add_header(slide, title, category="AUTOASSIST – MCA FINAL PROJECT REVIEW"):
        # Background
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = C_BG
        bg.line.fill.background()

        # Category / Pill
        tb_cat = slide.shapes.add_textbox(Inches(0.8), Inches(0.35), Inches(11.7), Inches(0.35))
        tf_cat = tb_cat.text_frame
        tf_cat.word_wrap = True
        p_c = tf_cat.paragraphs[0]
        p_c.text = category.upper()
        p_c.font.size = Pt(10)
        p_c.font.bold = True
        p_c.font.color.rgb = C_GOLD
        p_c.font.name = "Calibri"

        # Title
        tb_t = slide.shapes.add_textbox(Inches(0.8), Inches(0.65), Inches(11.7), Inches(0.65))
        tf_t = tb_t.text_frame
        tf_t.word_wrap = True
        p_t = tf_t.paragraphs[0]
        p_t.text = title
        p_t.font.size = Pt(22)
        p_t.font.bold = True
        p_t.font.color.rgb = C_WHITE
        p_t.font.name = "Calibri"

        # Separator line
        sep = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.35), Inches(11.733), Inches(0.03))
        sep.fill.solid()
        sep.fill.fore_color.rgb = C_BORDER
        sep.line.fill.background()

        # Footer
        tb_f = slide.shapes.add_textbox(Inches(0.8), Inches(7.05), Inches(11.7), Inches(0.35))
        tf_f = tb_f.text_frame
        p_f = tf_f.paragraphs[0]
        p_f.text = "Aparna Viswanadh (SJC25MCA-2016) | Dept. of Computer Applications, SJCET Palai | APJ KTU"
        p_f.font.size = Pt(9)
        p_f.font.color.rgb = C_MUTED
        p_f.font.name = "Calibri"

    def add_card(slide, left, top, width, height, title, items, border_color=C_BORDER, header_color=C_GOLD):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = C_CARD
        card.line.color.rgb = border_color
        card.line.width = Pt(1.2)

        tb = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), width - Inches(0.4), height - Inches(0.3))
        tf = tb.text_frame
        tf.word_wrap = True

        p0 = tf.paragraphs[0]
        p0.text = title
        p0.font.size = Pt(13)
        p0.font.bold = True
        p0.font.color.rgb = header_color
        p0.font.name = "Calibri"
        p0.space_after = Pt(8)

        for it in items:
            p = tf.add_paragraph()
            p.text = "• " + it
            p.font.size = Pt(10.5)
            p.font.color.rgb = C_WHITE
            p.font.name = "Calibri"
            p.space_after = Pt(4)

    # ==================== SLIDE 1: TITLE SLIDE ====================
    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    bg1 = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
    bg1.fill.solid()
    bg1.fill.fore_color.rgb = C_BG
    bg1.line.fill.background()

    card1 = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.8), Inches(11.733), Inches(5.9))
    card1.fill.solid()
    card1.fill.fore_color.rgb = C_CARD
    card1.line.color.rgb = C_GOLD
    card1.line.width = Pt(1.5)

    tb1 = s1.shapes.add_textbox(Inches(1.2), Inches(1.1), Inches(10.933), Inches(5.3))
    tf1 = tb1.text_frame
    tf1.word_wrap = True

    p = tf1.paragraphs[0]
    p.text = "MASTER OF COMPUTER APPLICATIONS – FINAL PROJECT REVIEW"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = C_GOLD
    p.alignment = PP_ALIGN.CENTER

    p = tf1.add_paragraph()
    p.text = "AutoAssist – Smart Vehicle Care Platform"
    p.font.size = Pt(34)
    p.font.bold = True
    p.font.color.rgb = C_WHITE
    p.alignment = PP_ALIGN.CENTER
    p.space_before = Pt(12)

    p = tf1.add_paragraph()
    p.text = "“Smart Vehicle Care, Simplified.”"
    p.font.size = Pt(16)
    p.font.italic = True
    p.font.color.rgb = C_MUTED
    p.alignment = PP_ALIGN.CENTER
    p.space_before = Pt(4)

    p = tf1.add_paragraph()
    p.text = "An Integrated Vehicle Lifecycle, Multi-Workshop & Emergency Assistance Architecture"
    p.font.size = Pt(13)
    p.font.color.rgb = C_BLUE
    p.alignment = PP_ALIGN.CENTER
    p.space_before = Pt(8)

    p = tf1.add_paragraph()
    p.text = "—" * 32
    p.font.size = Pt(11)
    p.font.color.rgb = C_BORDER
    p.alignment = PP_ALIGN.CENTER
    p.space_before = Pt(12)

    p = tf1.add_paragraph()
    p.text = "Candidate: APARNA VISWANADH  (Reg No: SJC25MCA-2016)\nCourse: 24SJMCA245 Mini Project | Third Semester MCA (2025–2027)\nProject Guide & Coordinator: Prof. Alex Jose (Assistant Professor)\nHead of Department: Dr. Rahul Shajan (Associate Professor, Dept. of CA)\nSt. Joseph's College of Engineering and Technology, Palai (Autonomous)\nAffiliated to A P J Abdul Kalam Technological University, Kerala"
    p.font.size = Pt(11)
    p.font.color.rgb = C_WHITE
    p.alignment = PP_ALIGN.CENTER
    p.space_before = Pt(12)

    # ==================== SLIDE 2: PROJECT INTRODUCTION & MOTIVATION ====================
    s2 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s2, "1. Project Overview & Motivation", "Context & Problem Definition")
    add_card(s2, Inches(0.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "The Traditional Problem",
             ["Manual Paper Registers: Service records stored in fragmented paper books, prone to loss and water/oil damage.",
              "Scheduling Uncertainty: Phone-based bookings lead to long bay queues and unexpected customer wait times.",
              "Lack of Transparency: Unclear pricing, hidden labor charges, and unpredictable billing disputes.",
              "Communication Gap: Owners repeatedly call workshops to check status; mechanics lack job history."])
    add_card(s2, Inches(4.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "The AutoAssist Solution",
             ["Unified Web Platform: Connects Vehicle Owners, Workshop Admins, and Mechanics in one ecosystem.",
              "Digital Garage: Full vehicle specifications (Make, Model, VIN, Odometer) stored digitally.",
              "Multi-Brand Workshops: Standardized service packages with published duration and upfront pricing.",
              "Job Card Tracking: Transparent milestone progression from Pending to Completed."],
             header_color=C_GREEN)
    add_card(s2, Inches(8.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Target Stakeholders & Domain",
             ["Automobile Workshops: Multi-brand independent garages, EV diagnostic centers, and service chains.",
              "Vehicle Owners: Individuals managing multiple vehicles seeking transparent maintenance.",
              "Certified Mechanics: Technical workforce executing diagnostics, repairs, and milestone logging.",
              "Academic Scope: Kerala vehicle ecosystem (Kozhikode, Ernakulam, Thrissur, Thiruvananthapuram)."],
             header_color=C_BLUE)

    # ==================== SLIDE 3: OBJECTIVES & SCOPE ====================
    s3 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s3, "2. Objectives & Functional Scope", "Requirements Specification")
    add_card(s3, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.1),
             "Key Project Objectives",
             ["Digitize Vehicle Lifecycle: Maintain permanent, verifiable digital service records and odometer logs.",
              "Streamline Service Bookings: Enable online booking for normal maintenance, quick inspections, and emergencies.",
              "Enforce Workforce Allocation: Verify mechanic availability before assigning tasks to prevent overbooking.",
              "Digital Invoicing & Settlements: Derive invoices directly from database service line-items.",
              "Emergency Roadside Response: Enable stranded vehicle owners to broadcast breakdown alerts with location.",
              "Zero-Paper Traceability: Provide audit logs for all status transitions and actions."])
    add_card(s3, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.1),
             "System Scope Boundaries",
             ["Customer Portal: Garage management, workshop discovery, appointment scheduling, invoice review, SOS alerts.",
              "Workshop Admin Portal: Bay management, mechanic roster, service catalog pricing, invoice generation, feedback view.",
              "Mechanic Console: Personal job card queue, technical findings entry, repair progress updates.",
              "System Security: Secure RBAC decorators, session token cookies, and PBKDF2 password cryptography.",
              "Scope Delineation: Focuses on core operational workflows using native SQLite with relational constraints."],
             header_color=C_GREEN)

    # ==================== SLIDE 4: USER ROLES & ACCESS CONTROL (RBAC) ====================
    s4 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s4, "3. User Roles & Access Control Architecture", "Role-Based Access Control (RBAC)")
    add_card(s4, Inches(0.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "1. Customer Role",
             ["Session Guard: @customer_required decorator.",
              "Register & manage private garage (VIN, make, model, fuel type, odometer).",
              "Browse accredited workshops and active service package catalogs.",
              "Schedule service appointments with custom problem symptoms.",
              "Submit 24/7 emergency roadside assistance alerts.",
              "Review itemized invoices, record simulated payments, and rate completed jobs."])
    add_card(s4, Inches(4.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "2. Workshop Admin Role",
             ["Session Guard: @workshop_required decorator.",
              "Manage workshop profile (operating hours, address, contact, facilities).",
              "Maintain certified mechanic roster (specialization, experience, availability).",
              "Configure service categories & publish transparent package prices.",
              "Confirm/reject booking requests & assign active, available mechanics.",
              "Generate digital itemized invoices and audit customer reviews."],
             header_color=C_GREEN)
    add_card(s4, Inches(8.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "3. Mechanic Role",
             ["Session Guard: @mechanic_required decorator.",
              "View dedicated personal job queue with customer problem descriptions.",
              "Inspect vehicle specs (brand, model, fuel type, registration number).",
              "Transition job cards: 'in_progress' -> 'completed'.",
              "Log inspection findings, work performed, and technical notes.",
              "Toggle availability status (available, busy, on_leave)."],
             header_color=C_BLUE)

    # ==================== SLIDE 5: THREE-TIER SYSTEM ARCHITECTURE ====================
    s5 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s5, "4. Three-Tier Architectural Pattern", "System Design & Modularity")
    add_card(s5, Inches(0.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Tier 1: Presentation (Views)",
             ["Jinja2 Templating: Dynamic server-side rendering with template inheritance (base.html).",
              "Bootstrap 5.3: Modern responsive grid, modals, and automotive CSS theme tokens.",
              "Client-Side UX: Dynamic dropdowns, form validation feedback, auto-dismissing flash alerts.",
              "Clean Separation: Views contain zero SQL logic or direct database queries."])
    add_card(s5, Inches(4.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Tier 2: Application / Logic",
             ["Flask Blueprints: Modular controllers (auth_bp, customer_bp, workshop_bp, mechanic_bp, admin_bp).",
              "RBAC Security Layer: Custom Python decorators checking session['user_role'] before route execution.",
              "Dedicated Service Layer: Business logic isolated in services/ (auth, booking, invoice, vehicle, feedback).",
              "Transaction Integrity: Input sanitization, data validation, and flash message dispatch."],
             header_color=C_GREEN)
    add_card(s5, Inches(8.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Tier 3: Data Tier (Database)",
             ["SQLite 3 Engine: Zero-configuration embedded SQL database (autoassist.db).",
              "WAL Mode: PRAGMA journal_mode = WAL enabled for high-concurrency read operations.",
              "Referential Integrity: PRAGMA foreign_keys = ON strictly enforced on every connection.",
              "Security: 100% Parameterized queries (?) preventing SQL injection attacks."],
             header_color=C_BLUE)

    # ==================== SLIDE 6: DATABASE DESIGN & SCHEMA INTEGRITY ====================
    s6 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s6, "5. Relational Database Design & Integrity", "Database Architecture")
    add_card(s6, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.1),
             "Core Relational Tables (Academic Focus)",
             ["1. users: Account identity, password_hash, role (CHECK: customer, workshop_admin, mechanic), status.",
              "2. workshops: Service facilities, owner_id (FK: users), city, timings, active_status.",
              "3. vehicles: Garage items, user_id (FK: users), registration_number (UNIQUE), fuel_type, odometer.",
              "4. mechanics: Technical roster, workshop_id (FK: workshops), user_id (FK: users), availability.",
              "5. service_categories: Taxonomy (Scheduled, Brakes, Diagnostics, Detailing, etc.).",
              "6. services: Offerings, workshop_id (FK), price, duration, active flag.",
              "7. bookings: Appointments, booking_number (UNIQUE), user_id (FK), workshop_id (FK), vehicle_id (FK), status.",
              "8. invoices: Billing header, booking_id (UNIQUE FK), subtotal, tax, discount, grand_total, status.",
              "9. roadside_assistance_requests: Breakdown SOS alerts, GPS coordinates, issue, contact phone."])
    add_card(s6, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.1),
             "Integrity Constraints & Indexing",
             ["Foreign Key Constraints: Cascading deletes on dependent child items (e.g. vehicle deletes cascade bookings).",
              "Check Constraints: Enforced on fuel_type, booking_type, status values, positive pricing, and odometer.",
              "Unique Constraints: users.email, users.phone, vehicles.registration_number, bookings.booking_number, invoices.invoice_number.",
              "Specialized Indexes: 39 B-Tree indexes created on foreign keys and lookup columns (idx_users_email, idx_bookings_status, etc.) for O(log N) lookups.",
              "Dual Access Layer: Hybrid support for SQLAlchemy ORM models alongside direct parameterized sqlite3 connections."],
             header_color=C_GREEN)

    # ==================== SLIDE 7: WORKFLOW 1 - CUSTOMER SERVICE BOOKING ====================
    s7 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s7, "6. Workflow: Customer Garage & Service Booking", "End-to-End Application Workflow")
    add_card(s7, Inches(0.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Step 1: Vehicle Garage",
             ["Customer logs into AutoAssist portal.",
              "Navigates to 'My Garage' (/customer/vehicles).",
              "Registers vehicle: Registration No (KL-11-CA-1234), Brand, Model, Year, Fuel Type, Odometer.",
              "Vehicle ownership isolation enforced: Users can only view and select their own registered vehicles."])
    add_card(s7, Inches(4.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Step 2: Workshop Discovery",
             ["Customer browses verified workshop directory.",
              "Filters workshops by city (Kozhikode, Ernakulam, Thrissur, Thiruvananthapuram).",
              "Inspects workshop details: opening hours, certified mechanic roster, customer reviews.",
              "Selects desired service packages (e.g. Synthetic Oil & Filter + 50-Point Inspection)."],
             header_color=C_GREEN)
    add_card(s7, Inches(8.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Step 3: Appointment Booking",
             ["Selects appointment date and preferred time slot (Morning / Afternoon).",
              "Enters specific problem symptoms (e.g. 'Slight squeaking when braking').",
              "System generates unique booking reference (e.g. BK-2026-0001).",
              "Booking status initialized to 'pending' and queued for workshop confirmation."],
             header_color=C_BLUE)

    # ==================== SLIDE 8: WORKFLOW 2 - WORKSHOP ALLOCATION & MECHANIC ====================
    s8 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s8, "7. Workflow: Workshop Management & Mechanic Assignment", "End-to-End Application Workflow")
    add_card(s8, Inches(0.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "1. Workshop Review",
             ["Workshop Admin opens dashboard (/workshop/dashboard).",
              "Reviews incoming booking in the 'Pending' queue.",
              "Admin can either 'Confirm' or 'Reject' the request.",
              "Status transition: 'pending' -> 'confirmed'.",
              "Customer receives in-app notification confirming appointment."])
    add_card(s8, Inches(4.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "2. Mechanic Assignment",
             ["Admin selects an active technician from workshop roster.",
              "System verifies mechanic availability (availability_status == 'available').",
              "Mechanic assigned to booking card; mechanic status set to 'busy'.",
              "Status transition: 'confirmed' -> 'assigned'.",
              "Creates audit record in mechanic_assignments table."],
             header_color=C_GREEN)
    add_card(s8, Inches(8.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "3. Mechanic Job Execution",
             ["Mechanic logs into console (/mechanic/dashboard).",
              "Views assigned job card, vehicle specs, and customer issue notes.",
              "Clicks 'Start Repair' -> status updates to 'in_progress'.",
              "Logs inspection findings, parts changed, and mechanic notes.",
              "Marks job as 'completed' -> mechanic status toggled back to 'available'."],
             header_color=C_BLUE)

    # ==================== SLIDE 9: WORKFLOW 3 - LOGISTICS & EMERGENCY ROADSIDE RESCUE ====================
    s9 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s9, "8. Workflow: Emergency Roadside Assistance & Doorstep Logistics", "Specialized Features")
    add_card(s9, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.1),
             "Emergency Roadside Breakdown Rescue (SOS)",
             ["Stranded Driver Request: Customer submits SOS form with breakdown location, GPS coordinates, issue category (flat tyre, dead battery, engine failure), and direct contact phone.",
              "Workshop Dispatch: Nearby accredited workshop receives prioritized breakdown notification.",
              "Mechanic Roster Allocation: Workshop assigns emergency response mechanic to the incident.",
              "Status Milestones: Lifecycle tracks: 'requested' -> 'accepted' -> 'mechanic_assigned' -> 'on_the_way' -> 'arrived' -> 'in_progress' -> 'resolved'.",
              "Safety & Assurance: Verified phone hotline connects stranded customer directly with the dispatched mechanic."])
    add_card(s9, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.1),
             "Doorstep Pickup & Drop Logistics",
             ["Service Convenience: Vehicle owners can request doorstep pickup, return drop-off, or both during booking.",
              "Address & Schedule Tracking: Captures designated pickup address, delivery address, and requested time slots.",
              "Driver Allocation: Workshop coordinates logistics with assigned driver name and contact number.",
              "Logistics Milestones: Lifecycle progresses through: 'requested' -> 'driver_assigned' -> 'picked_up' -> 'in_transit' -> 'in_service' -> 'delivered'.",
              "Reduces physical travel and bay congestion at high-volume workshops."],
             header_color=C_GREEN)

    # ==================== SLIDE 10: WORKFLOW 4 - INVOICING, PAYMENTS & FEEDBACK ====================
    s10 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s10, "9. Workflow: Automated Invoicing, Payments & Ratings", "Financial & Customer Experience")
    add_card(s10, Inches(0.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "1. Calculated Invoicing",
             ["Workshop initiates invoice generation upon service completion.",
              "System pulls line-item prices directly from booking_services table.",
              "Automated math derivation: Subtotal + Tax (10%) - Discount = Grand Total.",
              "Generates unique invoice serial (e.g. INV-2026-0001) in status 'unpaid'.",
              "Print-ready invoice modal available for physical or digital distribution."])
    add_card(s10, Inches(4.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "2. Payment Settlement",
             ["Customer views itemized bill on their dashboard (/customer/invoices).",
              "Selects payment method: UPI, Credit/Debit Card, Net Banking, or Cash.",
              "Records payment reference token (e.g. PAY-REF-99881).",
              "Invoice status updates to 'paid'; booking status marked 'closed'.",
              "Prevents billing discrepancies through automated server-side calculation."],
             header_color=C_GREEN)
    add_card(s10, Inches(8.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "3. Verified Customer Feedback",
             ["Strict Integrity Guard: Reviews are unlocked ONLY for completed and paid service bookings.",
              "1 to 5 Star Rating System with written performance comments.",
              "One Review Per Booking: feedback.booking_id has UNIQUE constraint.",
              "Public Workshop Showcase: Overall ratings dynamically calculated and displayed on workshop cards."],
             header_color=C_BLUE)

    # ==================== SLIDE 11: TECHNICAL IMPLEMENTATION & SECURITY HIGHLIGHTS ====================
    s11 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s11, "10. Technical Implementation & Security Primitives", "Engineering & Best Practices")
    add_card(s11, Inches(0.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Backend Engineering",
             ["Python 3.10 / 3.13: Leveraging clean type hints and standard libraries.",
              "Flask 3.x WSGI: Lightweight, high-performance web microframework.",
              "Application Factory: create_app() pattern in app.py for testability.",
              "Flask Blueprints: Clean MVC separation across 6 distinct application modules.",
              "Custom Error Handlers: Dedicated 400, 403, 404, and 500 error pages."])
    add_card(s11, Inches(4.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Security Architecture",
             ["Password Hashing: werkzeug.security PBKDF2 with SHA-256 (no plaintext passwords).",
              "Session Protection: Signed, HttpOnly cookies storing user_id and user_role.",
              "Role Guards: Custom Python wraps decorators (@customer_required, @workshop_required, @mechanic_required).",
              "Zero SQL Injection: 100% Parameterized queries (?) across all database operations.",
              "Single-Use Reset Tokens: Cryptographic SHA-256 tokens with 30-minute expiry for password recovery."],
             header_color=C_GREEN)
    add_card(s11, Inches(8.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Frontend & UI/UX Stack",
             ["Bootstrap 5.3: Responsive 12-column grid and utility classes.",
              "Bootstrap Icons 1.11: Professional automotive and status iconography.",
              "Custom Automotive Design: Dark navy theme (#0B1120) with gold accents (#F5B301).",
              "Client JS (main.js): Auto-dismissing alerts, form double-submission spinners, and dynamic search filters."],
             header_color=C_BLUE)

    # ==================== SLIDE 12: TESTING, VERIFICATION & AUDIT ====================
    s12 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s12, "11. Software Testing, Verification & Academic Audit", "Quality Assurance & Evaluation")
    add_card(s12, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.1),
             "Testing Methodology Applied",
             ["Unit Testing: Independent verification of individual models, password hashing, and helper validators.",
              "Integration Testing: Testing interaction between session handlers, controllers, service layer, and database.",
              "System Testing: End-to-end simulation of user registration -> vehicle garage -> booking -> assignment -> invoice -> payment.",
              "Black Box Testing: Verification of form inputs, invalid credential rejection, and flash alert feedback.",
              "White Box Testing: Code path analysis, session isolation checks, and foreign key constraint verification.",
              "15 Automated Test Suites: test_foundation, test_auth, test_customer_vehicles, test_workshop_services, test_service_booking, etc."])
    add_card(s12, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.1),
             "Honest Technical Audit Analysis",
             ["Passing Foundation Tests: Database initialization, PRAGMA foreign keys, role hashing, and vehicle CRUD tests pass cleanly.",
              "Identified Test Suite Variances: In the comprehensive 167-test suite, 30 edge cases failed due to:",
              "  1. Status Case Sensitivity: SQLite CHECK constraint enforces lowercase ('pending', 'completed') whereas legacy tests checked capitalized ('Pending').",
              "  2. Hybrid Schema Evolution: ORM models vs direct sqlite3 parameterized helpers in newer modules.",
              "  3. Route Path Differences: Tests querying /admin/login instead of /auth/login.",
              "Academic Integrity: Disclosed transparently to demonstrate rigorous test execution and codebase introspection."],
             header_color=C_GREEN)

    # ==================== SLIDE 13: LIMITATIONS & FUTURE ENHANCEMENTS ====================
    s13 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s13, "12. Scope Limitations & Future Enhancements", "Critical Analysis & Roadmap")
    add_card(s13, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.1),
             "Current Project Limitations",
             ["Single-File SQLite Storage: Ideal for academic demonstration and zero-setup deployment; limited for high-concurrency multi-region write loads.",
              "Simulated Payment Gateway: Payments recorded internally (Cash, Card, UPI reference) without live bank API redirection.",
              "Text-Based Telematics: Roadside assistance locations captured via text addresses and coordinates rather than live GPS stream.",
              "Single Workshop Affiliation: Mechanics currently belong to a single primary workshop.",
              "Manual Reminder Entry: Service maintenance reminders scheduled manually rather than automated OBD-II mileage sync."])
    add_card(s13, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.1),
             "Future Development Roadmap",
             ["Live Payment Gateway Integration: Stripe / Razorpay webhooks for instant digital receipt generation.",
              "Real-Time Telematics & Live Maps: Leaflet.js / Mapbox integration with WebSocket streaming for roadside mechanic tracking.",
              "Automated SMS/Email Dispatch: Twilio SMS and SendGrid SMTP integration for booking alerts.",
              "AI Predictive Maintenance: Machine learning model analyzing vehicle age and mileage to recommend preventive service.",
              "Cross-Platform Mobile Apps: Flutter or React Native mobile applications for on-the-go driver roadside assistance."],
             header_color=C_GREEN)

    # ==================== SLIDE 14: VIVA VOCE COACHING & TOP QUESTIONS ====================
    s14 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s14, "13. Viva Voce Defense Strategy & Review Questions", "Faculty Panel Preparation")
    add_card(s14, Inches(0.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Q1: Why SQLite instead of MySQL?",
             ["Zero-Configuration & Portability: Entire relational database is self-contained in a single file (autoassist.db).",
              "Full ACID Compliance: Ensures transactional integrity for billing and status updates.",
              "WAL Mode Optimization: Write-Ahead Logging allows concurrent readers while writing.",
              "Honest Defense: Ideal for desktop/local deployments; easy migration to PostgreSQL for distributed enterprise scale."])
    add_card(s14, Inches(4.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Q2: How is Security Enforced?",
             ["Password Protection: Werkzeug PBKDF2/SHA-256 with unique cryptographic salt per user.",
              "Session Guards: Custom @role_required decorators verify session credentials on every protected HTTP route.",
              "SQL Injection Resilience: Parameterized SQL (?) ensures user input is never concatenated into queries.",
              "Single-Use Tokens: Password recovery tokens are hashed and invalidated immediately upon use."],
             header_color=C_GREEN)
    add_card(s14, Inches(8.8), Inches(1.6), Inches(3.7), Inches(5.1),
             "Q3: How are Bay Conflicts Prevented?",
             ["Workshop-Specific Filtering: Mechanics are filtered strictly by workshop_id.",
              "Availability Verification: System checks availability_status == 'available' and is_available == 1.",
              "Atomic Assignment: Setting mechanic to 'busy' prevents concurrent double-booking of technicians.",
              "Milestone Auditing: service_status_history records every stage transition with user ID and timestamp."],
             header_color=C_BLUE)

    # ==================== SLIDE 15: SUMMARY & CONCLUSION ====================
    s15 = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s15, "14. Conclusion & Learning Outcomes", "Summary of Work")
    add_card(s15, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.1),
             "Project Accomplishments",
             ["Delivered a complete, functional web-based automotive care platform addressing paper-based inefficiencies.",
              "Implemented 3 primary operational roles (Customer, Workshop Admin, Mechanic) with tailored user flows.",
              "Designed a normalized relational schema with 24 tables, foreign keys, and 39 performance indexes.",
              "Integrated core service booking, dynamic mechanic allocation, emergency roadside assistance, and calculated invoicing.",
              "Developed responsive, automotive-themed user interface utilizing Jinja2 templates and Bootstrap 5.3."])
    add_card(s15, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.1),
             "Academic Learning Outcomes",
             ["Mastered full-stack web application engineering using Python and Flask microframework.",
              "Gained in-depth expertise in relational database modeling, foreign key constraints, and SQL parameterization.",
              "Applied software engineering principles: Three-Tier MVC architecture, modular blueprints, and RBAC.",
              "Conducted hands-on software testing (unit, integration, black-box, white-box) and technical auditing.",
              "Prepared professional technical documentation, UML diagrams, and academic project presentation."],
             header_color=C_GREEN)

    output_path = "AutoAssist_Final_Review_Presentation.pptx"
    prs.save(output_path)
    print(f"[OK] Successfully generated: {output_path} with {len(prs.slides)} slides.")

if __name__ == "__main__":
    create_presentation()
