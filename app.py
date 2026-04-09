"""
INPAL HOTEL MANAGEMENT SYSTEM — FLASK BACKEND
=============================================
Run:  python app.py
API served at http://localhost:5000/api/...
"""

import sqlite3
import os
from datetime import datetime, date, timedelta
from flask import Flask, jsonify, request, g, send_from_directory
from flask_cors import CORS
import pandas as pd

# ─────────────────────────────────────────────────────────
# APP SETUP
# ─────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)  # Allow requests from the frontend HTML file

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "inpal_hotel.db")


# ─────────────────────────────────────────────────────────
# DATABASE HELPERS
# ─────────────────────────────────────────────────────────
def get_db():
    """Return a per-request SQLite connection stored on Flask's 'g' object."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row          # rows behave like dicts
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, params=(), one=False, commit=False):
    """Convenience wrapper: run SQL and optionally commit."""
    db  = get_db()
    cur = db.execute(sql, params)
    if commit:
        db.commit()
        return cur.lastrowid
    rows = cur.fetchone() if one else cur.fetchall()
    return [dict(r) for r in rows] if not one else (dict(rows) if rows else None)


def init_db():
    """Initialise schema and seed data (idempotent)."""
    schema = os.path.join(BASE_DIR, "schema.sql")
    db = get_db()
    try:
        db.execute("PRAGMA foreign_keys = OFF")
        with open(schema, "r") as f:
            db.executescript(f.read())
        db.commit()
        db.execute("PRAGMA foreign_keys = ON")
        print("Database initialized successfully.")
    except Exception as e:
        print("init_db failed:", e)
        db.rollback()
        
        
def sync_to_excel(res_id):
    """Sync a specific reservation to reservation_data.xlsx."""
    excel_path = os.path.join(BASE_DIR, "reservation_data.xlsx")
    
    # Fetch full reservation details
    sql = """
        SELECT r.id, g.name AS guest_name, rm.room_number, rm.category,
               r.check_in_date, r.check_out_date, r.status, rm.rate_per_night,
               (julianday(r.check_out_date) - julianday(r.check_in_date)) AS nights
        FROM reservations r
        JOIN guests g ON g.id = r.guest_id
        JOIN rooms rm ON rm.id = r.room_id
        WHERE r.id = ?
    """
    row = query(sql, [res_id], one=True)
    if not row: return
    
    # Calculate nights and amount
    nights = max(1, int(row["nights"] or 0))
    amount = nights * row["rate_per_night"]
    
    new_row = {
        "#": f"RES-{str(row['id']).zfill(3)}",
        "Guest Name": row["guest_name"],
        "Room": row["room_number"],
        "Type": row["category"],
        "Check-In": row["check_in_date"],
        "Check-Out": row["check_out_date"],
        "Nights": nights,
        "Amount": f"₹{amount:,}",
        "Status": row["status"]
    }
    
    try:
        print(f"Syncing reservation {res_id} to Excel...")
        headers = ["#", "Guest Name", "Room", "Type", "Check-In", "Check-Out", "Nights", "Amount", "Status"]
        
        if os.path.exists(excel_path) and os.path.getsize(excel_path) > 0:
            try:
                df = pd.read_excel(excel_path)
                if df.empty:
                    df = pd.DataFrame(columns=headers)
            except Exception:
                df = pd.DataFrame(columns=headers)
                
            # Ensure columns match our headers if empty or different
            if not all(h in df.columns for h in ["#", "Guest Name"]):
                 df = pd.DataFrame(columns=headers)

            # Check if this ID already exists to avoid duplicates
            if new_row["#"] not in df["#"].values:
                df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            else:
                print(f"Reservation {new_row['#']} already in Excel.")
        else:
            df = pd.DataFrame([new_row], columns=headers)
            
        df.to_excel(excel_path, index=False)
        print(f"Successfully synced {new_row['#']} to Excel")
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Excel sync failed for {res_id}: {e}")


# ─────────────────────────────────────────────────────────
# UTILITIES
# ─────────────────────────────────────────────────────────
def ok(data=None, msg="Success", code=200):
    return jsonify({"status": "ok", "message": msg, "data": data if data is not None else {}}), code


def err(msg, code=400):
    return jsonify({"status": "error", "message": msg}), code


# ─────────────────────────────────────────────────────────
# ══════════════════  ROOMS  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/rooms", methods=["GET"])
def get_rooms():
    """List all rooms, optionally filter by status or category."""
    status   = request.args.get("status")
    category = request.args.get("category")
    room_num = request.args.get("room_number")

    sql, params = "SELECT * FROM rooms", []
    clauses = []
    if status:
        clauses.append("status = ?"); params.append(status)
    if category:
        clauses.append("category = ?"); params.append(category)
    if room_num:
        clauses.append("room_number = ?"); params.append(room_num)
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY room_number"
    return ok(query(sql, params))


@app.route("/api/rooms/<int:room_id>", methods=["GET"])
def get_room(room_id):
    row = query("SELECT * FROM rooms WHERE id=?", [room_id], one=True)
    if not row:
        return err("Room not found", 404)
    return ok(row)


@app.route("/api/rooms", methods=["POST"])
def create_room():
    d = request.json
    required = ["room_number", "floor", "category", "rate_per_night"]
    if not all(k in d for k in required):
        return err(f"Required fields: {required}")
    rid = query(
        "INSERT INTO rooms (room_number,floor,category,status,rate_per_night) VALUES(?,?,?,?,?)",
        [d["room_number"], d["floor"], d["category"],
         d.get("status", "Vacant"), d["rate_per_night"]], commit=True)
    return ok({"id": rid}, "Room created", 201)


@app.route("/api/rooms/<string:room_id_or_num>/status", methods=["PATCH"])
def update_room_status(room_id_or_num):
    """PATCH /api/rooms/101/status  body: {"status": "Maintenance"}"""
    status = request.json.get("status")
    valid  = ("Vacant", "Occupied", "Maintenance", "Reserved")
    if status not in valid:
        return err(f"Status must be one of {valid}")
    
    # Try as ID first, then as room_number
    try:
        rid = int(room_id_or_num)
        query("UPDATE rooms SET status=? WHERE id=?", [status, rid], commit=True)
    except ValueError:
        query("UPDATE rooms SET status=? WHERE room_number=?", [status, room_id_or_num], commit=True)
        
    return ok(msg=f"Room {room_id_or_num} status updated to {status}")


# ─────────────────────────────────────────────────────────
# ══════════════════  GUESTS  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/guests", methods=["GET"])
def get_guests():
    q = request.args.get("q", "")
    if q:
        like = f"%{q}%"
        rows = query(
            "SELECT * FROM guests WHERE name LIKE ? OR email LIKE ? OR phone LIKE ? ORDER BY name",
            [like, like, like])
    else:
        rows = query("SELECT * FROM guests ORDER BY name")
    return ok(rows)


@app.route("/api/guests/<int:guest_id>", methods=["GET"])
def get_guest(guest_id):
    row = query("SELECT * FROM guests WHERE id=?", [guest_id], one=True)
    if not row:
        return err("Guest not found", 404)
    return ok(row)


@app.route("/api/guests", methods=["POST"])
def create_guest():
    d = request.json
    if not d.get("name"):
        return err("'name' is required")
    gid = query(
        "INSERT INTO guests (name,email,phone,id_type,id_number,address) VALUES(?,?,?,?,?,?)",
        [d["name"], d.get("email"), d.get("phone"),
         d.get("id_type"), d.get("id_number"), d.get("address")], commit=True)
    return ok({"id": gid, "guest_id": gid}, "Guest registered", 201)


@app.route("/api/guests/<int:guest_id>", methods=["PUT"])
def update_guest(guest_id):
    d = request.json
    query(
        "UPDATE guests SET name=?,email=?,phone=?,id_type=?,id_number=?,address=? WHERE id=?",
        [d.get("name"), d.get("email"), d.get("phone"),
         d.get("id_type"), d.get("id_number"), d.get("address"), guest_id], commit=True)
    return ok(msg="Guest updated")


# ─────────────────────────────────────────────────────────
# ══════════════════  RESERVATIONS  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/reservations", methods=["GET"])
def get_reservations():
    status = request.args.get("status")
    sql = """
        SELECT r.*, g.name AS guest_name, g.phone, rm.room_number, rm.category,
               rm.rate_per_night,
               (julianday(ifnull(r.check_out_date, date('now'))) - julianday(ifnull(r.check_in_date, date('now')))) AS nights_count
        FROM reservations r
        JOIN guests g  ON g.id  = r.guest_id
        JOIN rooms  rm ON rm.id = r.room_id
    """
    params = []
    if status:
        sql += " WHERE r.status=?"
        params.append(status)
    sql += " ORDER BY r.check_in_date DESC"
    results = query(sql, params)
    for r in results:
        r["nights"] = max(1, int(r["nights_count"]))
        r["total_amount"] = r["nights"] * r["rate_per_night"]
    return ok(results)


@app.route("/api/reservations/<int:res_id>", methods=["GET"])
def get_reservation(res_id):
    sql = """
        SELECT r.*, g.name AS guest_name, g.email, g.phone,
               rm.room_number, rm.category, rm.rate_per_night
        FROM reservations r
        JOIN guests g  ON g.id  = r.guest_id
        JOIN rooms  rm ON rm.id = r.room_id
        WHERE r.id=?
    """
    row = query(sql, [res_id], one=True)
    if not row:
        return err("Reservation not found", 404)
    return ok(row)


@app.route("/api/reservations", methods=["POST"])
def create_reservation():
    """Create reservation and mark room as Reserved."""
    d = request.json
    # Handle both room_id or room_number
    room_id = d.get("room_id")
    if not room_id and d.get("room_number"):
        rm = query("SELECT id FROM rooms WHERE room_number=?", [str(d["room_number"])], one=True)
        if rm: room_id = rm["id"]

    if not room_id:
        return err("Room not found", 404)

    # Check-in and check-out dates (handle both check_in and check_in_date)
    ci = d.get("check_in_date") or d.get("check_in")
    co = d.get("check_out_date") or d.get("check_out")

    rid = query(
        """INSERT INTO reservations
           (guest_id,room_id,check_in_date,check_out_date,adults,children,status,payment_status,special_requests)
           VALUES(?,?,?,?,?,?,?,?,?)""",
        [d["guest_id"], room_id, ci, co,
         d.get("adults", 1), d.get("children", 0),
         "Confirmed", d.get("payment_status", "Pending"), d.get("special_requests")],
        commit=True)

    query("UPDATE rooms SET status='Reserved' WHERE id=?", [room_id], commit=True)
    
    # Sync to Excel in background or synchronously (simpler here)
    sync_to_excel(rid)
    
    return ok({"id": rid, "reservation_id": rid}, "Reservation created", 201)


@app.route("/api/reservations/<string:res_id_or_num>/checkin", methods=["POST"])
def check_in(res_id_or_num):
    """Check in by reservation_id OR room_number."""
    res_id = None
    try:
        res_id = int(res_id_or_num)
    except ValueError:
        # Try finding reservation by room number
        rm = query("SELECT id FROM rooms WHERE room_number=?", [res_id_or_num], one=True)
        if rm:
            r = query("SELECT id FROM reservations WHERE room_id=? AND status='Confirmed'", [rm["id"]], one=True)
            if r: res_id = r["id"]

    if not res_id:
        return err("No confirmed reservation found for this ID/Room", 404)

    res = query("SELECT * FROM reservations WHERE id=?", [res_id], one=True)
    if not res or res["status"] != "Confirmed":
        return err(f"Cannot check in — status is '{res.get('status','Unknown')}'")

    now = datetime.now().isoformat(timespec="seconds")
    query("UPDATE reservations SET status='Checked In', actual_check_in=? WHERE id=?",
          [now, res_id], commit=True)
    query("UPDATE rooms SET status='Occupied' WHERE id=?", [res["room_id"]], commit=True)
    return ok(msg="Guest checked in successfully")


@app.route("/api/reservations/<string:res_id_or_num>/checkout", methods=["POST"])
def check_out(res_id_or_num):
    """Check out by reservation_id OR room_number."""
    res_id = None
    try:
        res_id = int(res_id_or_num)
    except ValueError:
        # Try finding reservation by room number
        rm = query("SELECT id FROM rooms WHERE room_number=?", [res_id_or_num], one=True)
        if rm:
            r = query("SELECT id FROM reservations WHERE room_id=? AND status='Checked In'", [rm["id"]], one=True)
            if r: res_id = r["id"]

    if not res_id:
        return err("No active guest found in this room", 404)

    res = query("SELECT * FROM reservations WHERE id=?", [res_id], one=True)
    if not res or res["status"] != "Checked In":
        return err("Guest is not checked in")

    now = datetime.now().isoformat(timespec="seconds")

    # Calculate room charges
    room = query("SELECT * FROM rooms WHERE id=?", [res["room_id"]], one=True)
    ci   = date.fromisoformat(res["check_in_date"])
    co   = date.fromisoformat(res["check_out_date"])
    nights = max((co - ci).days, 1)
    room_charges = nights * room["rate_per_night"]

    # Sum any room-service orders
    orders = query(
        "SELECT COALESCE(SUM(amount),0) AS total FROM room_service_orders WHERE reservation_id=? AND status='Delivered'",
        [res_id], one=True)
    fb_charges = orders["total"] if orders else 0

    inv_id = query(
        "INSERT INTO invoices (reservation_id,room_charges,fb_charges) VALUES(?,?,?)",
        [res_id, room_charges, fb_charges], commit=True)

    query("UPDATE reservations SET status='Checked Out', actual_check_out=?, payment_status='Paid' WHERE id=?",
          [now, res_id], commit=True)
    query("UPDATE rooms SET status='Vacant' WHERE id=?", [res["room_id"]], commit=True)
    return ok({"invoice_id": inv_id, "room_charges": room_charges, "fb_charges": fb_charges},
              "Checkout complete, invoice generated")


@app.route("/api/reservations/<int:res_id>/cancel", methods=["POST"])
def cancel_reservation(res_id):
    res = query("SELECT * FROM reservations WHERE id=?", [res_id], one=True)
    if not res:
        return err("Reservation not found", 404)
    if res["status"] in ("Checked Out", "Cancelled"):
        return err(f"Already {res['status']}")
    query("UPDATE reservations SET status='Cancelled' WHERE id=?", [res_id], commit=True)
    query("UPDATE rooms SET status='Vacant' WHERE id=?", [res["room_id"]], commit=True)
    return ok(msg="Reservation cancelled")


@app.route("/api/reservations/<int:res_id>/transfer", methods=["POST"])
def transfer_reservation(res_id):
    d = request.json
    new_room_number = d.get("new_room")
    if not new_room_number:
        return err("new_room number required")

    res = query("SELECT * FROM reservations WHERE id=?", [res_id], one=True)
    if not res:
        return err("Reservation not found", 404)

    new_room = query("SELECT * FROM rooms WHERE room_number=?", [new_room_number], one=True)
    if not new_room:
        return err(f"Room {new_room_number} not found", 404)
    if new_room["status"] != "Vacant":
        return err(f"Room {new_room_number} is {new_room['status']}")

    # Update old room to Vacant
    query("UPDATE rooms SET status='Vacant' WHERE id=?", [res["room_id"]], commit=True)
    # Update reservation
    query("UPDATE reservations SET room_id=? WHERE id=?", [new_room["id"], res_id], commit=True)
    # Update new room to Occupied/Reserved
    status = "Occupied" if res["status"] == "Checked In" else "Reserved"
    query("UPDATE rooms SET status=? WHERE id=?", [status, new_room["id"]], commit=True)

    return ok(msg=f"Transferred to room {new_room_number}")


# ─────────────────────────────────────────────────────────
# ══════════════════  INVOICES  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/invoices/<int:inv_id>", methods=["GET"])
def get_invoice(inv_id):
    sql = """
        SELECT i.*,
               r.check_in_date, r.check_out_date, r.status AS res_status,
               g.name AS guest_name, g.phone, g.email,
               rm.room_number, rm.category
        FROM invoices i
        JOIN reservations r ON r.id = i.reservation_id
        JOIN guests g        ON g.id = r.guest_id
        JOIN rooms  rm       ON rm.id = r.room_id
        WHERE i.id=?
    """
    row = query(sql, [inv_id], one=True)
    if not row:
        return err("Invoice not found", 404)
    return ok(row)


@app.route("/api/invoices/reservation/<string:res_id_or_num>", methods=["GET"])
def get_invoice_by_reservation(res_id_or_num):
    res_id = None
    try:
        res_id = int(res_id_or_num)
    except ValueError:
        rm = query("SELECT id FROM rooms WHERE room_number=?", [res_id_or_num], one=True)
        if rm:
            r = query("SELECT id FROM reservations WHERE room_id=? AND status IN ('Checked In', 'Checked Out')", [rm["id"]], one=True)
            if r: res_id = r["id"]

    if not res_id:
        return err("No reservation found", 404)

    row = query("SELECT * FROM invoices WHERE reservation_id=?", [res_id], one=True)
    if not row:
        return err("No invoice for this reservation", 404)
    return ok(row)


# ─────────────────────────────────────────────────────────
# ══════════════════  HOUSEKEEPING  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/housekeeping", methods=["GET"])
def get_tasks():
    status = request.args.get("status")
    sql = """
        SELECT h.*, s.name AS assignee_name, rm.room_number
        FROM housekeeping_tasks h
        LEFT JOIN staff s  ON s.id  = h.assigned_to
        LEFT JOIN rooms rm ON rm.id = h.room_id
    """
    params = []
    if status:
        sql += " WHERE h.status=?"
        params.append(status)
    sql += " ORDER BY CASE h.priority WHEN 'Urgent' THEN 1 WHEN 'Normal' THEN 2 ELSE 3 END, h.created_at DESC"
    return ok(query(sql, params))


@app.route("/api/housekeeping", methods=["POST"])
def create_task():
    d = request.json
    # Map title to task_type if provided
    task_type = d.get("task_type") or d.get("title")
    if not task_type:
        return err("'task_type' or 'title' required")
        
    room_id = d.get("room_id")
    if not room_id and d.get("room_number"):
        rm = query("SELECT id FROM rooms WHERE room_number=?", [str(d["room_number"])], one=True)
        if rm: room_id = rm["id"]

    # Handle assignee name to staff ID if provided
    staff_id = d.get("assigned_to")
    if not staff_id and d.get("assignee"):
        s = query("SELECT id FROM staff WHERE name=?", [d["assignee"]], one=True)
        if s: staff_id = s["id"]

    tid = query(
        """INSERT INTO housekeeping_tasks
           (room_id,area,task_type,description,assigned_to,priority,status,due_by)
           VALUES(?,?,?,?,?,?,?,?)""",
        [room_id, d.get("area"), task_type, d.get("description"),
         staff_id, d.get("priority", "Normal"), "Pending", d.get("due_by")],
        commit=True)
    return ok({"id": tid}, "Task created", 201)


@app.route("/api/housekeeping/<int:task_id>/status", methods=["PATCH"])
def update_task_status(task_id):
    status = request.json.get("status")
    valid  = ("Pending", "In Progress", "Done")
    if status not in valid:
        return err(f"Status must be one of {valid}")
    completed_at = datetime.now().isoformat(timespec="seconds") if status == "Done" else None
    query("UPDATE housekeeping_tasks SET status=?, completed_at=? WHERE id=?",
          [status, completed_at, task_id], commit=True)

    # If task is "Done" and has a room, mark room as Vacant
    if status == "Done":
        task = query("SELECT room_id FROM housekeeping_tasks WHERE id=?", [task_id], one=True)
        if task and task["room_id"]:
            rm = query("SELECT status FROM rooms WHERE id=?", [task["room_id"]], one=True)
            if rm and rm["status"] == "Maintenance":
                query("UPDATE rooms SET status='Vacant' WHERE id=?", [task["room_id"]], commit=True)

    return ok(msg=f"Task {task_id} → {status}")


@app.route("/api/housekeeping/<int:task_id>/assign", methods=["PATCH"])
def assign_task(task_id):
    staff_id = request.json.get("staff_id")
    if not staff_id:
        return err("'staff_id' required")
    query("UPDATE housekeeping_tasks SET assigned_to=? WHERE id=?", [staff_id, task_id], commit=True)
    return ok(msg="Task assigned")


# ─────────────────────────────────────────────────────────
# ══════════════════  MAINTENANCE  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/maintenance", methods=["GET"])
def get_maintenance():
    sql = """
        SELECT m.*, rm.room_number,
               s1.name AS reported_by_name,
               s2.name AS assigned_to_name
        FROM maintenance_requests m
        LEFT JOIN rooms rm ON rm.id = m.room_id
        LEFT JOIN staff s1 ON s1.id = m.reported_by
        LEFT JOIN staff s2 ON s2.id = m.assigned_to
        ORDER BY CASE m.priority WHEN 'Urgent' THEN 1 WHEN 'Normal' THEN 2 ELSE 3 END, m.created_at DESC
    """
    return ok(query(sql))


@app.route("/api/maintenance", methods=["POST"])
def create_maintenance():
    d = request.json
    if not d.get("issue"):
        return err("'issue' is required")
    # Optionally mark room as Maintenance
    if d.get("room_id"):
        query("UPDATE rooms SET status='Maintenance' WHERE id=?", [d["room_id"]], commit=True)
    mid = query(
        """INSERT INTO maintenance_requests
           (room_id,area,issue,reported_by,assigned_to,priority)
           VALUES(?,?,?,?,?,?)""",
        [d.get("room_id"), d.get("area"), d["issue"],
         d.get("reported_by"), d.get("assigned_to"), d.get("priority","Normal")],
        commit=True)
    return ok({"id": mid}, "Maintenance request raised", 201)


@app.route("/api/maintenance/<int:mid>/resolve", methods=["PATCH"])
def resolve_maintenance(mid):
    now = datetime.now().isoformat(timespec="seconds")
    query("UPDATE maintenance_requests SET status='Resolved', resolved_at=? WHERE id=?",
          [now, mid], commit=True)
    return ok(msg="Maintenance request resolved")


# ─────────────────────────────────────────────────────────
# ══════════════════  REVENUE & EXPENSES  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/revenue", methods=["GET"])
def get_revenue():
    month = request.args.get("month")  # e.g. "2025-04"
    sql, params = "SELECT * FROM revenue_entries", []
    if month:
        sql += " WHERE strftime('%Y-%m', entry_date)=?"
        params.append(month)
    sql += " ORDER BY entry_date DESC"
    rows = query(sql, params)

    # Aggregate totals by source
    agg = query(
        "SELECT source, SUM(amount) AS total FROM revenue_entries"
        + (" WHERE strftime('%Y-%m', entry_date)=?" if month else "")
        + " GROUP BY source", params if month else [])

    return ok({"entries": rows, "by_source": agg})


@app.route("/api/revenue", methods=["POST"])
def add_revenue():
    d = request.json
    required = ["source", "amount"]
    if not all(k in d for k in required):
        return err(f"Required: {required}")
    rid = query(
        "INSERT INTO revenue_entries (source,amount,entry_date,notes) VALUES(?,?,?,?)",
        [d["source"], d["amount"], d.get("entry_date", date.today().isoformat()), d.get("notes")],
        commit=True)
    return ok({"id": rid}, "Revenue entry added", 201)


@app.route("/api/expenses", methods=["GET"])
def get_expenses():
    month = request.args.get("month")
    sql, params = "SELECT * FROM expense_entries", []
    if month:
        sql += " WHERE strftime('%Y-%m', entry_date)=?"
        params.append(month)
    sql += " ORDER BY entry_date DESC"
    rows = query(sql, params)
    agg  = query(
        "SELECT category, SUM(amount) AS total FROM expense_entries"
        + (" WHERE strftime('%Y-%m', entry_date)=?" if month else "")
        + " GROUP BY category", params if month else [])
    return ok({"entries": rows, "by_category": agg})


@app.route("/api/expenses", methods=["POST"])
def add_expense(): 
    d = request.json
    required = ["category", "amount"]
    if not all(k in d for k in required):
        return err(f"Required: {required}")
    eid = query(
        "INSERT INTO expense_entries (category,amount,entry_date,notes) VALUES(?,?,?,?)",
        [d["category"], d["amount"], d.get("entry_date", date.today().isoformat()), d.get("notes")],
        commit=True)
    return ok({"id": eid}, "Expense entry added", 201)


@app.route("/api/revenue/summary", methods=["GET"])
def get_revenue_summary():
    today = date.today()
    month_str = today.strftime("%Y-%m")
    
    rev_row = query("SELECT COALESCE(SUM(amount),0) AS total FROM revenue_entries WHERE strftime('%Y-%m',entry_date)=?", [month_str], one=True)
    gross_revenue = rev_row["total"]
    
    exp_row = query("SELECT COALESCE(SUM(amount),0) AS total FROM expense_entries WHERE strftime('%Y-%m',entry_date)=?", [month_str], one=True)
    total_expenses = exp_row["total"]
    
    tax_gst = round(gross_revenue * 0.18, 2)
    net_profit = round(gross_revenue - total_expenses - tax_gst, 2)
    profit_margin_pct = round((net_profit / gross_revenue * 100), 1) if gross_revenue else 0
    
    return ok({
        "month": month_str,
        "gross_revenue": gross_revenue,
        "total_expenses": total_expenses,
        "tax_gst": tax_gst,
        "net_profit": net_profit,
        "profit_margin_pct": profit_margin_pct
    })


# ─────────────────────────────────────────────────────────
# ══════════════════  KPI DASHBOARD  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/kpi", methods=["GET"])
def get_kpi():
    """Aggregate KPIs consumed by the dashboard."""
    # Rooms overview (current)
    total_rooms = query("SELECT COUNT(*) AS c FROM rooms", one=True)["c"]
    occupied_rooms = query("SELECT COUNT(*) AS c FROM rooms WHERE status='Occupied'", one=True)["c"]
    vacant_rooms = query("SELECT COUNT(*) AS c FROM rooms WHERE status='Vacant'", one=True)["c"]
    maintenance_rooms = query("SELECT COUNT(*) AS c FROM rooms WHERE status='Maintenance'", one=True)["c"]
    reserved_rooms = query("SELECT COUNT(*) AS c FROM rooms WHERE status='Reserved'", one=True)["c"]
    occupancy_rate = round((occupied_rooms / total_rooms * 100), 1) if total_rooms else 0

    # Time windows
    today = date.today()
    month_str = today.strftime("%Y-%m")
    # last 12 months window (year ago)
    from_date = (today.replace(day=1) - timedelta(days=365)).replace(day=1)
    year_start = from_date.strftime('%Y-%m-%d')
    year_end = today.strftime('%Y-%m-%d')

    # Finance: gross revenue / expenses from revenue_entries and expense_entries
    rev_row = query("SELECT COALESCE(SUM(amount),0) AS total FROM revenue_entries WHERE strftime('%Y-%m',entry_date)=?", [month_str], one=True)
    gross_revenue_month = rev_row["total"] if rev_row else 0
    exp_row = query("SELECT COALESCE(SUM(amount),0) AS total FROM expense_entries WHERE strftime('%Y-%m',entry_date)=?", [month_str], one=True)
    total_expense_month = exp_row["total"] if exp_row else 0

    # Yearly totals (last 12 months)
    rev_year = query("SELECT COALESCE(SUM(amount),0) AS total FROM revenue_entries WHERE entry_date >= ? AND entry_date <= ?", [year_start, year_end], one=True)
    gross_revenue_year = rev_year["total"] if rev_year else 0
    exp_year = query("SELECT COALESCE(SUM(amount),0) AS total FROM expense_entries WHERE entry_date >= ? AND entry_date <= ?", [year_start, year_end], one=True)
    total_expense_year = exp_year["total"] if exp_year else 0

    gst_month = round(gross_revenue_month * 0.18, 2)
    net_profit_month = round(gross_revenue_month - total_expense_month - gst_month, 2)
    profit_margin_month = round((net_profit_month / gross_revenue_month * 100), 1) if gross_revenue_month else 0

    # Room revenue, nights and ADR/RevPAR for the month using revenue_entries (which we updated)
    room_rev_row = query("SELECT COALESCE(SUM(amount),0) AS total FROM revenue_entries WHERE source='Room Revenue'", one=True)
    room_revenue_month = room_rev_row["total"]
    
    # Calculate nights sold this month
    nights_row = query("SELECT COALESCE(SUM(julianday(ifnull(check_out_date, date('now'))) - julianday(ifnull(check_in_date, date('now')))), 0) AS nights FROM reservations WHERE status IN ('Checked In', 'Confirmed')", one=True)
    room_nights_month = max(1, int(nights_row["nights"]))
    
    adr_month = round((room_revenue_month / room_nights_month), 2) if room_nights_month else 0
    # RevPAR = total room revenue / (total rooms * days in month)
    from calendar import monthrange
    days_in_month = monthrange(today.year, today.month)[1]
    revpar_month = round((room_revenue_month / (total_rooms * days_in_month)), 2) if total_rooms and days_in_month else 0

    # Yearly room nights sold and occupancy rate over the year
    year_nights_row = query("SELECT COALESCE(SUM(julianday(ifnull(check_out_date, date('now'))) - julianday(ifnull(check_in_date, date('now')))), 0) AS nights FROM reservations", one=True)
    room_nights_year = year_nights_row["nights"]
    days_year = 365
    avg_occupancy_year = round((room_nights_year / (total_rooms * days_year) * 100), 1) if total_rooms else 0

    # Operations
    active_reservations = query("SELECT COUNT(*) AS c FROM reservations WHERE status IN ('Confirmed','Checked In')", one=True)["c"]
    pending_tasks = query("SELECT COUNT(*) AS c FROM housekeeping_tasks WHERE status != 'Done'", one=True)["c"]
    open_complaints = query("SELECT COUNT(*) AS c FROM complaints WHERE status != 'Resolved'", one=True)["c"]
    avg_rating = query("SELECT ROUND(AVG(rating),1) AS avg FROM feedback", one=True)["avg"]

    return ok({
        "rooms": {
            "total": total_rooms,
            "occupied": occupied_rooms,
            "vacant": vacant_rooms,
            "maintenance": maintenance_rooms,
            "reserved": reserved_rooms,
            "occupancy_rate": occupancy_rate,
            "avg_occupancy_year": avg_occupancy_year
        },
        "finance": {
            "gross_revenue_month": gross_revenue_month,
            "total_expense_month": total_expense_month,
            "gst_month": gst_month,
            "net_profit_month": net_profit_month,
            "profit_margin_month": profit_margin_month,
            "room_revenue_month": room_revenue_month,
            "room_nights_month": room_nights_month,
            "adr_month": adr_month,
            "revpar_month": revpar_month,
            "gross_revenue_year": gross_revenue_year,
            "total_expense_year": total_expense_year,
            "month": month_str
        },
        "operations": {
            "active_reservations": active_reservations,
            "pending_tasks": pending_tasks,
            "open_complaints": open_complaints,
            "avg_guest_rating": avg_rating
        }
    })


# ─────────────────────────────────────────────────────────
# ══════════════════  STAFF  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/staff", methods=["GET"])
def get_staff():
    role = request.args.get("role")
    sql, params = "SELECT * FROM staff WHERE active=1", []
    if role:
        sql += " AND role=?"
        params.append(role)
    sql += " ORDER BY name"
    return ok(query(sql, params))


@app.route("/api/staff", methods=["POST"])
def create_staff():
    d = request.json
    if not d.get("name") or not d.get("role"):
        return err("'name' and 'role' are required")
    sid = query(
        "INSERT INTO staff (name,role,phone,shift) VALUES(?,?,?,?)",
        [d["name"], d["role"], d.get("phone"), d.get("shift","Morning")], commit=True)
    return ok({"id": sid}, "Staff added", 201)


# ─────────────────────────────────────────────────────────
# ══════════════════  FEEDBACK & COMPLAINTS  ══════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/feedback", methods=["GET"])
def get_feedback():
    rows = query("""
        SELECT f.*, g.name AS guest_name, r.check_in_date
        FROM feedback f
        LEFT JOIN guests g       ON g.id = f.guest_id
        LEFT JOIN reservations r ON r.id = f.reservation_id
        ORDER BY f.submitted_at DESC
    """)
    return ok(rows)


@app.route("/api/feedback", methods=["POST"])
def add_feedback():
    d = request.json
    fid = query(
        "INSERT INTO feedback (reservation_id,guest_id,rating,comments) VALUES(?,?,?,?)",
        [d.get("reservation_id"), d.get("guest_id"), d.get("rating"), d.get("comments")],
        commit=True)
    return ok({"id": fid}, "Feedback recorded", 201)


@app.route("/api/complaints", methods=["GET"])
def get_complaints():
    rows = query("""
        SELECT c.*, g.name AS guest_name
        FROM complaints c
        LEFT JOIN guests g ON g.id = c.guest_id
        ORDER BY CASE c.severity WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Normal' THEN 3 ELSE 4 END, c.created_at DESC
    """)
    return ok(rows)


@app.route("/api/complaints", methods=["POST"])
def add_complaint():
    d = request.json
    if not d.get("description"):
        return err("'description' is required")
    cid = query(
        "INSERT INTO complaints (guest_id,reservation_id,description,severity) VALUES(?,?,?,?)",
        [d.get("guest_id"), d.get("reservation_id"), d["description"], d.get("severity","Normal")],
        commit=True)
    return ok({"id": cid}, "Complaint raised", 201)


@app.route("/api/complaints/<int:cid>/resolve", methods=["PATCH"])
def resolve_complaint(cid):
    now = datetime.now().isoformat(timespec="seconds")
    query("UPDATE complaints SET status='Resolved', resolved_at=? WHERE id=?", [now, cid], commit=True)
    return ok(msg="Complaint resolved")


# ─────────────────────────────────────────────────────────
# ══════════════════  ROOM SERVICE  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/room-service", methods=["GET"])
def get_room_service():
    rows = query("""
        SELECT rs.*, rm.room_number, g.name AS guest_name
        FROM room_service_orders rs
        JOIN reservations r ON r.id = rs.reservation_id
        JOIN rooms  rm ON rm.id = r.room_id
        JOIN guests g  ON g.id  = r.guest_id
        ORDER BY rs.ordered_at DESC
    """)
    return ok(rows)


@app.route("/api/room-service", methods=["POST"])
def add_room_service():
    d = request.json
    required = ["reservation_id", "item", "amount"]
    if not all(k in d for k in required):
        return err(f"Required: {required}")
    oid = query(
        "INSERT INTO room_service_orders (reservation_id,item,quantity,amount) VALUES(?,?,?,?)",
        [d["reservation_id"], d["item"], d.get("quantity", 1), d["amount"]], commit=True)
    return ok({"id": oid}, "Room service order logged", 201)


@app.route("/api/room-service/<int:oid>/deliver", methods=["PATCH"])
def deliver_room_service(oid):
    now = datetime.now().isoformat(timespec="seconds")
    query("UPDATE room_service_orders SET status='Delivered', delivered_at=? WHERE id=?",
          [now, oid], commit=True)
    return ok(msg="Order marked delivered")


@app.route("/api/roomservice", methods=["POST"])
def legacy_add_room_service():
    """Alternative endpoint to match Inpal_connected.html"""
    d = request.json
    room_number = d.get("room_number")
    # Find active reservation for this room
    rm = query("SELECT id FROM rooms WHERE room_number=?", [room_number], one=True)
    if not rm: return err("Room not found")
    res = query("SELECT id FROM reservations WHERE room_id=? AND status='Checked In'", [rm["id"]], one=True)
    if not res: return err("No active guest in this room")
    
    oid = query("INSERT INTO room_service_orders (reservation_id, item, amount) VALUES(?,?,?)",
                [res["id"], d.get("items"), d.get("amount", 0)], commit=True)
    return ok({"id": oid}, "Room service order logged")


@app.route("/api/health", methods=["GET"])
def health():
    return ok(msg="Backend is alive")


# ─────────────────────────────────────────────────────────
# ══════════════════  TRANSPORT  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/transport", methods=["GET"])
def get_transport():
    return ok(query("""
        SELECT t.*, g.name AS guest_name, rm.room_number
        FROM transport_bookings t
        LEFT JOIN guests g       ON g.id = t.guest_id
        LEFT JOIN reservations r ON r.id = t.reservation_id
        LEFT JOIN rooms  rm      ON rm.id = r.room_id
        ORDER BY t.pickup_time DESC
    """))


@app.route("/api/transport", methods=["POST"])
def book_transport():
    d = request.json
    if not d.get("guest_id"):
        return err("'guest_id' is required")
    tid = query(
        "INSERT INTO transport_bookings (guest_id,reservation_id,transport_type,destination,pickup_time) VALUES(?,?,?,?,?)",
        [d["guest_id"], d.get("reservation_id"), d.get("transport_type","Cab"),
         d.get("destination"), d.get("pickup_time")], commit=True)
    return ok({"id": tid}, "Transport booked", 201)


# ─────────────────────────────────────────────────────────
# ══════════════════  ROOM TRANSFER  ══════════════════
# ─────────────────────────────────────────────────────────
@app.route("/api/reservations/<int:res_id>/transfer", methods=["PATCH"])
def transfer_room(res_id):
    """Move a checked-in guest to a new room."""
    new_room_id = request.json.get("new_room_id")
    if not new_room_id:
        return err("'new_room_id' required")

    res = query("SELECT * FROM reservations WHERE id=?", [res_id], one=True)
    if not res or res["status"] != "Checked In":
        return err("Reservation must be 'Checked In' to transfer")

    new_room = query("SELECT * FROM rooms WHERE id=?", [new_room_id], one=True)
    if not new_room or new_room["status"] != "Vacant":
        return err("Target room is not vacant")

    old_room_id = res["room_id"]
    query("UPDATE reservations SET room_id=? WHERE id=?", [new_room_id, res_id], commit=True)
    query("UPDATE rooms SET status='Vacant'   WHERE id=?", [old_room_id], commit=True)
    query("UPDATE rooms SET status='Occupied' WHERE id=?", [new_room_id], commit=True)
    return ok(msg=f"Guest transferred to room {new_room['room_number']}")


# Serve frontend file
@app.route('/', methods=["GET"])
def index():
    return send_from_directory(BASE_DIR, 'Inpal_connected.html')


# ─────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    with app.app_context():
        init_db()
    print("Inpal Hotel API running -> http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
# Edited on 2026-04-09: minor non-functional change.
