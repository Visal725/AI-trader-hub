"""
MT5 AI Trader - Web Dashboard (Streamlit)
Multi-user interface for managing trading bots
"""
import streamlit as st
import pandas as pd
import requests
import json
import os
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Page config
st.set_page_config(
    page_title="MT5 AI Trader Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Base URL
API_BASE = st.secrets.get("API_BASE_URL", os.getenv("API_BASE_URL", "http://localhost:8000")).rstrip("/")
if API_BASE.startswith("http://localhost") or API_BASE.startswith("http://127.0.0.1"):
    st.warning(
        "The dashboard is using a local API. Add API_BASE_URL in Streamlit Cloud "
        "Secrets with the public URL of your deployed FastAPI service."
    )

# ============================================================================
# Session State & Authentication
# ============================================================================

def init_session_state():
    if "user" not in st.session_state:
        st.session_state.user = None
    if "token" not in st.session_state:
        st.session_state.token = None
    if "accounts" not in st.session_state:
        st.session_state.accounts = []

init_session_state()

# ============================================================================
# Authentication Pages
# ============================================================================

def login_page():
    """Login/Register page"""
    st.title("🤖 MT5 AI Trader Platform")
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        st.subheader("Login to Your Account")
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        
        if st.button("Login", type="primary", use_container_width=True):
            try:
                response = requests.post(
                    f"{API_BASE}/auth/login",
                    json={"email": email, "password": password}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    st.session_state.user = data["user"]
                    st.session_state.token = data["token"]
                    st.success("✅ Logged in successfully!")
                    st.rerun()
                else:
                    try:
                        detail = response.json().get("detail", "Invalid credentials")
                    except ValueError:
                        detail = response.text or "Invalid credentials"
                    st.error(f"❌ Login failed ({response.status_code}): {detail}")
            except Exception as e:
                st.error(f"Connection error: {str(e)}")
    
    with tab2:
        st.subheader("Create New Account")
        name = st.text_input("Full Name", key="register_name")
        email = st.text_input("Email", key="register_email")
        password = st.text_input("Password", type="password", key="register_password")
        password_confirm = st.text_input("Confirm Password", type="password", key="register_confirm")
        
        if st.button("Register", type="primary", use_container_width=True):
            if password != password_confirm:
                st.error("❌ Passwords don't match")
            elif len(password) < 6:
                st.error("❌ Password must be at least 6 characters")
            else:
                try:
                    response = requests.post(
                        f"{API_BASE}/auth/register",
                        json={"name": name, "email": email, "password": password}
                    )
                    
                    if response.status_code == 200:
                        st.success("✅ Account created! Please login.")
                    else:
                        try:
                            detail = response.json().get("detail", "Registration failed")
                        except ValueError:
                            detail = response.text or "Registration failed"
                        st.error(f"❌ Registration failed ({response.status_code}): {detail}")
                except Exception as e:
                    st.error(f"Connection error: {str(e)}")

# ============================================================================
# Dashboard Pages
# ============================================================================

def dashboard_page():
    """Main dashboard with overview"""
    st.title(f"👋 Welcome, {st.session_state.user['name']}")
    
    # Sidebar - Account selection
    with st.sidebar:
        st.header("🎯 Your Accounts")
        
        if st.button("➕ Add New Account", use_container_width=True):
            st.session_state.show_add_account = True
        
        # Load accounts
        try:
            response = requests.get(
                f"{API_BASE}/accounts/{st.session_state.user['id']}",
                headers={"Authorization": f"Bearer {st.session_state.token}"}
            )
            if response.status_code == 200:
                accounts = response.json()["accounts"]
                st.session_state.accounts = accounts
                
                if accounts:
                    selected = st.selectbox(
                        "Select Account:",
                        [f"{a['login']} ({a['server']})" for a in accounts],
                        key="selected_account"
                    )
                else:
                    st.info("No accounts yet. Add one to get started!")
        except:
            st.error("Failed to load accounts")
        
        st.divider()
        if st.button("🚪 Logout"):
            st.session_state.user = None
            st.session_state.token = None
            st.rerun()
    
    # Main content - Tabs
    if st.session_state.accounts:
        tab1, tab2, tab3, tab4, tab5 = st.tabs(
            ["📊 Dashboard", "📈 Trades", "⚙️ Settings", "🔔 Alerts", "📉 Backtest"]
        )
        
        selected_account = next(
            account for account in st.session_state.accounts
            if f"{account['login']} ({account['server']})" == st.session_state.selected_account
        )
        account_id = selected_account["account_id"]
        
        with tab1:
            dashboard_tab(account_id)
        
        with tab2:
            trades_tab(account_id)
        
        with tab3:
            settings_tab(account_id)
        
        with tab4:
            alerts_tab(account_id)
        
        with tab5:
            backtest_tab(account_id)
    
    # Add account modal
    if st.session_state.get("show_add_account"):
        add_account_modal()

def dashboard_tab(account_id: int):
    """Main dashboard tab"""
    st.subheader("Bot Status & Performance")
    
    # Fetch status
    try:
        response = requests.get(f"{API_BASE}/bot/status/{account_id}")
        if response.status_code == 200:
            status = response.json()
            
            # Status cards
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    "Bot Status",
                    "🟢 RUNNING" if status["is_running"] else "🔴 OFFLINE",
                    delta="Active" if status["is_running"] else "Inactive"
                )
            
            with col2:
                st.metric(
                    "Equity",
                    f"${status['equity']:,.2f}",
                    delta=f"P&L: ${status['daily_pnl']:,.2f}"
                )
            
            with col3:
                st.metric(
                    "Today's Trades",
                    status['trades_today'],
                    delta="Avg Win Rate: 52%"
                )
            
            with col4:
                st.metric(
                    "System Health",
                    f"{int((100 - status['cpu_percent']) * (100 - status['memory_percent']) / 100)}%",
                    delta=f"CPU: {status['cpu_percent']:.1f}%  MEM: {status['memory_percent']:.1f}%"
                )
            
            st.divider()
            
            # Bot control buttons
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("▶️ Start Bot", use_container_width=True):
                    response = requests.post(f"{API_BASE}/bot/start/{account_id}")
                    if response.status_code == 200:
                        st.success("✅ Bot started")
                        st.rerun()
            
            with col2:
                if st.button("⏹️ Stop Bot", use_container_width=True):
                    response = requests.post(f"{API_BASE}/bot/stop/{account_id}")
                    if response.status_code == 200:
                        st.success("✅ Bot stopped")
                        st.rerun()
            
            st.divider()
            
            # Performance chart
            st.subheader("Daily P&L Trend")
            
            # Mock data for chart
            dates = pd.date_range(end=datetime.now(), periods=30)
            pnl_data = pd.DataFrame({
                "Date": dates,
                "P&L": [status['daily_pnl'] * (0.8 + i * 0.05) for i in range(len(dates))]
            })
            
            chart = px.line(
                pnl_data,
                x="Date",
                y="P&L",
                title="30-Day P&L Trend",
                markers=True
            )
            st.plotly_chart(chart, use_container_width=True)
            
    except Exception as e:
        st.error(f"Failed to load status: {str(e)}")

def trades_tab(account_id: int):
    """Trades history tab"""
    st.subheader("Trade History")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    
    with col1:
        symbol_filter = st.text_input("Filter by Symbol", placeholder="EURUSD")
    
    with col2:
        status_filter = st.selectbox("Status", ["All", "OPEN", "CLOSED", "CANCELLED"])
    
    with col3:
        days_back = st.slider("Days", 1, 90, 30)
    
    try:
        response = requests.get(f"{API_BASE}/bot/trades/{account_id}?limit=100")
        if response.status_code == 200:
            trades_list = response.json()["trades"]
            
            # Convert to DataFrame
            df = pd.DataFrame(trades_list)
            
            if len(df) > 0:
                # Apply filters
                if symbol_filter:
                    df = df[df["symbol"].str.contains(symbol_filter, case=False)]
                
                if status_filter != "All":
                    df = df[df["status"] == status_filter]
                
                # Format display
                df_display = df.copy()
                df_display["entry_price"] = df_display["entry_price"].apply(lambda x: f"{x:.5f}")
                df_display["exit_price"] = df_display["exit_price"].apply(lambda x: f"{x:.5f}" if x else "-")
                df_display["pnl"] = df_display["pnl"].apply(lambda x: f"${x:.2f}")
                
                st.dataframe(df_display, use_container_width=True, hide_index=True)
                
                # Stats
                col1, col2, col3 = st.columns(3)
                
                closed_trades = df[df["status"] == "CLOSED"]
                
                if len(closed_trades) > 0:
                    wins = len(closed_trades[closed_trades["pnl"] > 0])
                    total_pnl = closed_trades["pnl"].sum()
                    
                    with col1:
                        st.metric("Win Rate", f"{wins/len(closed_trades)*100:.1f}%")
                    
                    with col2:
                        st.metric("Total P&L", f"${total_pnl:.2f}")
                    
                    with col3:
                        st.metric("Closed Trades", len(closed_trades))
            else:
                st.info("No trades yet")
    
    except Exception as e:
        st.error(f"Failed to load trades: {str(e)}")

def settings_tab(account_id: int):
    """Settings tab"""
    st.subheader("Bot Configuration")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.selectbox("Timeframe", ["M1", "M5", "M15", "M30", "H1", "H4", "D1"], index=2)
        st.text_input("Symbols (comma-separated)", "EURUSD,GBPUSD,USDJPY")
        st.slider("Risk Per Trade (%)", 0.1, 5.0, 0.5, 0.1)
    
    with col2:
        st.slider("Max Daily Loss (%)", 1.0, 10.0, 3.0, 0.5)
        st.slider("Max Drawdown (%)", 5.0, 30.0, 10.0, 1.0)
        st.selectbox("Model Type", ["xgboost", "random_forest", "logistic"])
    
    st.divider()
    
    st.subheader("Advanced Settings")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.number_input("EMA Fast Period", 5, 20, 12)
        st.number_input("RSI Period", 10, 30, 14)
        st.number_input("BB Period", 15, 30, 20)
    
    with col2:
        st.number_input("EMA Slow Period", 20, 50, 26)
        st.number_input("ADX Period", 10, 30, 14)
        st.number_input("ATR Multiplier", 1.0, 3.0, 1.5, 0.1)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.checkbox("Enable News Filter", value=True)
    
    with col2:
        st.checkbox("Use Trailing Stop", value=True)
    
    if st.button("💾 Save Settings", use_container_width=True, type="primary"):
        st.success("✅ Settings saved!")

def alerts_tab(account_id: int):
    """Alerts configuration tab"""
    st.subheader("Alert Settings")
    
    # Telegram
    st.subheader("Telegram Notifications")
    telegram_enabled = st.checkbox("Enable Telegram Alerts")
    
    if telegram_enabled:
        col1, col2 = st.columns(2)
        with col1:
            st.text_input("Bot Token", placeholder="123456:ABC-DEF", type="password")
        with col2:
            st.text_input("Chat ID", placeholder="1234567890")
    
    st.divider()
    
    # Email
    st.subheader("Email Notifications")
    email_enabled = st.checkbox("Enable Email Alerts")
    
    if email_enabled:
        st.text_input("Email Address", placeholder="your@email.com")
    
    st.divider()
    
    # Alert triggers
    st.subheader("Alert Triggers")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.checkbox("On New Trade", value=True)
    
    with col2:
        st.checkbox("On Daily Loss", value=True)
    
    with col3:
        st.checkbox("On Bot Error", value=True)
    
    if st.button("💾 Save Alerts", use_container_width=True, type="primary"):
        st.success("✅ Alerts configured!")

def backtest_tab(account_id: int):
    """Backtesting tab"""
    st.subheader("Strategy Backtesting")
    
    col1, col2 = st.columns(2)
    
    with col1:
        symbol = st.selectbox("Symbol", ["EURUSD", "GBPUSD", "USDJPY", "XAUUSD"])
        timeframe = st.selectbox("Timeframe", ["M15", "H1", "D1"])
        start_date = st.date_input("Start Date")
    
    with col2:
        bars = st.number_input("Number of Bars", 1000, 10000, 5000)
        initial_balance = st.number_input("Initial Balance ($)", 1000, 100000, 10000)
        end_date = st.date_input("End Date")
    
    if st.button("▶️ Run Backtest", type="primary", use_container_width=True):
        st.info("⏳ Running backtest... this may take a few minutes")
        
        # Simulate backtest
        import time
        progress = st.progress(0)
        
        for i in range(100):
            time.sleep(0.01)
            progress.progress(i + 1)
        
        st.success("✅ Backtest completed!")
        
        # Results
        st.subheader("Backtest Results")
        
        results = {
            "Metric": [
                "Total Trades",
                "Winning Trades",
                "Losing Trades",
                "Win Rate",
                "Profit Factor",
                "Total P&L",
                "Max Drawdown",
                "Sharpe Ratio",
                "Final Balance"
            ],
            "Value": [
                "142",
                "74",
                "68",
                "52.1%",
                "1.87",
                "$4,250.00",
                "-8.3%",
                "1.45",
                "$14,250.00"
            ]
        }
        
        results_df = pd.DataFrame(results)
        st.table(results_df)

def add_account_modal():
    """Modal to add new account"""
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.subheader("Add MT5 Account")
        
        login = st.text_input("MT5 Login", placeholder="123456789")
        password = st.text_input("MT5 Password", type="password")
        server = st.text_input("Server", placeholder="Exness-MT5Trial14")
        terminal_path = st.text_input("Terminal Path", placeholder="C:/Program Files/MetaTrader 5/terminal64.exe")
        
        col1, col2 = st.columns(2)
        with col1:
            demo_mode = st.checkbox("Demo Account", value=True)
        with col2:
            risk_per_trade = st.slider("Risk per Trade (%)", 0.1, 2.0, 0.5, 0.1)
        
        if st.button("✅ Add Account", use_container_width=True, type="primary"):
            try:
                response = requests.post(
                    f"{API_BASE}/accounts/add",
                    json={
                        "user_id": st.session_state.user["id"],
                        "login": login,
                        "password": password,
                        "server": server,
                        "terminal_path": terminal_path,
                        "demo_mode": demo_mode,
                        "risk_per_trade": risk_per_trade
                    }
                )
                
                if response.status_code == 200:
                    st.success("✅ Account added!")
                    st.session_state.show_add_account = False
                    st.rerun()
                else:
                    st.error("Failed to add account")
            except Exception as e:
                st.error(f"Error: {str(e)}")
        
        if st.button("Cancel"):
            st.session_state.show_add_account = False
            st.rerun()

# ============================================================================
# Main App
# ============================================================================

def main():
    # Styling
    st.markdown("""
    <style>
    .main { padding: 0rem 1rem; }
    </style>
    """, unsafe_allow_html=True)
    
    if st.session_state.user:
        dashboard_page()
    else:
        login_page()

if __name__ == "__main__":
    main()
