"""
Tyres and Accessories Inventory & Order Management Service for AutoAssist Phase 9.
Handles:
1. Tyre Catalog Management (CRUD, Stock Adjustments, Active Toggle)
2. Accessory Catalog Management (CRUD, Stock Adjustments, Active Toggle)
3. Customer Browsing with Advanced Filters & Availability Checks
4. Strict Stock Validation & Atomic Stock Deductions
5. Accessory & Tyre Order Placement (accessory_orders, accessory_order_items)
6. Order Fulfillment & Customer Cancellation with Automatic Restocking
"""

from datetime import datetime
from database import query_db, execute_db
from services.booking_service import create_notification

ALLOWED_TYRE_TYPES = ("Tubeless", "Tube", "Run-Flat")
ALLOWED_TYRE_SEASONS = ("All-Season", "Summer", "Winter")
ALLOWED_VEHICLE_TYPES = ("Car", "Two-Wheeler", "SUV", "Bike", "Truck")

ALLOWED_ORDER_STATUSES = ("placed", "processing", "shipped", "delivered", "cancelled")
ALLOWED_PAYMENT_STATUSES = ("pending", "paid", "failed", "refunded")

# --- TYRE MANAGEMENT ---

def get_tyres(search_query: str = None, brand: str = None, vehicle_type: str = None,
              tyre_type: str = None, season: str = None, in_stock_only: bool = False,
              active_only: bool = False, is_active: int = None):
    """
    Fetch tyres with optional search query and filters.
    """
    if is_active is not None:
        active_only = bool(is_active)

    sql = "SELECT * FROM tyres WHERE 1=1"
    params = []

    if active_only:
        sql += " AND is_active = 1"

    if in_stock_only:
        sql += " AND stock_quantity > 0"

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (brand LIKE ? OR model LIKE ? OR size LIKE ?)"
        params.extend([term, term, term])

    if brand and brand.strip():
        sql += " AND brand = ?"
        params.append(brand.strip())

    if vehicle_type and vehicle_type.strip():
        sql += " AND vehicle_type = ?"
        params.append(vehicle_type.strip())

    if tyre_type and tyre_type.strip():
        sql += " AND tyre_type = ?"
        params.append(tyre_type.strip())

    if season and season.strip():
        sql += " AND season = ?"
        params.append(season.strip())

    sql += " ORDER BY brand ASC, model ASC, id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_tyre_by_id(tyre_id: int):
    """Fetch a single tyre by ID."""
    row = query_db("SELECT * FROM tyres WHERE id = ?", (tyre_id,), one=True)
    return dict(row) if row else None

def add_tyre(brand: str, model: str, size: str, tyre_type: str,
             season: str, vehicle_type: str, price: float,
             stock_quantity: int = 0, is_active: int = 1):
    """
    Registers a new tyre in the platform catalog.
    """
    if not brand or not brand.strip():
        return False, None, "Tyre brand is required."
    brand = brand.strip()

    if not model or not model.strip():
        return False, None, "Tyre model is required."
    model = model.strip()

    if not size or not size.strip():
        return False, None, "Tyre size specification is required (e.g., 205/55 R16)."
    size = size.strip()

    if tyre_type not in ALLOWED_TYRE_TYPES:
        return False, None, f"Invalid tyre type. Allowed: {', '.join(ALLOWED_TYRE_TYPES)}"

    season = season.strip() if season else "All-Season"
    if season not in ALLOWED_TYRE_SEASONS:
        return False, None, f"Invalid season. Allowed: {', '.join(ALLOWED_TYRE_SEASONS)}"

    if vehicle_type not in ALLOWED_VEHICLE_TYPES:
        return False, None, f"Invalid vehicle type. Allowed: {', '.join(ALLOWED_VEHICLE_TYPES)}"

    try:
        price = float(price)
        if price <= 0:
            return False, None, "Tyre price must be greater than zero."
    except (ValueError, TypeError):
        return False, None, "Tyre price must be a valid number."

    try:
        stock_quantity = int(stock_quantity)
        if stock_quantity < 0:
            return False, None, "Stock quantity cannot be negative."
    except (ValueError, TypeError):
        return False, None, "Stock quantity must be a valid integer."

    active_val = 1 if is_active in (1, "1", True, "true") else 0

    cur = execute_db(
        """INSERT INTO tyres 
           (brand, model, size, tyre_type, season, vehicle_type, price, stock_quantity, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (brand, model, size, tyre_type, season, vehicle_type, price, stock_quantity, active_val)
    )

    return True, cur.lastrowid, f"Tyre '{brand} {model}' added successfully."

def update_tyre(tyre_id: int, brand: str, model: str, size: str, tyre_type: str,
                season: str, vehicle_type: str, price: float,
                stock_quantity: int, is_active: int = 1):
    """
    Updates an existing tyre's specifications and stock.
    """
    tyre = get_tyre_by_id(tyre_id)
    if not tyre:
        return False, "Tyre not found."

    if not brand or not brand.strip():
        return False, "Tyre brand is required."
    brand = brand.strip()

    if not model or not model.strip():
        return False, "Tyre model is required."
    model = model.strip()

    if not size or not size.strip():
        return False, "Tyre size specification is required."
    size = size.strip()

    if tyre_type not in ALLOWED_TYRE_TYPES:
        return False, f"Invalid tyre type. Allowed: {', '.join(ALLOWED_TYRE_TYPES)}"

    season = season.strip() if season else "All-Season"
    if season not in ALLOWED_TYRE_SEASONS:
        return False, f"Invalid season. Allowed: {', '.join(ALLOWED_TYRE_SEASONS)}"

    if vehicle_type not in ALLOWED_VEHICLE_TYPES:
        return False, f"Invalid vehicle type. Allowed: {', '.join(ALLOWED_VEHICLE_TYPES)}"

    try:
        price = float(price)
        if price <= 0:
            return False, "Tyre price must be greater than zero."
    except (ValueError, TypeError):
        return False, "Tyre price must be a valid number."

    try:
        stock_quantity = int(stock_quantity)
        if stock_quantity < 0:
            return False, "Stock quantity cannot be negative."
    except (ValueError, TypeError):
        return False, "Stock quantity must be a valid integer."

    active_val = 1 if is_active in (1, "1", True, "true") else 0

    execute_db(
        """UPDATE tyres 
           SET brand = ?, model = ?, size = ?, tyre_type = ?, season = ?,
               vehicle_type = ?, price = ?, stock_quantity = ?, is_active = ?
           WHERE id = ?""",
        (brand, model, size, tyre_type, season, vehicle_type, price, stock_quantity, active_val, tyre_id)
    )

    return True, f"Tyre '{brand} {model}' updated successfully."

def update_tyre_stock(tyre_id: int, quantity: int, mode: str = "set"):
    """
    Updates tyre stock quantity.
    mode = "set" replaces quantity; mode = "adjust" adds/subtracts quantity.
    """
    tyre = get_tyre_by_id(tyre_id)
    if not tyre:
        return False, "Tyre not found."

    try:
        qty = int(quantity)
    except (ValueError, TypeError):
        return False, "Quantity must be an integer."

    if mode == "set":
        new_stock = qty
    elif mode == "adjust":
        new_stock = tyre["stock_quantity"] + qty
    else:
        return False, f"Unknown mode: {mode}"

    if new_stock < 0:
        return False, f"Resulting stock ({new_stock}) cannot be negative."

    execute_db("UPDATE tyres SET stock_quantity = ? WHERE id = ?", (new_stock, tyre_id))
    return True, f"Tyre stock updated to {new_stock} units."

def toggle_tyre_status(tyre_id: int):
    """
    Activates or deactivates a tyre item.
    """
    tyre = get_tyre_by_id(tyre_id)
    if not tyre:
        return False, "Tyre not found."

    new_val = 0 if tyre["is_active"] == 1 else 1
    execute_db("UPDATE tyres SET is_active = ? WHERE id = ?", (new_val, tyre_id))

    action_label = "deactivated" if new_val == 0 else "activated"
    return True, f"Tyre '{tyre['brand']} {tyre['model']}' has been {action_label}."


# --- ACCESSORY MANAGEMENT ---

def get_accessories(search_query: str = None, category: str = None,
                    in_stock_only: bool = False, active_only: bool = False, is_active: int = None):
    """
    Fetch accessories with optional search and category filters.
    """
    if is_active is not None:
        active_only = bool(is_active)

    sql = "SELECT * FROM accessories WHERE 1=1"
    params = []

    if active_only:
        sql += " AND is_active = 1"

    if in_stock_only:
        sql += " AND stock_quantity > 0"

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (name LIKE ? OR description LIKE ? OR compatible_vehicles LIKE ?)"
        params.extend([term, term, term])

    if category and category.strip():
        sql += " AND category = ?"
        params.append(category.strip())

    sql += " ORDER BY category ASC, name ASC, id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def get_accessory_by_id(accessory_id: int):
    """Fetch a single accessory by ID."""
    row = query_db("SELECT * FROM accessories WHERE id = ?", (accessory_id,), one=True)
    return dict(row) if row else None

def get_accessory_categories():
    """Fetch unique active accessory categories."""
    rows = query_db("SELECT DISTINCT category FROM accessories WHERE category IS NOT NULL AND category != '' ORDER BY category ASC")
    return [r["category"] for r in rows]

def add_accessory(name: str, category: str, description: str = "",
                  compatible_vehicles: str = "Universal", price: float = 0.0,
                  stock_quantity: int = 0, is_active: int = 1):
    """
    Registers a new accessory in the platform catalog.
    """
    if not name or not name.strip():
        return False, None, "Accessory name is required."
    name = name.strip()

    if not category or not category.strip():
        return False, None, "Category is required."
    category = category.strip()

    try:
        price = float(price)
        if price <= 0:
            return False, None, "Price must be greater than zero."
    except (ValueError, TypeError):
        return False, None, "Price must be a valid number."

    try:
        stock_quantity = int(stock_quantity)
        if stock_quantity < 0:
            return False, None, "Stock quantity cannot be negative."
    except (ValueError, TypeError):
        return False, None, "Stock quantity must be a valid integer."

    active_val = 1 if is_active in (1, "1", True, "true") else 0

    cur = execute_db(
        """INSERT INTO accessories 
           (name, category, description, compatible_vehicles, price, stock_quantity, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (name, category, description.strip() if description else "",
         compatible_vehicles.strip() if compatible_vehicles else "Universal",
         price, stock_quantity, active_val)
    )

    return True, cur.lastrowid, f"Accessory '{name}' registered successfully."

def update_accessory(accessory_id: int, name: str, category: str, description: str,
                     compatible_vehicles: str, price: float, stock_quantity: int,
                     is_active: int = 1):
    """
    Updates an existing accessory.
    """
    acc = get_accessory_by_id(accessory_id)
    if not acc:
        return False, "Accessory not found."

    if not name or not name.strip():
        return False, "Accessory name is required."
    name = name.strip()

    if not category or not category.strip():
        return False, "Category is required."
    category = category.strip()

    try:
        price = float(price)
        if price <= 0:
            return False, "Price must be greater than zero."
    except (ValueError, TypeError):
        return False, "Price must be a valid number."

    try:
        stock_quantity = int(stock_quantity)
        if stock_quantity < 0:
            return False, "Stock quantity cannot be negative."
    except (ValueError, TypeError):
        return False, "Stock quantity must be a valid integer."

    active_val = 1 if is_active in (1, "1", True, "true") else 0

    execute_db(
        """UPDATE accessories 
           SET name = ?, category = ?, description = ?, compatible_vehicles = ?,
               price = ?, stock_quantity = ?, is_active = ?
           WHERE id = ?""",
        (name, category, description.strip() if description else "",
         compatible_vehicles.strip() if compatible_vehicles else "Universal",
         price, stock_quantity, active_val, accessory_id)
    )

    return True, f"Accessory '{name}' updated successfully."

def update_accessory_stock(accessory_id: int, quantity: int, mode: str = "set"):
    """
    Updates accessory stock quantity.
    """
    acc = get_accessory_by_id(accessory_id)
    if not acc:
        return False, "Accessory not found."

    try:
        qty = int(quantity)
    except (ValueError, TypeError):
        return False, "Quantity must be an integer."

    if mode == "set":
        new_stock = qty
    elif mode == "adjust":
        new_stock = acc["stock_quantity"] + qty
    else:
        return False, f"Unknown mode: {mode}"

    if new_stock < 0:
        return False, f"Resulting stock ({new_stock}) cannot be negative."

    execute_db("UPDATE accessories SET stock_quantity = ? WHERE id = ?", (new_stock, accessory_id))
    return True, f"Accessory stock updated to {new_stock} units."

def toggle_accessory_status(accessory_id: int):
    """
    Activates or deactivates an accessory item.
    """
    acc = get_accessory_by_id(accessory_id)
    if not acc:
        return False, "Accessory not found."

    new_val = 0 if acc["is_active"] == 1 else 1
    execute_db("UPDATE accessories SET is_active = ? WHERE id = ?", (new_val, accessory_id))

    action_label = "deactivated" if new_val == 0 else "activated"
    return True, f"Accessory '{acc['name']}' has been {action_label}."


# --- ACCESSORY & TYRE ORDERING ENGINE ---

def generate_order_number():
    """Generates unique sequential order reference: ORD-YYYY-XXXXX"""
    year = datetime.now().year
    count_row = query_db("SELECT COUNT(*) AS c FROM accessory_orders", one=True)
    seq = (count_row["c"] or 0) + 1
    return f"ORD-{year}-{seq:05d}"

def place_order(user_id: int, items: list, shipping_address: str, payment_status: str = "paid"):
    """
    Places an order for tyres and/or accessories.
    
    CRITICAL RULES:
    1. Do not allow ordering unavailable stock.
    2. Check each item: exists, active, stock_quantity >= requested quantity.
    3. If any item is unavailable, reject the ENTIRE order immediately with descriptive error.
    4. Atomic stock reduction upon confirmation:
       - UPDATE tyres / accessories SET stock_quantity = stock_quantity - requested_quantity
    5. Maintain proper database relationships with accessory_orders and accessory_order_items.
    """
    if not user_id:
        return False, None, None, "User identification is required."

    user = query_db("SELECT id, name FROM users WHERE id = ?", (user_id,), one=True)
    if not user:
        return False, None, None, "User not found."

    if not shipping_address or not shipping_address.strip():
        return False, None, None, "Shipping address is required to place an order."
    shipping_address = shipping_address.strip()

    if not items or not isinstance(items, list):
        return False, None, None, "Order must contain at least one item."

    # Validate each item and check stock availability
    validated_items = []
    total_amount = 0.0

    for item in items:
        item_type = item.get("type", "").lower().strip()
        item_id = item.get("id")
        try:
            qty = int(item.get("quantity", 1))
        except (ValueError, TypeError):
            return False, None, None, "Item quantity must be a positive integer."

        if qty <= 0:
            return False, None, None, "Item quantity must be at least 1."

        if item_type == "accessory":
            acc = query_db("SELECT * FROM accessories WHERE id = ?", (item_id,), one=True)
            if not acc:
                return False, None, None, f"Accessory item #{item_id} not found."
            if acc["is_active"] != 1:
                return False, None, None, f"Accessory '{acc['name']}' is currently unavailable."
            if acc["stock_quantity"] < qty:
                return False, None, None, (
                    f"Insufficient stock for accessory '{acc['name']}'. "
                    f"Available: {acc['stock_quantity']}, Requested: {qty}."
                )
            unit_price = float(acc["price"])
            subtotal = round(unit_price * qty, 2)
            total_amount += subtotal
            validated_items.append({
                "type": "accessory",
                "accessory_id": acc["id"],
                "tyre_id": None,
                "name": acc["name"],
                "unit_price": unit_price,
                "quantity": qty,
                "subtotal": subtotal
            })

        elif item_type == "tyre":
            tyre = query_db("SELECT * FROM tyres WHERE id = ?", (item_id,), one=True)
            if not tyre:
                return False, None, None, f"Tyre item #{item_id} not found."
            if tyre["is_active"] != 1:
                return False, None, None, f"Tyre '{tyre['brand']} {tyre['model']}' is currently unavailable."
            if tyre["stock_quantity"] < qty:
                return False, None, None, (
                    f"Insufficient stock for tyre '{tyre['brand']} {tyre['model']} ({tyre['size']})'. "
                    f"Available: {tyre['stock_quantity']}, Requested: {qty}."
                )
            unit_price = float(tyre["price"])
            subtotal = round(unit_price * qty, 2)
            total_amount += subtotal
            validated_items.append({
                "type": "tyre",
                "accessory_id": None,
                "tyre_id": tyre["id"],
                "name": f"{tyre['brand']} {tyre['model']} ({tyre['size']})",
                "unit_price": unit_price,
                "quantity": qty,
                "subtotal": subtotal
            })

        else:
            return False, None, None, f"Invalid item type: '{item_type}'. Must be 'accessory' or 'tyre'."

    total_amount = round(total_amount, 2)
    order_number = generate_order_number()

    if payment_status not in ALLOWED_PAYMENT_STATUSES:
        payment_status = "pending"

    invoice_number = f"INV-{order_number}"
    paid_at_val = datetime.now().isoformat() if payment_status == "paid" else None
    method_val = "card" if payment_status == "paid" else None
    txn_val = f"TXN-{order_number}" if payment_status == "paid" else None

    # Atomic insertion and stock deduction
    order_cur = execute_db(
        """INSERT INTO accessory_orders 
           (order_number, user_id, total_amount, shipping_address, order_status, payment_status, 
            invoice_number, payment_method, payment_transaction_id, paid_at)
           VALUES (?, ?, ?, ?, 'placed', ?, ?, ?, ?, ?)""",
        (order_number, user_id, total_amount, shipping_address, payment_status,
         invoice_number, method_val, txn_val, paid_at_val)
    )
    order_id = order_cur.lastrowid

    # Insert order line items and update inventory stock
    for vitm in validated_items:
        execute_db(
            """INSERT INTO accessory_order_items 
               (order_id, accessory_id, tyre_id, item_type, quantity, unit_price, subtotal)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (order_id, vitm["accessory_id"], vitm["tyre_id"], vitm["type"],
             vitm["quantity"], vitm["unit_price"], vitm["subtotal"])
        )

        # Update stock after confirmed order
        if vitm["type"] == "accessory":
            execute_db(
                "UPDATE accessories SET stock_quantity = stock_quantity - ? WHERE id = ?",
                (vitm["quantity"], vitm["accessory_id"])
            )
        elif vitm["type"] == "tyre":
            execute_db(
                "UPDATE tyres SET stock_quantity = stock_quantity - ? WHERE id = ?",
                (vitm["quantity"], vitm["tyre_id"])
            )

    # Dispatch notification to customer
    create_notification(
        user_id=user_id,
        title="Order Placed Successfully",
        message=f"Order #{order_number} for ${total_amount:.2f} has been placed and confirmed.",
        notification_type="payment"
    )

    return True, order_id, order_number, f"Order #{order_number} placed successfully!"

def get_user_orders(user_id: int):
    """
    Fetch order history for a customer with item summaries and status.
    """
    sql = """
        SELECT o.*,
               (SELECT COUNT(*) FROM accessory_order_items WHERE order_id = o.id) AS total_items,
               (SELECT SUM(quantity) FROM accessory_order_items WHERE order_id = o.id) AS total_units
        FROM accessory_orders o
        WHERE o.user_id = ?
        ORDER BY o.id DESC
    """
    rows = query_db(sql, (user_id,))
    return [dict(r) for r in rows]

def get_order_details(order_id: int, user_id: int = None):
    """
    Fetch comprehensive order details with customer profile and itemized products.
    """
    sql = """
        SELECT o.*, u.name AS customer_name, u.email AS customer_email, u.phone AS customer_phone
        FROM accessory_orders o
        JOIN users u ON o.user_id = u.id
        WHERE o.id = ?
    """
    params = [order_id]
    if user_id is not None:
        sql += " AND o.user_id = ?"
        params.append(user_id)

    order_row = query_db(sql, params, one=True)
    if not order_row:
        return None

    order = dict(order_row)

    # Fetch items with joins to accessories and tyres
    items_sql = """
        SELECT oi.*,
               COALESCE(a.name, t.brand || ' ' || t.model) AS product_name,
               COALESCE(a.category, t.vehicle_type || ' Tyre') AS product_category,
               COALESCE(a.description, t.size || ' - ' || t.tyre_type || ' (' || t.season || ')') AS product_details
        FROM accessory_order_items oi
        LEFT JOIN accessories a ON oi.accessory_id = a.id
        LEFT JOIN tyres t ON oi.tyre_id = t.id
        WHERE oi.order_id = ?
        ORDER BY oi.id ASC
    """
    items = query_db(items_sql, (order_id,))
    order["items"] = [dict(it) for it in items]
    order["line_items"] = order["items"]

    return order

def get_all_orders(search_query: str = None, status_filter: str = None):
    """
    Fetch all platform orders for workshop/management view.
    """
    sql = """
        SELECT o.*, u.name AS customer_name, u.email AS customer_email, u.phone AS customer_phone,
               (SELECT COUNT(*) FROM accessory_order_items WHERE order_id = o.id) AS total_items,
               (SELECT SUM(quantity) FROM accessory_order_items WHERE order_id = o.id) AS total_units
        FROM accessory_orders o
        JOIN users u ON o.user_id = u.id
        WHERE 1=1
    """
    params = []

    if status_filter and status_filter.strip():
        sql += " AND o.order_status = ?"
        params.append(status_filter.strip())

    if search_query and search_query.strip():
        term = f"%{search_query.strip()}%"
        sql += " AND (o.order_number LIKE ? OR u.name LIKE ? OR u.email LIKE ? OR o.shipping_address LIKE ?)"
        params.extend([term, term, term, term])

    sql += " ORDER BY o.id DESC"
    rows = query_db(sql, params)
    return [dict(r) for r in rows]

def update_order_status(order_id: int, new_status: str):
    """
    Updates order fulfillment status ('processing', 'shipped', 'delivered', 'cancelled').
    If status transitions to 'cancelled', automatically restocks items!
    """
    order = get_order_details(order_id)
    if not order:
        return False, "Order not found."

    new_status = new_status.lower().strip()
    if new_status not in ALLOWED_ORDER_STATUSES:
        return False, f"Invalid order status. Allowed: {', '.join(ALLOWED_ORDER_STATUSES)}"

    current_status = order["order_status"]
    if current_status == new_status:
        return True, f"Order status is already '{new_status}'."

    # If cancelling, restock inventory
    if new_status == "cancelled" and current_status != "cancelled":
        for itm in order["items"]:
            qty = itm["quantity"]
            if itm["item_type"] == "accessory" and itm["accessory_id"]:
                execute_db("UPDATE accessories SET stock_quantity = stock_quantity + ? WHERE id = ?", (qty, itm["accessory_id"]))
            elif itm["item_type"] == "tyre" and itm["tyre_id"]:
                execute_db("UPDATE tyres SET stock_quantity = stock_quantity + ? WHERE id = ?", (qty, itm["tyre_id"]))

    execute_db("UPDATE accessory_orders SET order_status = ? WHERE id = ?", (new_status, order_id))

    # Send notification
    status_label = new_status.capitalize()
    create_notification(
        user_id=order["user_id"],
        title="Order Status Updated",
        message=f"Your order #{order['order_number']} status has been updated to '{status_label}'.",
        notification_type="system"
    )

    return True, f"Order #{order['order_number']} status updated to '{status_label}'."

def cancel_customer_order(order_id: int, user_id: int, reason: str = "Cancelled by customer"):
    """
    Allows customer to cancel an order if it is still in 'placed' status.
    Automatically restocks inventory.
    """
    order = get_order_details(order_id, user_id=user_id)
    if not order:
        return False, "Order not found or unauthorized access."

    if order["order_status"] != "placed":
        return False, f"Cannot cancel order in '{order['order_status']}' status. Only newly placed orders can be cancelled."

    # Restock inventory
    for itm in order["items"]:
        qty = itm["quantity"]
        if itm["item_type"] == "accessory" and itm["accessory_id"]:
            execute_db("UPDATE accessories SET stock_quantity = stock_quantity + ? WHERE id = ?", (qty, itm["accessory_id"]))
        elif itm["item_type"] == "tyre" and itm["tyre_id"]:
            execute_db("UPDATE tyres SET stock_quantity = stock_quantity + ? WHERE id = ?", (qty, itm["tyre_id"]))

    execute_db("UPDATE accessory_orders SET order_status = 'cancelled' WHERE id = ?", (order_id,))

    create_notification(
        user_id=user_id,
        title="Order Cancelled",
        message=f"Your order #{order['order_number']} has been cancelled and items restocked.",
        notification_type="system"
    )

    return True, f"Order #{order['order_number']} has been cancelled successfully."

def get_order_invoice_details(order_id: int, user_id: int = None):
    """
    Fetch comprehensive invoice details for an order (accessory/tyre).
    Strictly scoped to user_id if provided.
    """
    order = get_order_details(order_id, user_id=user_id)
    if not order:
        return None

    invoice_number = order.get("invoice_number")
    if not invoice_number:
        invoice_number = f"INV-{order['order_number']}"
        execute_db("UPDATE accessory_orders SET invoice_number = ? WHERE id = ?", (invoice_number, order_id))
        order["invoice_number"] = invoice_number

    order["subtotal"] = round(order["total_amount"], 2)
    order["tax_amount"] = 0.0
    order["grand_total"] = round(order["total_amount"], 2)
    order["balance_due"] = 0.0 if order["payment_status"] == "paid" else round(order["total_amount"], 2)
    order["paid_amount"] = round(order["total_amount"], 2) if order["payment_status"] == "paid" else 0.0

    return order

def record_order_payment(order_id: int, user_id: int, amount: float = None,
                         payment_method: str = "card", transaction_id: str = None,
                         payment_status: str = "paid"):
    """
    Records customer payment for an accessory/tyre order.
    Prevents duplicate payments: rejects payment if order is already paid.
    """
    order = query_db("SELECT * FROM accessory_orders WHERE id = ? AND user_id = ?", (order_id, user_id), one=True)
    if not order:
        return False, None, "Order not found or unauthorized access."

    if order["payment_status"] == "paid":
        return False, None, f"Order #{order['order_number']} has already been paid. Duplicate payment is not allowed."

    method = (payment_method or "card").lower().strip()
    from services.invoice_service import ALLOWED_PAYMENT_METHODS
    if method not in ALLOWED_PAYMENT_METHODS:
        return False, None, f"Invalid payment method: {payment_method}. Allowed: {', '.join(ALLOWED_PAYMENT_METHODS)}."

    pay_status = (payment_status or "paid").lower().strip()
    if pay_status in ("failed", "cancelled", "cancel"):
        return False, None, "Payment was cancelled or failed. Your order status remains pending and you can retry at any time."

    pay_amount = float(amount) if amount is not None else float(order["total_amount"])
    if pay_amount <= 0:
        return False, None, "Payment amount must be greater than zero."

    txn_id = transaction_id.strip() if transaction_id and transaction_id.strip() else f"TXN-ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    inv_num = order["invoice_number"] or f"INV-{order['order_number']}"

    execute_db(
        """UPDATE accessory_orders 
           SET payment_status = 'paid', payment_method = ?, payment_transaction_id = ?, 
               paid_at = CURRENT_TIMESTAMP, invoice_number = ?
           WHERE id = ?""",
        (method, txn_id, inv_num, order_id)
    )

    method_name = method.replace("_", " ").title()
    create_notification(
        user_id=user_id,
        title="Payment Successful",
        message=f"Payment of ₹{pay_amount:.2f} via {method_name} recorded for Order #{order['order_number']} (Invoice #{inv_num}).",
        notification_type="payment"
    )

    return True, txn_id, f"Payment of ₹{pay_amount:.2f} via {method_name} was successful! Invoice marked as PAID."
