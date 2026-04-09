import sqlite3
import pandas as pd
import os

DB_PATH = 'inpal_hotel.db'
excel_path = 'reservation_data.xlsx'

def backfill():
    if not os.path.exists(DB_PATH):
        print("DB not found")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    sql = """
        SELECT r.id, g.name AS guest_name, rm.room_number, rm.category,
               r.check_in_date, r.check_out_date, r.status, rm.rate_per_night,
               (julianday(r.check_out_date) - julianday(r.check_in_date)) AS nights
        FROM reservations r
        JOIN guests g ON g.id = r.guest_id
        JOIN rooms rm ON rm.id = r.room_id
    """
    rows = conn.execute(sql).fetchall()
    
    data = []
    headers = ["#", "Guest Name", "Room", "Type", "Check-In", "Check-Out", "Nights", "Amount", "Status"]
    
    for r in rows:
        nights = max(1, int(r["nights"] or 0))
        amount = nights * r["rate_per_night"]
        data.append({
            "#": f"RES-{str(r['id']).zfill(3)}",
            "Guest Name": r["guest_name"],
            "Room": r["room_number"],
            "Type": r["category"],
            "Check-In": r["check_in_date"],
            "Check-Out": r["check_out_date"],
            "Nights": nights,
            "Amount": f"₹{amount:,}",
            "Status": r["status"]
        })
    
    df = pd.DataFrame(data, columns=headers)
    df.to_excel(excel_path, index=False)
    print(f"Successfully backfilled {len(data)} reservations to {excel_path}")
    conn.close()

if __name__ == "__main__":
    backfill()
# Edited on 2026-04-09: minor non-functional change.
