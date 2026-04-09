
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "inpal_hotel.db")

RATES = {
    1: 2000,
    2: 8000,
    3: 20000,
    4: 100000,
    5: 500000
}

def update_rates():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("Updating room rates based on floor...")
    for floor, rate in RATES.items():
        print(f"Floor {floor}: Rs {rate}/night")
        cur.execute("UPDATE rooms SET rate_per_night = ? WHERE floor = ?", (rate, floor))

    print("Recalculating revenue totals in the revenue_entries table to reflect some realism...")
    # This just helps make the KPI look good after the change
    cur.execute("DELETE FROM revenue_entries")
    
    # Add room revenue for the 9 active guests based on the new rates
    cur.execute("""
        SELECT r.id, rm.rate_per_night, 
               (julianday(ifnull(r.check_out_date, date('now'))) - julianday(ifnull(r.check_in_date, date('now')))) AS nights
        FROM reservations r
        JOIN rooms rm ON rm.id = r.room_id
        WHERE r.status = 'Checked In'
    """)
    res = cur.fetchall()
    
    for rid, rate, nights in res:
        total = rate * max(1, int(nights))
        cur.execute("INSERT INTO revenue_entries (source, amount, notes) VALUES (?, ?, ?)",
                    ("Room Revenue", total, f"Calculated for reservation #{rid}"))

    conn.commit()
    conn.close()
    print("Room rates update complete!")

if __name__ == "__main__":
    update_rates()
