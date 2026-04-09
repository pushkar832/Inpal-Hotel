
import sqlite3
import os
from datetime import datetime, date, timedelta
import random

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "inpal_hotel.db")

GUESTS_LIST = [
    "Pushkar", "Abhinav", "Aayush", "Inderjit", "Raahul", 
    "Aryan", "Sarvajit", "Yash", "Nishit"
]

def seed():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("Clearing existing data...")
    cur.execute("DELETE FROM reservations")
    cur.execute("DELETE FROM invoices")
    cur.execute("DELETE FROM room_service_orders")
    cur.execute("DELETE FROM transport_bookings")
    cur.execute("DELETE FROM feedback")
    cur.execute("DELETE FROM complaints")
    cur.execute("DELETE FROM guests")
    cur.execute("DELETE FROM revenue_entries")
    cur.execute("DELETE FROM expense_entries")
    cur.execute("DELETE FROM housekeeping_tasks")
    
    # Reset room status to Vacant
    cur.execute("UPDATE rooms SET status = 'Vacant'")

    print(f"Adding {len(GUESTS_LIST)} guests...")
    guest_ids = []
    for name in GUESTS_LIST:
        cur.execute("INSERT INTO guests (name, email, phone) VALUES (?, ?, ?)", 
                    (name, f"{name.lower()}@example.com", f"9{random.randint(100000000, 999999999)}"))
        guest_ids.append(cur.lastrowid)

    print("Assigning rooms from floor 1 to floor 5...")
    today = date.today()
    current_month = today.strftime("%Y-%m")
    
    # Get room IDs for the first 2 rooms on each floor
    rooms = {}
    for floor in range(1, 6):
        cur.execute("SELECT id, room_number FROM rooms WHERE floor = ? ORDER BY room_number LIMIT 2", (floor,))
        rooms[floor] = cur.fetchall()

    # Distribution based on 9 guests
    assignments = [
        (guest_ids[0], rooms[1][0]), # Pushkar -> 101
        (guest_ids[1], rooms[1][1]), # Abhinav -> 102
        (guest_ids[2], rooms[2][0]), # Aayush -> 201
        (guest_ids[3], rooms[2][1]), # Inderjit -> 202
        (guest_ids[4], rooms[3][0]), # Raahul -> 301
        (guest_ids[5], rooms[3][1]), # Aryan -> 302
        (guest_ids[6], rooms[4][0]), # Sarvajit -> 401
        (guest_ids[7], rooms[4][1]), # Yash -> 402
        (guest_ids[8], rooms[5][0]), # Nishit -> 501
    ]

    for gid, (rid, rnum) in assignments:
        ci = (today - timedelta(days=random.randint(0, 2))).isoformat()
        co = (today + timedelta(days=random.randint(1, 5))).isoformat()
        cur.execute("""
            INSERT INTO reservations (guest_id, room_id, check_in_date, check_out_date, status)
            VALUES (?, ?, ?, ?, 'Checked In')
        """, (gid, rid, ci, co))
        cur.execute("UPDATE rooms SET status = 'Occupied' WHERE id = ?", (rid,))
        
    print("Adding sample Revenue and Expense data for this month...")
    sources = ["Room Revenue", "F&B", "Laundry", "Transport", "Spa"]
    for i in range(12):
        d_off = random.randint(0, 25)
        dt = (today.replace(day=1) + timedelta(days=d_off)).isoformat()
        amt = random.randint(5000, 50000)
        cur.execute("INSERT INTO revenue_entries (source, amount, entry_date) VALUES (?, ?, ?)",
                    (random.choice(sources), amt, dt))

    categories = ["Salaries", "Utilities", "Supplies", "Maintenance", "Marketing"]
    for i in range(8):
        d_off = random.randint(0, 25)
        dt = (today.replace(day=1) + timedelta(days=d_off)).isoformat()
        amt = random.randint(2000, 15000)
        cur.execute("INSERT INTO expense_entries (category, amount, entry_date) VALUES (?, ?, ?)",
                    (random.choice(categories), amt, dt))

    print("Adding sample operational data (tasks, feedback)...")
    cur.execute("SELECT id FROM staff LIMIT 2")
    staff_ids = [r[0] for r in cur.fetchall()]
    if staff_ids:
        cur.execute("INSERT INTO housekeeping_tasks (room_id, task_type, assigned_to, priority, status) VALUES (?, ?, ?, ?, ?)",
                    (rooms[5][1][0], "Cleaning", staff_ids[0], "Urgent", "Pending"))
        cur.execute("INSERT INTO housekeeping_tasks (room_id, task_type, assigned_to, priority, status) VALUES (?, ?, ?, ?, ?)",
                    (rooms[1][0][0], "Linen Change", staff_ids[1], "Normal", "In Progress"))
        
    cur.execute("INSERT INTO feedback (guest_id, rating, comments) VALUES (?, ?, ?)",
                (guest_ids[0], 5, "Excellent stay! Loved the presidential suite."))
    cur.execute("INSERT INTO feedback (guest_id, rating, comments) VALUES (?, ?, ?)",
                (guest_ids[2], 4, "Very nice service."))

    conn.commit()
    conn.close()
    print("Seed complete with active sample data!")

if __name__ == "__main__":
    seed()
# Edited on 2026-04-09: minor non-functional change.
