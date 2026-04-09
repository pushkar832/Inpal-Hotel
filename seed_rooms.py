import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'inpal_hotel.db')

rooms = []
# Floor 1: 101-110 (Standard)
for i in range(1, 11):
    rooms.append((f"1{str(i).zfill(2)}", 1, 'Standard', 'Vacant', 50.0))
# Floor 2: 201-210 (Deluxe)
for i in range(1, 11):
    rooms.append((f"2{str(i).zfill(2)}", 2, 'Deluxe', 'Vacant', 80.0))
# Floor 3: 301-310 (Superior)
for i in range(1, 11):
    rooms.append((f"3{str(i).zfill(2)}", 3, 'Superior', 'Vacant', 120.0))
# Floor 4: 401-410 (Junior Suite)
for i in range(1, 11):
    rooms.append((f"4{str(i).zfill(2)}", 4, 'Junior Suite', 'Vacant', 220.0))
# Floor 5: 501-510 (Presidential)
for i in range(1, 11):
    rooms.append((f"5{str(i).zfill(2)}", 5, 'Presidential', 'Vacant', 450.0))

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute("PRAGMA foreign_keys = ON")

# create rooms table if missing (schema.sql should handle this normally)
cur.execute("""
CREATE TABLE IF NOT EXISTS rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_number TEXT UNIQUE NOT NULL,
    floor INTEGER,
    category TEXT,
    status TEXT DEFAULT 'Vacant',
    rate_per_night REAL DEFAULT 0
)
""")
conn.commit()

inserted = 0
for r in rooms:
    try:
        cur.execute("INSERT OR IGNORE INTO rooms (room_number,floor,category,status,rate_per_night) VALUES (?,?,?,?,?)", r)
        if cur.rowcount:
            inserted += 1
    except Exception as e:
        print('Error inserting', r, e)

conn.commit()
print(f"Seeded rooms. Inserted: {inserted}. Total rooms now:")
cur.execute("SELECT COUNT(*) FROM rooms")
print(cur.fetchone()[0])
conn.close()
# Edited on 2026-04-09: minor non-functional change.
