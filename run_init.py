from app import init_db, DB_PATH
from flask import Flask
import traceback

app = Flask(__name__)
with app.app_context():
    try:
        init_db()
        print('init_db completed')
    except Exception as e:
        print('init_db raised:')
        traceback.print_exc()
        print('DB exists:', DB_PATH)
