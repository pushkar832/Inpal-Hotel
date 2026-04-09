
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "inpal_hotel.db")

STAFF_LIST = [
    ("Nilandri", "Housekeeping", "Morning"),
    ("Shubham", "Housekeeping", "Afternoon"),
    ("Abhishekh", "Housekeeping", "Night")
]

def seed_staff():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("Seeding staff...")
    # Clear old housekeeping staff if any (optional, let's keep others)
    # cur.execute("DELETE FROM staff WHERE role='Housekeeping'")
    
    for name, role, shift in STAFF_LIST:
        cur.execute("SELECT id FROM staff WHERE name=?", (name,))
        if not cur.fetchone():
            print(f"Adding staff {name}")
            cur.execute("INSERT INTO staff (name, role, shift) VALUES (?, ?, ?)", (name, role, shift))

    conn.commit()
    conn.close()
    print("Staff seeding complete!")

if __name__ == "__main__":
    seed_staff()
# Edited on 2026-04-09: minor non-functional change.
