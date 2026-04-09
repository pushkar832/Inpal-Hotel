import sqlite3, os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'inpal_hotel.db')
SCHEMA = os.path.join(BASE_DIR, 'schema.sql')
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
con = sqlite3.connect(DB_PATH)
con.execute('PRAGMA foreign_keys = OFF')
with open(SCHEMA,'r') as f:
    sql = f.read()

statements = [s+';' for s in sql.split(';') if s.strip()]
print('Statements count:', len(statements))
for i,stmt in enumerate(statements[:50],1):
    try:
        con.executescript(stmt)
    except Exception as e:
        print('Error at statement #', i)
        print(stmt[:400])
        print('Exception:', e)
        break
else:
    print('All statements applied in loop')
con.commit()
con.close()
print('Done')
# Edited on 2026-04-09: minor non-functional change.
