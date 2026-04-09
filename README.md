# Inpal Hotel Management System — Backend

## Project Structure
```
inpal_hotel/
├── app.py            ← Flask REST API (backend)
├── schema.sql        ← SQLite schema + seed data
├── requirements.txt  ← Python dependencies
├── Inpal.html        ← Frontend (API-connected)
└── inpal_hotel.db    ← Auto-created on first run
```

---

## Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the backend
```bash
python app.py
```
The API will be available at: **http://localhost:5000**

### 3. Open the frontend
Open `Inpal.html` in your browser directly (double-click or use a local server).

> The HTML file connects to `http://localhost:5000/api/...` automatically.

---

## API Endpoints

### Rooms
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/rooms` | List all rooms (filter: `?status=Vacant&category=Deluxe`) |
| POST | `/api/rooms` | Add a new room |
| GET | `/api/rooms/<id>` | Get single room |
| PATCH | `/api/rooms/<id>/status` | Update room status |

### Guests
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/guests` | List guests (search: `?q=name`) |
| POST | `/api/guests` | Register new guest |
| GET | `/api/guests/<id>` | Get guest detail |
| PUT | `/api/guests/<id>` | Update guest |

### Reservations
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/reservations` | List all reservations |
| POST | `/api/reservations` | Create reservation |
| GET | `/api/reservations/<id>` | Get reservation detail |
| PATCH | `/api/reservations/<id>/checkin` | Check in guest |
| PATCH | `/api/reservations/<id>/checkout` | Check out + generate invoice |
| PATCH | `/api/reservations/<id>/cancel` | Cancel reservation |
| PATCH | `/api/reservations/<id>/transfer` | Transfer to new room |

### Invoices
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/invoices/<id>` | Get invoice |
| GET | `/api/invoices/reservation/<res_id>` | Get invoice by reservation |

### Housekeeping
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/housekeeping` | List tasks (filter: `?status=Pending`) |
| POST | `/api/housekeeping` | Create task |
| PATCH | `/api/housekeeping/<id>/status` | Update task status |
| PATCH | `/api/housekeeping/<id>/assign` | Assign task to staff |

### Maintenance
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/maintenance` | List all requests |
| POST | `/api/maintenance` | Raise maintenance request |
| PATCH | `/api/maintenance/<id>/resolve` | Mark resolved |

### Revenue & Expenses
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/revenue` | Get revenue (filter: `?month=2025-04`) |
| POST | `/api/revenue` | Add revenue entry |
| GET | `/api/expenses` | Get expenses (filter: `?month=2025-04`) |
| POST | `/api/expenses` | Add expense entry |

### KPI Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/kpi` | Aggregated KPIs for dashboard |

### Others
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/api/staff` | Staff management |
| GET/POST | `/api/feedback` | Guest feedback |
| GET/POST | `/api/complaints` | Complaints |
| PATCH | `/api/complaints/<id>/resolve` | Resolve complaint |
| GET/POST | `/api/room-service` | Room service orders |
| PATCH | `/api/room-service/<id>/deliver` | Mark delivered |
| GET/POST | `/api/transport` | Transport bookings |

---

## Database
- **Engine:** SQLite (file: `inpal_hotel.db`)
- **Tables:** rooms, guests, reservations, invoices, staff, housekeeping_tasks, maintenance_requests, revenue_entries, expense_entries, feedback, complaints, room_service_orders, transport_bookings
- Schema + seed data are applied automatically on first run via `schema.sql`
