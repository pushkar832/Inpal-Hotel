import sqlite3
import os
import random
from datetime import date, timedelta, datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'inpal_hotel.db')
conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute('PRAGMA foreign_keys = ON')

# Parameters
NUM_GUESTS = 300
OCCUPANCY = 0.42  # target average occupancy
MAX_NIGHTS = 7
START_DATE = (date.today() - timedelta(days=365)).replace(day=1)
END_DATE = date.today()

random.seed(42)

# Load rooms
cur.execute('SELECT id, room_number, floor, rate_per_night FROM rooms')
rooms = cur.fetchall()
room_map = {r[0]: {'room_number': r[1], 'floor': r[2], 'rate': r[3], 'bookings': []} for r in rooms}
room_ids = list(room_map.keys())
NUM_ROOMS = len(room_ids)

print('Rooms:', NUM_ROOMS)

# Helper to check free
def is_room_free(room_id, start, end):
    for s,e in room_map[room_id]['bookings']:
        if not (end <= s or start >= e):
            return False
    return True

# Create guests
print('Creating guests...')
for i in range(1, NUM_GUESTS+1):
    name = f'Guest {i}'
    email = f'guest{i}@example.com'
    phone = f'{random.randint(6000000000,9999999999)}'
    try:
        cur.execute('INSERT INTO guests (name,email,phone) VALUES (?,?,?)', (name,email,phone))
    except Exception:
        pass
conn.commit()
cur.execute('SELECT id FROM guests ORDER BY id')
guests = [r[0] for r in cur.fetchall()]
print('Guests in DB:', len(guests))

guest_idx = 0

def next_guest():
    global guest_idx
    g = guests[guest_idx % len(guests)]
    guest_idx += 1
    return g

# Iterate dates and create reservations trying to reach daily occupancy
print('Seeding reservations...')
current = START_DATE
reservations_created = 0
invoices_created = 0
room_service_created = 0

while current < END_DATE:
    # desired occupied rooms that day
    desired = int(round(NUM_ROOMS * OCCUPANCY))
    # attempt to create reservations starting on this date until desired occupancy reached
    attempts = 0
    created_today = 0
    tries_limit = NUM_ROOMS * 2
    while created_today < desired and attempts < tries_limit:
        attempts += 1
        room_id = random.choice(room_ids)
        # choose length
        nights = random.randint(1, MAX_NIGHTS)
        start = current
        end = start + timedelta(days=nights)
        # only create reservations that end after start and within end range
        if not is_room_free(room_id, start, end):
            continue
        # create reservation
        guest_id = next_guest()
        status = 'Confirmed'
        if end <= END_DATE and end <= date.today():
            status = 'Checked Out'
        elif start <= date.today() < end:
            status = 'Checked In'
        # dates stored as ISO strings
        try:
            cur.execute('''INSERT INTO reservations (guest_id,room_id,check_in_date,check_out_date,adults,children,status,payment_status)
                        VALUES (?,?,?,?,?,?,?,?)''', (guest_id, room_id, start.isoformat(), end.isoformat(), 1, 0, status, 'Paid' if status=='Checked Out' else 'Pending'))
            rid = cur.lastrowid
            reservations_created += 1
            # record booking on room
            room_map[room_id]['bookings'].append((start, end))
            created_today += 1
            # if checked out, create invoice
            if status == 'Checked Out':
                # calculate room charges
                nights_count = max((end - start).days, 1)
                rate = room_map[room_id]['rate']
                room_charges = rate * nights_count
                fb_charges = 0
                cur.execute('INSERT INTO invoices (reservation_id,room_charges,fb_charges) VALUES (?,?,?)', (rid, room_charges, fb_charges))
                invoices_created += 1
            # occasionally add room service
            if random.random() < 0.12:
                cur.execute('INSERT INTO room_service_orders (reservation_id,item,quantity,amount,status) VALUES (?,?,?,?,?)', (rid, 'Snack', 1, random.choice([50,100,200,500]), 'Delivered'))
                room_service_created += 1
        except Exception as e:
            # skip on constraint errors
            #print('reserve error', e)
            continue
    current += timedelta(days=1)

conn.commit()
print('Reservations created:', reservations_created)
print('Invoices created:', invoices_created)
print('Room service orders:', room_service_created)

# Update room statuses: if any active (covering today) mark Occupied; else Vacant unless Maintenance by earlier actions
print('Updating room statuses...')
for rid,info in room_map.items():
    occupied = False
    for s,e in info['bookings']:
        if s <= date.today() < e:
            occupied = True
            break
    status = 'Occupied' if occupied else 'Vacant'
    cur.execute('UPDATE rooms SET status=? WHERE id=?', (status, rid))
conn.commit()

# Summary checks
cur.execute('SELECT COUNT(*) FROM reservations')
print('Total reservations in DB:', cur.fetchone()[0])
cur.execute('SELECT COUNT(*) FROM invoices')
print('Total invoices in DB:', cur.fetchone()[0])
cur.execute('SELECT COUNT(*) FROM room_service_orders')
print('Total room service orders in DB:', cur.fetchone()[0])

conn.close()
# Edited on 2026-04-09: minor non-functional change.
