import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

def build_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Color Palette: Clean Light Academic Theme
    BG_LIGHT = RGBColor(248, 250, 252)       # #F8FAFC
    CARD_BG = RGBColor(255, 255, 255)        # #FFFFFF
    CARD_BORDER = RGBColor(203, 213, 225)    # #CBD5E1
    NAVY_PRIMARY = RGBColor(30, 58, 138)     # #1E3A8A
    TEXT_HEAD = RGBColor(15, 23, 42)         # #0F172A
    TEXT_BODY = RGBColor(51, 65, 85)         # #334155
    TEXT_MUTED = RGBColor(100, 116, 139)     # #64748B
    AMBER_ACCENT = RGBColor(217, 119, 6)     # #D97706
    BLUE_ACCENT = RGBColor(2, 132, 199)      # #0284C7
    GREEN_ACCENT = RGBColor(5, 150, 105)     # #059669
    RED_ACCENT = RGBColor(220, 38, 38)       # #DC2626
    ROW_ALT = RGBColor(241, 245, 249)        # #F1F5F9

    blank_layout = prs.slide_layouts[6]

    def apply_background(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_LIGHT
        bg.line.fill.background()
        return bg

    def add_header(slide, title_text, category_text="AUTOASSIST – MCA MINI PROJECT REVIEW"):
        tb_cat = slide.shapes.add_textbox(Inches(0.8), Inches(0.35), Inches(11.5), Inches(0.35))
        tf_cat = tb_cat.text_frame
        tf_cat.word_wrap = True
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = category_text.upper()
        p_cat.font.size = Pt(11)
        p_cat.font.bold = True
        p_cat.font.color.rgb = AMBER_ACCENT

        tb_title = slide.shapes.add_textbox(Inches(0.8), Inches(0.65), Inches(11.5), Inches(0.65))
        tf_title = tb_title.text_frame
        tf_title.word_wrap = True
        p_title = tf_title.paragraphs[0]
        p_title.text = title_text
        p_title.font.size = Pt(22)
        p_title.font.bold = True
        p_title.font.color.rgb = TEXT_HEAD

        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.35), Inches(11.733), Inches(0.025))
        line.fill.solid()
        line.fill.fore_color.rgb = CARD_BORDER
        line.line.fill.background()

    def add_card(slide, left, top, width, height, bg_color=CARD_BG, border_color=CARD_BORDER):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = bg_color
        card.line.color.rgb = border_color
        card.line.width = Pt(1.2)
        return card

    def format_table(table, col_widths, headers, data_rows, header_bg=NAVY_PRIMARY):
        for idx, w in enumerate(col_widths):
            table.columns[idx].width = w

        for c_idx, h in enumerate(headers):
            cell = table.cell(0, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_bg
            p = cell.text_frame.paragraphs[0]
            p.text = h
            p.font.bold = True
            p.font.size = Pt(9.5)
            p.font.color.rgb = RGBColor(255, 255, 255)
            p.alignment = PP_ALIGN.CENTER

        for r_idx, row_data in enumerate(data_rows, start=1):
            bg_col = ROW_ALT if r_idx % 2 == 0 else CARD_BG
            for c_idx, val in enumerate(row_data):
                cell = table.cell(r_idx, c_idx)
                cell.fill.solid()
                cell.fill.fore_color.rgb = bg_col
                p = cell.text_frame.paragraphs[0]
                p.text = str(val)
                p.font.size = Pt(8.5)
                p.font.color.rgb = TEXT_BODY
                if c_idx in (0, 2):
                    p.alignment = PP_ALIGN.CENTER
                if "Primary Key" in str(val) or "Foreign Key" in str(val) or "PK" in str(val) or "FK" in str(val):
                    p.font.bold = True
                    p.font.color.rgb = NAVY_PRIMARY

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    apply_background(s1)
    add_card(s1, Inches(1.2), Inches(0.8), Inches(10.933), Inches(5.9), CARD_BG, NAVY_PRIMARY)

    tb1 = s1.shapes.add_textbox(Inches(1.5), Inches(1.0), Inches(10.3), Inches(5.5))
    tf1 = tb1.text_frame
    tf1.word_wrap = True

    p = tf1.paragraphs[0]
    p.text = "AUTOASSIST"
    p.font.size = Pt(44)
    p.font.bold = True
    p.font.color.rgb = NAVY_PRIMARY
    p.alignment = PP_ALIGN.CENTER

    p2 = tf1.add_paragraph()
    p2.text = "Smart Vehicle Care Platform"
    p2.font.size = Pt(20)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_HEAD
    p2.alignment = PP_ALIGN.CENTER

    p3 = tf1.add_paragraph()
    p3.text = "MCA Mini Project – Review Presentation"
    p3.font.size = Pt(14)
    p3.font.bold = True
    p3.font.color.rgb = AMBER_ACCENT
    p3.alignment = PP_ALIGN.CENTER

    # Left Column: Student Details
    add_card(s1, Inches(1.8), Inches(3.4), Inches(4.5), Inches(2.8), ROW_ALT, CARD_BORDER)
    tb_c1 = s1.shapes.add_textbox(Inches(1.9), Inches(3.5), Inches(4.3), Inches(2.6))
    tfc1 = tb_c1.text_frame
    p_c1 = tfc1.paragraphs[0]
    p_c1.text = "STUDENT DETAILS:"
    p_c1.font.size = Pt(11)
    p_c1.font.bold = True
    p_c1.font.color.rgb = NAVY_PRIMARY

    p_c1_2 = tfc1.add_paragraph()
    p_c1_2.text = "APARNA VISWANADH"
    p_c1_2.font.size = Pt(16)
    p_c1_2.font.bold = True
    p_c1_2.font.color.rgb = TEXT_HEAD

    p_c1_3 = tfc1.add_paragraph()
    p_c1_3.text = "Register No: SJC25MCA016\nDept: Department of Computer Applications (MCA)\nAcademic Year: 2025–2026"
    p_c1_3.font.size = Pt(11.5)
    p_c1_3.font.color.rgb = TEXT_BODY

    # Right Column: Guide & Institution Details
    add_card(s1, Inches(7.0), Inches(3.4), Inches(4.5), Inches(2.8), ROW_ALT, CARD_BORDER)
    tb_c2 = s1.shapes.add_textbox(Inches(7.1), Inches(3.5), Inches(4.3), Inches(2.6))
    tfc2 = tb_c2.text_frame
    p_c2 = tfc2.paragraphs[0]
    p_c2.text = "GUIDANCE & COLLEGE:"
    p_c2.font.size = Pt(11)
    p_c2.font.bold = True
    p_c2.font.color.rgb = NAVY_PRIMARY

    p_c2_2 = tfc2.add_paragraph()
    p_c2_2.text = "Prof. Alex Jose (Project Guide)"
    p_c2_2.font.size = Pt(14)
    p_c2_2.font.bold = True
    p_c2_2.font.color.rgb = TEXT_HEAD

    p_c2_3 = tfc2.add_paragraph()
    p_c2_3.text = "St. Joseph's College of Engineering and Technology, Palai\n(Autonomous)\nAffiliated to APJ Abdul Kalam Technological University (KTU)"
    p_c2_3.font.size = Pt(11.5)
    p_c2_3.font.color.rgb = TEXT_BODY

    # =========================================================================
    # SLIDE 2: PROJECT INTRODUCTION
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    apply_background(s2)
    add_header(s2, "AutoAssist – Project Introduction")

    add_card(s2, Inches(0.8), Inches(1.6), Inches(11.733), Inches(5.2), CARD_BG, NAVY_PRIMARY)
    tb_intro = s2.shapes.add_textbox(Inches(1.1), Inches(1.8), Inches(11.1), Inches(4.8))
    tf_intro = tb_intro.text_frame
    tf_intro.word_wrap = True

    p = tf_intro.paragraphs[0]
    p.text = "AutoAssist is a web-based vehicle service and maintenance management system designed to organize vehicle servicing activities in one centralized platform."
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = NAVY_PRIMARY

    bullets = [
        ("Multi-Role Architecture", "The system provides separate access for Admin, Service Providers/Mechanics, and Customers to carry out dedicated operations."),
        ("Customer Capabilities", "Customers can register vehicles, request service, view service details, track live service status, and maintain a digital service history."),
        ("Service Provider Tools", "Service providers manage customer requests, update repair progress, record parts and labor charges, and generate invoices."),
        ("Core Motivation", "Reduces manual service-booking work, avoids missed or misplaced service records, and improves communication between customers and workshops."),
        ("Long-Term Value", "Customers access their service history whenever required, while administrators monitor platform activities from a unified dashboard.")
    ]
    for h, d in bullets:
        p_b = tf_intro.add_paragraph()
        p_b.text = f"✔ {h}: "
        p_b.font.size = Pt(12)
        p_b.font.bold = True
        p_b.font.color.rgb = TEXT_HEAD
        p_b2 = tf_intro.add_paragraph()
        p_b2.text = f"   {d}"
        p_b2.font.size = Pt(11)
        p_b2.font.color.rgb = TEXT_BODY

    # =========================================================================
    # SLIDE 3: EXISTING SYSTEM & DRAWBACKS
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    apply_background(s3)
    add_header(s3, "Existing System & Drawbacks")

    # Left: Existing Workflow
    add_card(s3, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2), CARD_BG, AMBER_ACCENT)
    tb_ex = s3.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.2), Inches(4.8))
    tf_ex = tb_ex.text_frame
    tf_ex.word_wrap = True
    p = tf_ex.paragraphs[0]
    p.text = "CURRENT WORKFLOW PRACTICES"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = AMBER_ACCENT

    ex_pts = [
        ("Manual Scheduling", "Handled through direct workshop visits, phone calls, and WhatsApp messages."),
        ("Disconnected Systems", "Each service center maintains records using notebooks, paper registers, or isolated spreadsheets."),
        ("Comparison Difficulty", "Customers must call multiple workshops individually to enquire about service availability and rates."),
        ("Communication Gaps", "Repeated calls required to determine vehicle repair stage or expected handover time.")
    ]
    for h, d in ex_pts:
        p_h = tf_ex.add_paragraph()
        p_h.text = f"• {h}:"
        p_h.font.size = Pt(12)
        p_h.font.bold = True
        p_h.font.color.rgb = TEXT_HEAD
        p_d = tf_ex.add_paragraph()
        p_d.text = f"  {d}"
        p_d.font.size = Pt(10.5)
        p_d.font.color.rgb = TEXT_MUTED

    # Right: Drawbacks
    add_card(s3, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2), CARD_BG, RED_ACCENT)
    tb_dr = s3.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf_dr = tb_dr.text_frame
    tf_dr.word_wrap = True
    p = tf_dr.paragraphs[0]
    p.text = "CRITICAL DRAWBACKS"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = RED_ACCENT

    drawbacks = [
        "• Manual booking causes scheduling errors and booking confusion.",
        "• Customer and vehicle maintenance records are difficult to maintain centrally.",
        "• Previous service history is easily lost or misplaced.",
        "• Customers have limited visibility into live repair progress.",
        "• Routine service reminders and oil change schedules are missed.",
        "• Manual billing and payment calculations lead to discrepancies.",
        "• Generating business performance reports is tedious and time-consuming."
    ]
    for db in drawbacks:
        p_d = tf_dr.add_paragraph()
        p_d.text = db
        p_d.font.size = Pt(11)
        p_d.font.color.rgb = TEXT_BODY

    # =========================================================================
    # SLIDE 4: PROPOSED SYSTEM & OBJECTIVES
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    apply_background(s4)
    add_header(s4, "Proposed System & Project Objectives")

    # Left: Relevance
    add_card(s4, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2), CARD_BG, BLUE_ACCENT)
    tb_rel = s4.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.2), Inches(4.8))
    tf_rel = tb_rel.text_frame
    tf_rel.word_wrap = True
    p = tf_rel.paragraphs[0]
    p.text = "RELEVANCE OF THE PROPOSED SYSTEM"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = BLUE_ACCENT

    rels = [
        "• Centralized web-based hub connecting vehicle owners with service centers.",
        "• Allows workshops to publish verified packages, rates, and operating hours.",
        "• Dramatically cuts down paperwork and manual coordination delays.",
        "• Offers live service tracking from diagnostic check to vehicle delivery.",
        "• Maintains digital vehicle service records accessible anytime for resale value.",
        "• Provides organized digital billing and accounts receivable management."
    ]
    for r in rels:
        p_r = tf_rel.add_paragraph()
        p_r.text = r
        p_r.font.size = Pt(11)
        p_r.font.color.rgb = TEXT_BODY

    # Right: Objectives
    add_card(s4, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2), CARD_BG, GREEN_ACCENT)
    tb_obj = s4.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf_obj = tb_obj.text_frame
    tf_obj.word_wrap = True
    p = tf_obj.paragraphs[0]
    p.text = "PROJECT OBJECTIVES"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = GREEN_ACCENT

    objs = [
        ("Online Service Booking", "Provide a fast, slot-validated service scheduling mechanism."),
        ("Centralized Data Storage", "Store customer, garage vehicle, and workshop data in SQLite."),
        ("Digital Service History", "Maintain permanent audit logs of all repairs and inspections."),
        ("Status Transparency", "Provide 6-stage real-time tracking for customers and technicians."),
        ("Organized Invoicing", "Automate tax, discounts, and itemized billing calculations."),
        ("Service Reminders", "Support proactive maintenance scheduling and follow-ups.")
    ]
    for h, d in objs:
        p_h = tf_obj.add_paragraph()
        p_h.text = f"✔ {h}:"
        p_h.font.size = Pt(11.5)
        p_h.font.bold = True
        p_h.font.color.rgb = TEXT_HEAD
        p_d = tf_obj.add_paragraph()
        p_d.text = f"   {d}"
        p_d.font.size = Pt(10)
        p_d.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 5: MODULE DESCRIPTION
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    apply_background(s5)
    add_header(s5, "AutoAssist – Module Description")

    mod_data = [
        ("1. Admin Module 👨‍💼", NAVY_PRIMARY, Inches(0.8),
         "Controls overall system health, compliance, and multi-tenant reporting.",
         ["• Manage System Users & Roles",
          "• Review & Approve Service Providers",
          "• Manage Service Categories & Packages",
          "• Monitor Global Bookings & Milestones",
          "• System-Wide Financials & Payments",
          "• Handle Customer Feedback & Complaints",
          "• Database Health & Audit Reporting"]),

        ("2. Service Center / Mechanic 🔧", AMBER_ACCENT, Inches(4.85),
         "Empowers workshops to manage daily queue, technician roster, and repairs.",
         ["• Workshop Profile, Hours & Amenities",
          "• Configure Standard Service Packages",
          "• Accept/Reject Incoming Bookings",
          "• Allocate Mechanics to Job Cards",
          "• Log Inspection Findings & Parts Used",
          "• Advance Progress: 'In Progress' ➔ 'Done'",
          "• Generate Certified Itemized Invoices"]),

        ("3. Customer Module 👤", BLUE_ACCENT, Inches(8.9),
         "Provides vehicle owners with a modern, convenient service portal.",
         ["• Secure Registration & Profile Management",
          "• Multi-Vehicle Garage (Odometer, Specs)",
          "• Browse Workshops & Service Packages",
          "• Book Appointments with Slot Selection",
          "• Live 6-Stage Progress Tracking",
          "• View Certified Bills & Record Payments",
          "• Request 24/7 Roadside SOS Assistance"])
    ]

    for title, col, left, purpose, funcs in mod_data:
        add_card(s5, left, Inches(1.6), Inches(3.65), Inches(5.2), CARD_BG, col)
        tb = s5.shapes.add_textbox(left + Inches(0.15), Inches(1.75), Inches(3.35), Inches(4.9))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = col

        p_purp = tf.add_paragraph()
        p_purp.text = purpose
        p_purp.font.size = Pt(10)
        p_purp.font.color.rgb = TEXT_MUTED

        p_fhead = tf.add_paragraph()
        p_fhead.text = "Core Functions:"
        p_fhead.font.size = Pt(11)
        p_fhead.font.bold = True
        p_fhead.font.color.rgb = TEXT_HEAD

        for f in funcs:
            p_f = tf.add_paragraph()
            p_f.text = f
            p_f.font.size = Pt(10.5)
            p_f.font.color.rgb = TEXT_BODY

    # =========================================================================
    # SLIDE 6: TECHNOLOGY STACK
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    apply_background(s6)
    add_header(s6, "Technology Stack & Development Environment")

    techs = [
        ("Frontend Layer", "HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3",
         "Responsive dark & light UI components, mobile-friendly forms, and Chart.js visualization.", Inches(0.8), Inches(1.6), BLUE_ACCENT),
        ("Backend Framework", "Python 3.10 / 3.13 & Flask 3.x WSGI",
         "Modular application architecture using Flask Blueprints, routing, and Jinja2 templating.", Inches(6.8), Inches(1.6), NAVY_PRIMARY),
        ("Database Engine", "SQLite3 (Serverless Relational Storage)",
         "Zero-configuration database with WAL (Write-Ahead Logging) and Foreign Key enforcement.", Inches(0.8), Inches(4.2), GREEN_ACCENT),
        ("ORM & Authentication", "SQLAlchemy ORM & Werkzeug Security",
         "Object-relational mapping with salted cryptographic password hashing and RBAC decorators.", Inches(6.8), Inches(4.2), AMBER_ACCENT)
    ]

    for title, tools, desc, l, t, col in techs:
        add_card(s6, l, t, Inches(5.7), Inches(2.3), CARD_BG, col)
        tb = s6.shapes.add_textbox(l + Inches(0.2), t + Inches(0.15), Inches(5.3), Inches(2.0))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = col

        p_t = tf.add_paragraph()
        p_t.text = tools
        p_t.font.size = Pt(12)
        p_t.font.bold = True
        p_t.font.color.rgb = TEXT_HEAD

        p_d = tf.add_paragraph()
        p_d.text = desc
        p_d.font.size = Pt(11)
        p_d.font.color.rgb = TEXT_BODY

    # =========================================================================
    # SLIDE 7: TABLE DESIGNS - PART 1 (Users, Vehicles, Providers, MECHANICS)
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    apply_background(s7)
    add_header(s7, "Database Table Designs – Part 1 (Users, Vehicles, Providers, Mechanics)")

    # Top Left: tbl_user
    t1 = s7.shapes.add_table(6, 4, Inches(0.8), Inches(1.6), Inches(5.6), Inches(2.4)).table
    format_table(t1, [Inches(1.4), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["user_id", "INTEGER", "PK, Auto Inc", "Primary key for user"],
                  ["full_name", "VARCHAR(100)", "Not Null", "Full name of user"],
                  ["email", "VARCHAR(100)", "Unique, Not Null", "Login identifier"],
                  ["phone", "VARCHAR(15)", "Nullable", "Contact number"],
                  ["role", "VARCHAR(20)", "Default 'customer'", "customer/admin/provider"]],
                 header_bg=NAVY_PRIMARY)

    # Bottom Left: tbl_vehicle
    t2 = s7.shapes.add_table(6, 4, Inches(0.8), Inches(4.3), Inches(5.6), Inches(2.5)).table
    format_table(t2, [Inches(1.4), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["vehicle_id", "INTEGER", "PK, Auto Inc", "Unique vehicle ID"],
                  ["user_id", "INTEGER", "FK → tbl_user", "Vehicle owner ID"],
                  ["vehicle_number", "VARCHAR(20)", "Unique, Not Null", "License plate number"],
                  ["brand, model", "VARCHAR(50)", "Not Null", "Vehicle manufacturer & model"],
                  ["fuel_type", "VARCHAR(30)", "Nullable", "Petrol / Diesel / EV"]],
                 header_bg=BLUE_ACCENT)

    # Top Right: tbl_service_provider
    t3 = s7.shapes.add_table(6, 4, Inches(6.8), Inches(1.6), Inches(5.7), Inches(2.4)).table
    format_table(t3, [Inches(1.5), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["provider_id", "INTEGER", "PK, Auto Inc", "Unique workshop ID"],
                  ["user_id", "INTEGER", "FK → tbl_user", "Workshop owner user"],
                  ["provider_name", "VARCHAR(100)", "Not Null", "Workshop business name"],
                  ["phone, email", "VARCHAR(100)", "Not Null", "Workshop contact info"],
                  ["status", "VARCHAR(20)", "Default 'pending'", "Approval status"]],
                 header_bg=AMBER_ACCENT)

    # Bottom Right: tbl_mechanic  <--- ADDED EXPLICITLY!
    t4 = s7.shapes.add_table(6, 4, Inches(6.8), Inches(4.3), Inches(5.7), Inches(2.5)).table
    format_table(t4, [Inches(1.5), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["mechanic_id", "INTEGER", "PK, Auto Inc", "Unique mechanic ID"],
                  ["provider_id", "INTEGER", "FK → tbl_provider", "Associated workshop"],
                  ["name", "VARCHAR(100)", "Not Null", "Technician full name"],
                  ["specialization", "VARCHAR(100)", "Not Null", "Engine / Brakes / Electrical"],
                  ["status", "VARCHAR(20)", "Default 'available'", "Availability (available/busy)"]],
                 header_bg=GREEN_ACCENT)

    # =========================================================================
    # SLIDE 8: TABLE DESIGNS - PART 2 (Services, Bookings, Payments, Records)
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    apply_background(s8)
    add_header(s8, "Database Table Designs – Part 2 (Services, Bookings, Payments, Records)")

    # Top Left: tbl_service
    t5 = s8.shapes.add_table(6, 4, Inches(0.8), Inches(1.6), Inches(5.6), Inches(2.4)).table
    format_table(t5, [Inches(1.4), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["service_id", "INTEGER", "PK, Auto Inc", "Unique service ID"],
                  ["provider_id", "INTEGER", "FK → tbl_provider", "Issuing service center"],
                  ["service_name", "VARCHAR(100)", "Not Null", "Package / labor title"],
                  ["category", "VARCHAR(50)", "Not Null", "Maintenance category"],
                  ["price", "DECIMAL(10,2)", "Not Null", "Package base price (₹)"]],
                 header_bg=NAVY_PRIMARY)

    # Bottom Left: tbl_booking
    t6 = s8.shapes.add_table(6, 4, Inches(0.8), Inches(4.3), Inches(5.6), Inches(2.5)).table
    format_table(t6, [Inches(1.4), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["booking_id", "INTEGER", "PK, Auto Inc", "Unique booking reference"],
                  ["user_id, v_id", "INTEGER", "FKs", "Customer & vehicle IDs"],
                  ["provider_id, m_id", "INTEGER", "FKs", "Workshop & assigned mechanic"],
                  ["booking_date", "DATETIME", "Not Null", "Preferred slot timestamp"],
                  ["status", "VARCHAR(30)", "Default 'Pending'", "Pending / Active / Done"]],
                 header_bg=BLUE_ACCENT)

    # Top Right: tbl_payment
    t7 = s8.shapes.add_table(6, 4, Inches(6.8), Inches(1.6), Inches(5.7), Inches(2.4)).table
    format_table(t7, [Inches(1.5), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["payment_id", "INTEGER", "PK, Auto Inc", "Payment transaction ID"],
                  ["booking_id", "INTEGER", "FK → tbl_booking", "Linked booking record"],
                  ["payment_method", "VARCHAR(30)", "Not Null", "Cash / UPI / Card"],
                  ["amount", "DECIMAL(10,2)", "Not Null", "Settled bill amount (₹)"],
                  ["payment_status", "VARCHAR(20)", "Default 'Pending'", "Pending / Paid / Failed"]],
                 header_bg=AMBER_ACCENT)

    # Bottom Right: tbl_service_record
    t8 = s8.shapes.add_table(6, 4, Inches(6.8), Inches(4.3), Inches(5.7), Inches(2.5)).table
    format_table(t8, [Inches(1.5), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["record_id", "INTEGER", "PK, Auto Inc", "Service history entry ID"],
                  ["booking_id", "INTEGER", "FK → tbl_booking", "Associated service order"],
                  ["service_details", "TEXT", "Not Null", "Diagnostic & labor notes"],
                  ["parts_used", "TEXT", "Nullable", "Replaced components log"],
                  ["service_cost", "DECIMAL(10,2)", "Not Null", "Total calculated cost"]],
                 header_bg=GREEN_ACCENT)

    # =========================================================================
    # SLIDE 9: TABLE DESIGNS - PART 3 (Reviews, Reminders, Complaints)
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    apply_background(s9)
    add_header(s9, "Database Table Designs – Part 3 (Reviews, Reminders, Complaints)")

    # Top Left: tbl_review
    t9 = s9.shapes.add_table(5, 4, Inches(0.8), Inches(1.6), Inches(5.6), Inches(2.2)).table
    format_table(t9, [Inches(1.4), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["review_id", "INTEGER", "PK, Auto Inc", "Customer rating entry ID"],
                  ["user_id, p_id", "INTEGER", "FKs", "Customer & Workshop IDs"],
                  ["rating", "INTEGER", "1 to 5 Stars", "Customer satisfaction score"],
                  ["comment", "TEXT", "Nullable", "Customer feedback notes"]],
                 header_bg=NAVY_PRIMARY)

    # Bottom Left: tbl_reminder
    t10 = s9.shapes.add_table(5, 4, Inches(0.8), Inches(4.1), Inches(5.6), Inches(2.2)).table
    format_table(t10, [Inches(1.4), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["reminder_id", "INTEGER", "PK, Auto Inc", "Unique reminder notification ID"],
                  ["user_id, v_id", "INTEGER", "FKs", "Customer & vehicle IDs"],
                  ["reminder_type", "VARCHAR(50)", "Not Null", "Oil Change / Inspection"],
                  ["reminder_date", "DATE", "Not Null", "Trigger schedule date"]],
                 header_bg=BLUE_ACCENT)

    # Right: tbl_complaint
    t11 = s9.shapes.add_table(5, 4, Inches(6.8), Inches(1.6), Inches(5.7), Inches(2.2)).table
    format_table(t11, [Inches(1.5), Inches(1.1), Inches(1.4), Inches(1.7)],
                 ["Column Name", "Data Type", "Constraint", "Description"],
                 [["complaint_id", "INTEGER", "PK, Auto Inc", "Grievance ticket ID"],
                  ["user_id, b_id", "INTEGER", "FKs", "Customer & booking IDs"],
                  ["subject", "VARCHAR(150)", "Not Null", "Brief summary of issue"],
                  ["status", "VARCHAR(20)", "Default 'Open'", "Open / In Review / Resolved"]],
                 header_bg=RED_ACCENT)

    # Right Bottom: Integrity Card
    add_card(s9, Inches(6.8), Inches(4.1), Inches(5.7), Inches(2.7), ROW_ALT, CARD_BORDER)
    tb_sum = s9.shapes.add_textbox(Inches(7.0), Inches(4.2), Inches(5.3), Inches(2.5))
    tf_sum = tb_sum.text_frame
    tf_sum.word_wrap = True
    p = tf_sum.paragraphs[0]
    p.text = "🎯 Relational Database Integrity Highlights:"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = NAVY_PRIMARY

    p_body = tf_sum.add_paragraph()
    p_body.text = "• All 11 relational tables follow 3rd Normal Form (3NF) to eliminate data redundancy.\n• SQLite3 WAL (Write-Ahead Logging) mode allows concurrent reader processes while writing transactions.\n• Foreign key constraints (PRAGMA foreign_keys = ON) preserve parent-child referential integrity.\n• Includes dedicated tbl_mechanic entity for workshop technician rosters and live job allocations."
    p_body.font.size = Pt(10)
    p_body.font.color.rgb = TEXT_BODY

    # =========================================================================
    # SLIDE 10: CLASS DIAGRAM (WITH MECHANIC ENTITY)
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    apply_background(s10)
    add_header(s10, "UML Class Diagram – Relational Entities & Mechanic")

    class_img = "generate_ppt_assets/class_diagram_with_mechanic.png"
    if os.path.exists(class_img):
        s10.shapes.add_picture(class_img, Inches(0.8), Inches(1.5), Inches(8.3), Inches(5.4))

    # Right explanation
    add_card(s10, Inches(9.3), Inches(1.5), Inches(3.2), Inches(5.4), CARD_BG, NAVY_PRIMARY)
    tb_cl = s10.shapes.add_textbox(Inches(9.45), Inches(1.7), Inches(2.9), Inches(5.0))
    tf_cl = tb_cl.text_frame
    tf_cl.word_wrap = True
    p = tf_cl.paragraphs[0]
    p.text = "CLASS STRUCTURE"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = NAVY_PRIMARY

    cl_items = [
        ("User & Vehicle", "1-to-many relationship allowing customers to maintain multiple vehicles."),
        ("Provider & Mechanic", "1-to-many relationship where workshops employ multiple technicians."),
        ("Provider & Services", "Service centers publish multiple company-specific packages."),
        ("Booking Junction", "Central entity referencing User, Vehicle, Provider, and Mechanic."),
        ("Service Record", "Maintains diagnostic findings, parts used, and final costs."),
        ("Payments & Reviews", "1-to-1 payment settlement and customer rating feedback loop.")
    ]
    for h, d in cl_items:
        p_h = tf_cl.add_paragraph()
        p_h.text = f"• {h}:"
        p_h.font.size = Pt(11)
        p_h.font.bold = True
        p_h.font.color.rgb = TEXT_HEAD
        p_d = tf_cl.add_paragraph()
        p_d.text = d
        p_d.font.size = Pt(9.2)
        p_d.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 11: USE CASE DIAGRAM
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    apply_background(s11)
    add_header(s11, "UML Use Case Diagram – Actor Interactions")

    uc_img = "generate_ppt_assets/use_case_diagram_light.png"
    if os.path.exists(uc_img):
        s11.shapes.add_picture(uc_img, Inches(0.8), Inches(1.5), Inches(8.0), Inches(5.4))

    add_card(s11, Inches(9.0), Inches(1.5), Inches(3.5), Inches(5.4), CARD_BG, BLUE_ACCENT)
    tb_uc = s11.shapes.add_textbox(Inches(9.15), Inches(1.7), Inches(3.2), Inches(5.0))
    tf_uc = tb_uc.text_frame
    tf_uc.word_wrap = True
    p = tf_uc.paragraphs[0]
    p.text = "SYSTEM ROLES"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = BLUE_ACCENT

    uc_items = [
        ("👤 Customer Actor", "Registers vehicles, books service slots, tracks repair milestones, accesses bills, and requests SOS."),
        ("🔧 Service Provider / Mechanic", "Manages catalog pricing, accepts bookings, assigns mechanics, logs diagnostics, and records parts & billing."),
        ("👨‍💼 Administrator", "Monitors global activity, manages providers, resolves complaints, and reviews analytics.")
    ]
    for h, d in uc_items:
        p_h = tf_uc.add_paragraph()
        p_h.text = h
        p_h.font.size = Pt(12)
        p_h.font.bold = True
        p_h.font.color.rgb = TEXT_HEAD
        p_d = tf_uc.add_paragraph()
        p_d.text = d
        p_d.font.size = Pt(10)
        p_d.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 12: CORE USER INTERFACE FORMS
    # =========================================================================
    s12 = prs.slides.add_slide(blank_layout)
    apply_background(s12)
    add_header(s12, "Core User Interface Forms & Workflows")

    form_grid = [
        ("Registration & Login", "Full Name, Email, Phone, Password, Role selector with validation.", Inches(0.8), Inches(1.6), BLUE_ACCENT),
        ("Provider Onboarding", "Workshop name, Owner, Address, Contact, Operating hours.", Inches(4.85), Inches(1.6), NAVY_PRIMARY),
        ("Add Vehicle Garage", "Registration plate, Vehicle type, Brand, Model, Year, Fuel type.", Inches(8.9), Inches(1.6), GREEN_ACCENT),
        ("Add Service Package", "Service name, Category, Scope, Base price (₹), Duration, Availability.", Inches(0.8), Inches(4.3), AMBER_ACCENT),
        ("Book Service Form", "Select vehicle, Select workshop, Pick date/time, Enter problem notes.", Inches(4.85), Inches(4.3), BLUE_ACCENT),
        ("Status & Payment Form", "Milestone update, Parts used, Payment method (Cash/UPI/Card), Receipt.", Inches(8.9), Inches(4.3), RED_ACCENT)
    ]

    for title, desc, l, t, col in form_grid:
        add_card(s12, l, t, Inches(3.65), Inches(2.4), CARD_BG, col)
        tb = s12.shapes.add_textbox(l + Inches(0.15), t + Inches(0.15), Inches(3.35), Inches(2.1))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = col

        p_d = tf.add_paragraph()
        p_d.text = desc
        p_d.font.size = Pt(11)
        p_d.font.color.rgb = TEXT_BODY

    # =========================================================================
    # SLIDE 13: CURRENT IMPLEMENTATION STATUS
    # =========================================================================
    s13 = prs.slides.add_slide(blank_layout)
    apply_background(s13)
    add_header(s13, "Current Project Implementation Status")

    # Left: 100% Completed Features
    add_card(s13, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2), CARD_BG, GREEN_ACCENT)
    tb_done = s13.shapes.add_textbox(Inches(1.0), Inches(1.75), Inches(5.2), Inches(4.8))
    tf_done = tb_done.text_frame
    tf_done.word_wrap = True
    p = tf_done.paragraphs[0]
    p.text = "✅ FULLY IMPLEMENTED (100% LIVE)"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = GREEN_ACCENT

    done_feats = [
        "✔ User Authentication & Role-Based Access Control (RBAC)",
        "✔ Multi-Vehicle Garage Management (Odometer, Specs)",
        "✔ Workshop Directory & Service Catalog Management",
        "✔ Slot-Validated Service Booking Engine",
        "✔ Real-Time Milestone Progress Tracker (6-Stage Pipeline)",
        "✔ Mechanic Table, Roster Management & Workload Allocation",
        "✔ Certified Invoicing Engine with Tax/Discount & Print View",
        "✔ Payment Record Management & Receipts",
        "✔ 24/7 Emergency Roadside Assistance (SOS) Dispatch",
        "✔ Chart.js Business Analytics Dashboard (Revenue Trends)"
    ]
    for feat in done_feats:
        p_f = tf_done.add_paragraph()
        p_f.text = feat
        p_f.font.size = Pt(10.5)
        p_f.font.color.rgb = TEXT_BODY

    # Right: Future Scope / Roadmap
    add_card(s13, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2), CARD_BG, AMBER_ACCENT)
    tb_fut = s13.shapes.add_textbox(Inches(7.0), Inches(1.75), Inches(5.3), Inches(4.8))
    tf_fut = tb_fut.text_frame
    tf_fut.word_wrap = True
    p = tf_fut.paragraphs[0]
    p.text = "🔮 PLANNED / FUTURE ENHANCEMENTS"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = AMBER_ACCENT

    futs = [
        ("Online Payment Gateway", "Integration with Razorpay / Stripe for instant UPI and Net-Banking."),
        ("Automated Alerts", "WhatsApp & SMS notifications via Twilio API for service readiness."),
        ("Live GPS Tracking", "Google Maps integration to track breakdown rescue van in real time."),
        ("AI Maintenance Advisor", "Predictive maintenance forecasting based on mileage and service history."),
        ("Mobile App Ecosystem", "Cross-platform mobile apps for drivers built with Flutter / React Native."),
        ("Cloud Production Hosting", "Containerized deployment using Docker and AWS / Render cloud.")
    ]
    for h, d in futs:
        p_h = tf_fut.add_paragraph()
        p_h.text = f"✦ {h}:"
        p_h.font.size = Pt(11)
        p_h.font.bold = True
        p_h.font.color.rgb = TEXT_HEAD
        p_d = tf_fut.add_paragraph()
        p_d.text = f"   {d}"
        p_d.font.size = Pt(9.5)
        p_d.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 14: THANK YOU
    # =========================================================================
    s14 = prs.slides.add_slide(blank_layout)
    apply_background(s14)

    add_card(s14, Inches(2.2), Inches(1.5), Inches(8.933), Inches(4.5), CARD_BG, NAVY_PRIMARY)
    tb_ty = s14.shapes.add_textbox(Inches(2.5), Inches(1.8), Inches(8.333), Inches(3.9))
    tf_ty = tb_ty.text_frame
    tf_ty.word_wrap = True

    p = tf_ty.paragraphs[0]
    p.text = "THANK YOU!"
    p.font.size = Pt(46)
    p.font.bold = True
    p.font.color.rgb = NAVY_PRIMARY
    p.alignment = PP_ALIGN.CENTER

    p2 = tf_ty.add_paragraph()
    p2.text = "AutoAssist – Smart Vehicle Care Platform"
    p2.font.size = Pt(19)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_HEAD
    p2.alignment = PP_ALIGN.CENTER

    p3 = tf_ty.add_paragraph()
    p3.text = "Questions & Feedback"
    p3.font.size = Pt(15)
    p3.font.color.rgb = AMBER_ACCENT
    p3.font.bold = True
    p3.alignment = PP_ALIGN.CENTER

    p_sp = tf_ty.add_paragraph()
    p_sp.text = ""

    p4 = tf_ty.add_paragraph()
    p4.text = "Candidate: APARNA VISWANADH (Reg No: SJC25MCA016)\nProject Guide: Prof. Alex Jose\nDepartment of Computer Applications (MCA)\nSt. Joseph's College of Engineering and Technology, Palai"
    p4.font.size = Pt(12.5)
    p4.font.color.rgb = TEXT_BODY
    p4.alignment = PP_ALIGN.CENTER

    output_path = "AutoAssist_Review_Presentation.pptx"
    prs.save(output_path)
    print(f"Updated presentation saved successfully to: {output_path}")

if __name__ == "__main__":
    build_presentation()
