import sqlite3
import os
from datetime import date, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'inpal_hotel.db')

# Pricing per floor requested by user
PRICES = {1:2000, 2:8000, 3:20000, 4:100000, 5:500000}

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute('PRAGMA foreign_keys = ON')

# Update room rates according to floor mapping
cur.execute('SELECT id,room_number,floor FROM rooms')
rooms = cur.fetchall()
for r in rooms:
    rid, rn, floor = r
    price = PRICES.get(floor, 2000)
    cur.execute('UPDATE rooms SET rate_per_night=? WHERE id=?', (price, rid))

conn.commit()
print('Updated room rates for', len(rooms), 'rooms')

# Seed revenue_entries for past 12 months using simple occupancy model
from calendar import monthrange
import math

cur.execute('DELETE FROM revenue_entries')
conn.commit()

today = date.today()
start_month = (today.replace(day=1) - timedelta(days=365)).replace(day=1)

months = []
m = start_month
for i in range(12):
    months.append(m)
    # advance one month
    if m.month == 12:
        m = m.replace(year=m.year+1, month=1)
    else:
        m = m.replace(month=m.month+1)

# occupancy assumption: 40% average occupancy
occupancy = 0.4

for mo in months:
    year_month = mo.strftime('%Y-%m')
    total_room_revenue = 0
    # sum revenue for each room: rate_per_night * days_in_month * occupancy
    for r in rooms:
        rid, rn, floor = r
        price = PRICES.get(floor, 2000)
        days = monthrange(mo.year, mo.month)[1]
        rev = price * days * occupancy
        total_room_revenue += rev
    # add F&B as 15% of room revenue
    fb = total_room_revenue * 0.15
    # add other revenue 5%
    other = total_room_revenue * 0.05
    # insert aggregated entries
    cur.execute('INSERT INTO revenue_entries (source, amount, entry_date, notes) VALUES (?,?,?,?)',
                ('Room Bookings', round(total_room_revenue,2), mo.replace(day=15).isoformat(), f'Revenue for {year_month}'))
    cur.execute('INSERT INTO revenue_entries (source, amount, entry_date, notes) VALUES (?,?,?,?)',
                ('F&B', round(fb,2), mo.replace(day=16).isoformat(), f'F&B for {year_month}'))
    cur.execute('INSERT INTO revenue_entries (source, amount, entry_date, notes) VALUES (?,?,?,?)',
                ('Other', round(other,2), mo.replace(day=17).isoformat(), f'Other for {year_month}'))

conn.commit()
print('Seeded revenue entries for 12 months')
conn.close()
# Edited on 2026-04-09: minor non-functional change.
