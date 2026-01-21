# Real-Time Employee Dashboard PoC

A lightweight proof-of-concept demonstrating real-time dashboard updates using PostgreSQL LISTEN/NOTIFY, FastAPI WebSockets, and vanilla JavaScript.

## 🎯 Overview

When a new employee record is inserted into PostgreSQL, the dashboard automatically updates **without page refresh** using:
- **PostgreSQL AFTER INSERT trigger** → sends JSON via `pg_notify()`
- **FastAPI backend** → listens to PostgreSQL notifications and broadcasts via WebSocket
- **Frontend** → receives WebSocket messages and updates the UI in real-time

## ✅ Verified Working

This PoC has been tested and verified working on macOS with:
- PostgreSQL 14.x
- Python 3.9.6
- Real-time updates with sub-second latency
- Multiple concurrent WebSocket connections
- Automatic reconnection on disconnect

## 📋 Prerequisites

- macOS (Apple Silicon or Intel)
- Python 3.8+
- PostgreSQL 14+ (we'll install this)

## 🚀 Setup Instructions

### 1. Install PostgreSQL

```bash
# Install PostgreSQL using Homebrew
brew install postgresql@14

# Start PostgreSQL service
brew services start postgresql@14

# Verify installation
psql --version
```

### 2. Initialize Database

```bash
# Create the employee table and trigger
psql postgres -f database/schema.sql
```

This will:
- Create the `employee` table
- Set up the AFTER INSERT trigger
- Configure LISTEN/NOTIFY on `employee_channel`
- Insert 3 sample employees

### 3. Set Up Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env if needed (default should work for local PostgreSQL)
# DATABASE_URL=postgresql://localhost/postgres
```

### 5. Start the Backend

```bash
# Make sure you're in the project root
cd /Users/sudhakarchigurupati/websoket-poc

# Activate virtual environment (if not already activated)
source venv/bin/activate

# Navigate to backend directory
cd backend

# Start FastAPI server
uvicorn main:app --reload
```

> **Note**: If you get "Address already in use" error, see the [Troubleshooting](#-troubleshooting) section below.

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
Connected to PostgreSQL for LISTEN
Listening on employee_channel...
```

### 6. Open the Dashboard

Open `frontend/index.html` in your web browser:

```bash
# From project root
open frontend/index.html
```

The dashboard will:
- Load existing employees from the database
- Connect to the WebSocket endpoint
- Show "Connected - Real-time updates active"

## 🧪 Testing Real-Time Updates

### Method 1: Using psql (Recommended)

Open a **new terminal window** (keep the backend running in the original terminal) and insert a new employee:

```bash
# Make sure to include the semicolon and closing quote!
psql postgres -c "INSERT INTO employee (empname, empsal) VALUES ('John Doe', 75000);"
```

**Important**: The command must be on a single line with properly closed quotes.

Watch the dashboard update **instantly** without refreshing!

### More Test Examples

```bash
# Insert another employee
psql postgres -c "INSERT INTO employee (empname, empsal) VALUES ('Jane Smith', 88000);"

# Insert with higher salary
psql postgres -c "INSERT INTO employee (empname, empsal) VALUES ('Michael Chen', 105000);"

# Insert entry-level employee
psql postgres -c "INSERT INTO employee (empname, empsal) VALUES ('Sarah Johnson', 62000);"
```

### Method 2: Using Multiple Browser Tabs

1. Open the dashboard in multiple browser tabs
2. Insert a new employee using the command above
3. All tabs will update simultaneously

### Method 3: Continuous Testing

```bash
# Insert multiple employees with a delay
for i in {1..5}; do
  psql postgres -c "INSERT INTO employee (empname, empsal) VALUES ('Employee $i', $((60000 + RANDOM % 40000)));"
  sleep 2
done
```

## ⚡ Quick Reference

### Start Everything
```bash
# Terminal 1: Start PostgreSQL (if not running)
brew services start postgresql@14

# Terminal 2: Start Backend
cd /Users/sudhakarchigurupati/websoket-poc
source venv/bin/activate
cd backend
uvicorn main:app --reload

# Terminal 3 or Browser: Open Dashboard
open frontend/index.html
```

### Test Real-Time Updates
```bash
# Insert a new employee (use a new terminal)
psql postgres -c "INSERT INTO employee (empname, empsal) VALUES ('Test User', 70000);"
```

### Stop Everything
```bash
# Stop backend (in the terminal running uvicorn)
CTRL+C

# Or kill the process
lsof -ti:8000 | xargs kill -9

# Stop PostgreSQL (optional)
brew services stop postgresql@14
```

### View All Employees
```bash
psql postgres -c "SELECT * FROM employee ORDER BY empid;"
```

---

## 📁 Project Structure

```
websoket-poc/
├── database/
│   └── schema.sql          # PostgreSQL schema and trigger
├── backend/
│   └── main.py            # FastAPI application
├── frontend/
│   └── index.html         # Dashboard UI
├── requirements.txt       # Python dependencies
├── .env.example          # Environment template
└── README.md             # This file
```

## 🔍 How It Works

### 1. Database Layer (PostgreSQL)

```sql
-- When a new employee is inserted
INSERT INTO employee (empname, empsal) VALUES ('Alice', 85000);

-- The trigger automatically executes
CREATE TRIGGER employee_insert_trigger
    AFTER INSERT ON employee
    FOR EACH ROW
    EXECUTE FUNCTION notify_employee_insert();

-- Which sends a notification
PERFORM pg_notify('employee_channel', '{"empid": 1, "empname": "Alice", ...}');
```

### 2. Backend Layer (FastAPI)

```python
# Background task listens to PostgreSQL
await conn.add_listener('employee_channel', notification_handler)

# When notification arrives, broadcast to all WebSocket clients
async def notification_handler(connection, pid, channel, payload):
    data = json.loads(payload)
    await manager.broadcast(data)
```

### 3. Frontend Layer (JavaScript)

```javascript
// WebSocket receives the message
ws.onmessage = (event) => {
    const employee = JSON.parse(event.data);
    addEmployeeRow(employee, true);  // Add to table with animation
};
```

## 🛠️ API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check and status |
| `/employees` | GET | Fetch all employees |
| `/ws` | WebSocket | Real-time updates |

## 🐛 Troubleshooting

### Backend Already Running (Address Already in Use)

If you see `ERROR: [Errno 48] Address already in use`:

```bash
# Find the process using port 8000
lsof -ti:8000

# Kill the process
kill -9 $(lsof -ti:8000)

# Or use this one-liner
lsof -ti:8000 | xargs kill -9

# Then restart the backend
cd backend && uvicorn main:app --reload
```

### Stopping the Backend Server

```bash
# If running in foreground, press:
CTRL+C

# If running in background, find and kill the process:
ps aux | grep uvicorn
kill -9 <PID>
```

### PostgreSQL Connection Error

```bash
# Check if PostgreSQL is running
brew services list | grep postgresql

# Restart if needed
brew services restart postgresql@14

# Stop PostgreSQL if needed
brew services stop postgresql@14
```

### WebSocket Connection Failed

- Ensure FastAPI backend is running on port 8000
- Check browser console for errors
- Verify firewall settings

### Trigger Not Firing

```bash
# Verify trigger exists
psql postgres -c "\d employee"

# Test notification manually
psql postgres -c "SELECT pg_notify('employee_channel', '{\"test\": true}');"
```

## 🎨 Features

- ✅ Real-time updates without page refresh
- ✅ Multiple client support (broadcast to all connected browsers)
- ✅ Automatic WebSocket reconnection
- ✅ Visual notifications for new employees
- ✅ Animated row highlighting
- ✅ Connection status indicator
- ✅ Responsive design
- ✅ Clean, modern UI

## 🔧 Customization

### Change Database Connection

Edit `.env`:
```
DATABASE_URL=postgresql://username:password@host:port/database
```

### Change WebSocket Port

Edit `backend/main.py`:
```python
# Run with custom port
uvicorn main:app --port 8080
```

Update `frontend/index.html`:
```javascript
const WS_URL = 'ws://localhost:8080/ws';
const API_URL = 'http://localhost:8080/employees';
```

## 📝 Notes

- This is a **proof-of-concept** designed for local development
- For production, add authentication, SSL/TLS, and proper error handling
- PostgreSQL LISTEN/NOTIFY is lightweight and perfect for this use case
- No external dependencies like Redis or Kafka required

## 🎓 Learning Resources

- [PostgreSQL LISTEN/NOTIFY Documentation](https://www.postgresql.org/docs/current/sql-notify.html)
- [FastAPI WebSockets](https://fastapi.tiangolo.com/advanced/websockets/)
- [asyncpg Documentation](https://magicstack.github.io/asyncpg/current/)

## 📄 License

MIT - Feel free to use this PoC for learning and development!
