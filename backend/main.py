import asyncio
import json
import os
from typing import List
from contextlib import asynccontextmanager

import asyncpg
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://localhost/postgres")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"Client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        print(f"Client disconnected. Total connections: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                print(f"Error sending to client: {e}")
                disconnected.append(connection)
        
        # Clean up disconnected clients
        for conn in disconnected:
            if conn in self.active_connections:
                self.active_connections.remove(conn)

manager = ConnectionManager()

# Background task to listen for PostgreSQL notifications
async def listen_to_postgres():
    """Listen to PostgreSQL NOTIFY events and broadcast to WebSocket clients"""
    while True:
        try:
            # Connect to PostgreSQL
            conn = await asyncpg.connect(DATABASE_URL)
            print("Connected to PostgreSQL for LISTEN")
            
            # Start listening on employee_channel
            await conn.add_listener('employee_channel', notification_handler)
            print("Listening on employee_channel...")
            
            # Keep the connection alive
            while True:
                await asyncio.sleep(1)
                
        except Exception as e:
            print(f"PostgreSQL LISTEN error: {e}")
            print("Reconnecting in 5 seconds...")
            await asyncio.sleep(5)

async def notification_handler(connection, pid, channel, payload):
    """Handle incoming PostgreSQL notifications"""
    print(f"Received notification on {channel}: {payload}")
    try:
        # Parse the JSON payload
        data = json.loads(payload)
        # Broadcast to all WebSocket clients
        await manager.broadcast(data)
    except json.JSONDecodeError as e:
        print(f"Error parsing notification payload: {e}")

# Lifespan context manager for startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Start the PostgreSQL listener task
    listener_task = asyncio.create_task(listen_to_postgres())
    print("Started PostgreSQL listener task")
    
    yield
    
    # Shutdown: Cancel the listener task
    listener_task.cancel()
    try:
        await listener_task
    except asyncio.CancelledError:
        print("PostgreSQL listener task cancelled")

# Create FastAPI app
app = FastAPI(title="Real-Time Employee Dashboard", lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# REST endpoint to get all employees
@app.get("/employees")
async def get_employees():
    """Fetch all employees from the database"""
    try:
        conn = await asyncpg.connect(DATABASE_URL)
        rows = await conn.fetch("SELECT empid, empname, empsal, created_at FROM employee ORDER BY empid")
        await conn.close()
        
        employees = [
            {
                "empid": row["empid"],
                "empname": row["empname"],
                "empsal": float(row["empsal"]),
                "created_at": row["created_at"].isoformat() if row["created_at"] else None
            }
            for row in rows
        ]
        
        return JSONResponse(content=employees)
    except Exception as e:
        print(f"Error fetching employees: {e}")
        return JSONResponse(content={"error": str(e)}, status_code=500)

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await manager.connect(websocket)
    try:
        # Keep the connection alive
        while True:
            # Wait for any message from client (ping/pong)
            data = await websocket.receive_text()
            # Echo back to confirm connection is alive
            await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)

# Health check endpoint
@app.get("/")
async def root():
    return {
        "message": "Real-Time Employee Dashboard API",
        "status": "running",
        "active_connections": len(manager.active_connections)
    }
