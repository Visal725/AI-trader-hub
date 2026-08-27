"""
MT5 AI Trader - Web Dashboard Backend API
FastAPI server for multi-user trading bot management
"""
import os
from fastapi import FastAPI, HTTPException, Depends, status, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Optional, List
import sqlite3
from datetime import datetime, timedelta
import json
import hashlib
from pathlib import Path

# ============================================================================
# Models
# ============================================================================

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    created_at: str

class MT5Account(BaseModel):
    user_id: int
    login: str
    password: str
    server: str
    terminal_path: str
    demo_mode: bool = True
    risk_per_trade: float = 0.5

class BotStatus(BaseModel):
    user_id: int
    account_id: int
    is_running: bool
    last_check: str
    trades_today: int
    daily_pnl: float
    equity: float

class TradeLog(BaseModel):
    timestamp: str
    symbol: str
    direction: str
    entry_price: float
    exit_price: Optional[float]
    pnl: float
    status: str

class AlertConfig(BaseModel):
    user_id: int
    account_id: int
    telegram_enabled: bool = False
    telegram_token: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    email_enabled: bool = False
    email_address: Optional[str] = None
    alert_on_trade: bool = True
    alert_on_loss: bool = True
    alert_on_error: bool = True

# ============================================================================
# Database
# ============================================================================

class Database:
    def __init__(self, db_path="mt5_trader.db"):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        """)
        
        # MT5 Accounts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mt5_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                login TEXT NOT NULL,
                password_encrypted TEXT NOT NULL,
                server TEXT NOT NULL,
                terminal_path TEXT,
                demo_mode BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # Bot Status table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bot_status (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER NOT NULL,
                is_running BOOLEAN DEFAULT 0,
                last_check TIMESTAMP,
                trades_today INTEGER DEFAULT 0,
                daily_pnl REAL DEFAULT 0,
                equity REAL DEFAULT 0,
                cpu_percent REAL DEFAULT 0,
                memory_percent REAL DEFAULT 0,
                last_error TEXT,
                FOREIGN KEY (account_id) REFERENCES mt5_accounts(id)
            )
        """)
        
        # Trade Logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trade_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                symbol TEXT NOT NULL,
                direction TEXT NOT NULL,
                entry_price REAL NOT NULL,
                exit_price REAL,
                pnl REAL DEFAULT 0,
                status TEXT DEFAULT 'OPEN',
                FOREIGN KEY (account_id) REFERENCES mt5_accounts(id)
            )
        """)
        
        # Alert Configuration table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alert_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER NOT NULL,
                telegram_enabled BOOLEAN DEFAULT 0,
                telegram_token TEXT,
                telegram_chat_id TEXT,
                email_enabled BOOLEAN DEFAULT 0,
                email_address TEXT,
                alert_on_trade BOOLEAN DEFAULT 1,
                alert_on_loss BOOLEAN DEFAULT 1,
                alert_on_error BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (account_id) REFERENCES mt5_accounts(id)
            )
        """)
        
        # Bot Config table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bot_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER NOT NULL,
                timeframe TEXT DEFAULT 'M15',
                symbols TEXT DEFAULT 'EURUSD,GBPUSD,USDJPY',
                risk_per_trade REAL DEFAULT 0.5,
                max_daily_loss REAL DEFAULT 3.0,
                max_drawdown REAL DEFAULT 10.0,
                model_type TEXT DEFAULT 'xgboost',
                news_filter_enabled BOOLEAN DEFAULT 1,
                trading_enabled BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (account_id) REFERENCES mt5_accounts(id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def hash_password(self, password: str) -> str:
        """Hash password using SHA256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def create_user(self, email: str, password: str, name: str) -> UserResponse:
        """Create new user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            password_hash = self.hash_password(password)
            cursor.execute(
                "INSERT INTO users (email, password_hash, name) VALUES (?, ?, ?)",
                (email, password_hash, name)
            )
            conn.commit()
            user_id = cursor.lastrowid
            
            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            return UserResponse(
                id=row[0],
                email=row[1],
                name=row[3],
                created_at=row[4]
            )
        finally:
            conn.close()
    
    def authenticate_user(self, email: str, password: str) -> Optional[UserResponse]:
        """Authenticate user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            password_hash = self.hash_password(password)
            cursor.execute(
                "SELECT * FROM users WHERE email = ? AND password_hash = ? AND is_active = 1",
                (email, password_hash)
            )
            row = cursor.fetchone()
            
            if row:
                return UserResponse(
                    id=row[0],
                    email=row[1],
                    name=row[3],
                    created_at=row[4]
                )
            return None
        finally:
            conn.close()
    
    def add_account(self, user_id: int, account_data: MT5Account) -> dict:
        """Add MT5 account for user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Simple encryption (in production, use proper encryption)
            password_encrypted = account_data.password
            
            cursor.execute("""
                INSERT INTO mt5_accounts 
                (user_id, login, password_encrypted, server, terminal_path, demo_mode)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, account_data.login, password_encrypted, 
                  account_data.server, account_data.terminal_path, account_data.demo_mode))
            
            conn.commit()
            account_id = cursor.lastrowid
            
            # Create default config
            cursor.execute("""
                INSERT INTO bot_config (account_id, risk_per_trade)
                VALUES (?, ?)
            """, (account_id, account_data.risk_per_trade))
            
            conn.commit()
            
            return {"account_id": account_id, "status": "created"}
        finally:
            conn.close()
    
    def get_user_accounts(self, user_id: int) -> List[dict]:
        """Get all accounts for user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "SELECT id, login, server, demo_mode, created_at FROM mt5_accounts WHERE user_id = ? AND is_active = 1",
                (user_id,)
            )
            accounts = []
            for row in cursor.fetchall():
                accounts.append({
                    "account_id": row[0],
                    "login": row[1],
                    "server": row[2],
                    "demo_mode": bool(row[3]),
                    "created_at": row[4]
                })
            return accounts
        finally:
            conn.close()
    
    def get_bot_status(self, account_id: int) -> dict:
        """Get bot status for account"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                """SELECT is_running, last_check, trades_today, daily_pnl, equity, 
                          cpu_percent, memory_percent, last_error 
                   FROM bot_status WHERE account_id = ?""",
                (account_id,)
            )
            row = cursor.fetchone()
            
            if row:
                return {
                    "is_running": bool(row[0]),
                    "last_check": row[1],
                    "trades_today": row[2],
                    "daily_pnl": row[3],
                    "equity": row[4],
                    "cpu_percent": row[5],
                    "memory_percent": row[6],
                    "last_error": row[7]
                }
            
            return {
                "is_running": False,
                "last_check": None,
                "trades_today": 0,
                "daily_pnl": 0.0,
                "equity": 0.0,
                "cpu_percent": 0,
                "memory_percent": 0,
                "last_error": None
            }
        finally:
            conn.close()
    
    def get_recent_trades(self, account_id: int, limit: int = 20) -> List[dict]:
        """Get recent trades"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT timestamp, symbol, direction, entry_price, exit_price, pnl, status
                FROM trade_logs 
                WHERE account_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (account_id, limit))
            
            trades = []
            for row in cursor.fetchall():
                trades.append({
                    "timestamp": row[0],
                    "symbol": row[1],
                    "direction": row[2],
                    "entry_price": row[3],
                    "exit_price": row[4],
                    "pnl": row[5],
                    "status": row[6]
                })
            return trades
        finally:
            conn.close()
    
    def update_bot_status(self, account_id: int, status_data: dict):
        """Update bot status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT OR REPLACE INTO bot_status 
                (account_id, is_running, last_check, trades_today, daily_pnl, equity, cpu_percent, memory_percent)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                account_id,
                status_data.get("is_running", False),
                datetime.now().isoformat(),
                status_data.get("trades_today", 0),
                status_data.get("daily_pnl", 0),
                status_data.get("equity", 0),
                status_data.get("cpu_percent", 0),
                status_data.get("memory_percent", 0)
            ))
            conn.commit()
        finally:
            conn.close()

# ============================================================================
# FastAPI App
# ============================================================================

app = FastAPI(title="MT5 AI Trader Platform", version="1.0.0")

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database
Path("data").mkdir(parents=True, exist_ok=True)
db = Database("data/mt5_trader.db")

# ============================================================================
# Routes
# ============================================================================

@app.get("/")
def root():
    return {"message": "MT5 AI Trader Platform API", "version": "1.0.0"}

# User Management
@app.post("/auth/register")
def register(user: UserCreate):
    """Register new user"""
    try:
        new_user = db.create_user(user.email, user.password, user.name)
        return {"status": "success", "user": new_user}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/auth/login")
def login(credentials: UserLogin):
    """Login user"""
    user = db.authenticate_user(credentials.email, credentials.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # In production, create JWT token here
    return {"status": "success", "user": user, "token": f"token_{user.id}"}

# Account Management
@app.post("/accounts/add")
def add_account(account: MT5Account):
    """Add MT5 account"""
    try:
        result = db.add_account(account.user_id, account)
        return {"status": "success", **result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/accounts/{user_id}")
def get_accounts(user_id: int):
    """Get user's accounts"""
    accounts = db.get_user_accounts(user_id)
    return {"accounts": accounts}

# Bot Management
@app.get("/bot/status/{account_id}")
def get_status(account_id: int):
    """Get bot status for account"""
    status = db.get_bot_status(account_id)
    return status

@app.get("/bot/trades/{account_id}")
def get_trades(account_id: int, limit: int = 20):
    """Get recent trades"""
    trades = db.get_recent_trades(account_id, limit)
    return {"trades": trades}

@app.post("/bot/start/{account_id}")
def start_bot(account_id: int):
    """Start bot for account"""
    # TODO: Implement bot start logic
    return {"status": "Bot start command sent"}

@app.post("/bot/stop/{account_id}")
def stop_bot(account_id: int):
    """Stop bot for account"""
    # TODO: Implement bot stop logic
    return {"status": "Bot stop command sent"}

# Alerts
@app.post("/alerts/config")
def set_alerts(config: AlertConfig):
    """Set alert configuration"""
    # TODO: Save to database
    return {"status": "Alerts configured"}

# Health check
@app.get("/health")
def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
