# MT5 AI Trader - Quick Deploy Reference

## 📋 What Was Created

Your deployment package now includes:

### 📁 Core Files
- **DEPLOYMENT.md** - Comprehensive deployment guide with 11 sections
- **.env.example** - Template for environment variables
- **Dockerfile** - Docker containerization
- **docker-compose.yml** - Docker Compose configuration

### 🔧 Deployment Scripts (`deploy/` folder)

| Script | Purpose | When to Use |
|--------|---------|------------|
| **start_bot.py** | Persistent bot runner with crash recovery | Core bot execution |
| **health_check.py** | Monitor bot status, trades, resources | Daily monitoring |
| **backup_models.py** | Backup models, logs, configs | Automated backups |
| **install_service.bat** | Install Windows service | Windows deployment |
| **setup_linux.sh** | Setup systemd service | Linux/VPS deployment |

---

## 🚀 Quick Start by Platform

### Windows (Local Machine)

**1. Setup & Train Model**
```bash
cd c:\Users\MSI PC\Downloads\mt5_ai_trader

# Create .env.prod (copy from .env.example and fill in credentials)
copy .env.example .env.prod

# Train AI model (1 hour - 3 hours depending on data)
python mt5_ai_trader/main.py train --symbol EURUSD --bars 5000

# Backtest to verify strategy
python mt5_ai_trader/main.py backtest --symbol EURUSD --bars 10000 --balance 50000
```

**2. Verify Backtest Results**
```
Win Rate > 45%
Profit Factor > 1.5
Max Drawdown < 20%
Sharpe Ratio > 1.0
```

**3. Install Windows Service**
```bash
# Right-click Command Prompt → Run as Administrator
cd C:\Users\MSI PC\Downloads\mt5_ai_trader
deploy\install_service.bat
```

**4. Verify Service Running**
```bash
# Check status
sc query MT5Trader

# View logs
type logs\service.log
type logs\bot_runner.log
```

**5. Daily Monitoring**
```bash
# Check bot health
python deploy/health_check.py

# View today's trades
type logs\trades.csv | findstr %DATE%
```

---

### Linux / VPS / Cloud

**1. Install & Setup (automated)**
```bash
sudo bash deploy/setup_linux.sh
```

**2. Configure Credentials**
```bash
sudo nano /opt/mt5_trader/.env.prod
# Fill in: MT5_LOGIN, MT5_PASSWORD, MT5_SERVER
```

**3. Start Service**
```bash
sudo systemctl start mt5trader
sudo systemctl enable mt5trader  # Auto-start on reboot
```

**4. Monitor**
```bash
# Check status
sudo systemctl status mt5trader

# Follow logs
sudo journalctl -u mt5trader -f

# Check health
python /opt/mt5_trader/deploy/health_check.py
```

---

### Docker (Any Platform)

**1. Build Image**
```bash
cd mt5_ai_trader
docker build -t mt5-trader:latest .
```

**2. Run Container**
```bash
# Create .env.prod first
docker-compose up -d
```

**3. Monitor**
```bash
# View logs
docker-compose logs -f mt5_trader

# Check health
docker exec mt5-ai-trader python deploy/health_check.py

# Stop
docker-compose down
```

---

## 📊 Testing Checklist

Before deploying to production:

- [ ] **Week 1**: Train model on 6+ months of data
- [ ] **Week 2**: Run backtest with optimal parameters
- [ ] **Week 3**: Run on DEMO account (live connection, real data)
- [ ] **Week 4**: Monitor for edge cases and errors
- [ ] **Week 5**: Verify risk management works correctly
- [ ] **Week 6**: Validate position sizing and SL/TP
- [ ] Only then: Deploy to LIVE account (small position sizes)

---

## 🎯 Daily Operations

### Morning Checklist (Before Market Open)
```bash
python deploy/health_check.py
# Verify: Status = HEALTHY, Bot Running = Yes
```

### Throughout Day
- Monitor equity in MT5 terminal
- Check for unusual errors in logs
- Verify stable internet connection

### End of Day
```bash
# Archive trades
copy logs\trades.csv logs\trades_$(date +\%Y\%m\%d).csv

# Backup models
python deploy/backup_models.py

# Review performance
type logs\trades.csv | tail -5
```

---

## 🆘 Troubleshooting

### Bot Won't Start

**Windows:**
```bash
# Check service status
sc query MT5Trader

# View error log
type logs\service_error.log

# Restart manually
net stop MT5Trader
net start MT5Trader
```

**Linux:**
```bash
# Check status
sudo systemctl status mt5trader

# View detailed error
sudo journalctl -u mt5trader -n 50

# Restart
sudo systemctl restart mt5trader
```

### High Memory Usage

```bash
# Check running processes
tasklist | findstr python              # Windows
ps aux | grep python                   # Linux

# Kill and restart
net stop MT5Trader
net start MT5Trader

# Or systemd
sudo systemctl restart mt5trader
```

### No Trades Generated

```bash
# Check signal generation
python -c "from engine.signal_generator import SignalGenerator; print('OK')"

# Verify model exists
ls -la models/                          # Linux
dir models\                             # Windows

# Check for errors
tail -50 logs/app.log
```

### MT5 Connection Failed

```bash
# Verify credentials in .env.prod
cat .env.prod | grep MT5_

# Test connection
python -c "
import MetaTrader5 as mt5
mt5.initialize()
print(mt5.terminal_info())
"
```

---

## 📈 Performance Optimization

**For Better Performance:**

1. **Increase POLL_SECONDS** (in config.py)
   - `POLL_SECONDS = 120` instead of 60
   - Reduces CPU usage by 50%
   - Trade-off: Slightly slower signal detection

2. **Reduce RETRAIN_EVERY_N_BARS**
   - `RETRAIN_EVERY_N_BARS = 1000` instead of 500
   - Trains less frequently
   - Faster execution

3. **Use Smaller LOOKBACK_BARS**
   - `LOOKBACK_BARS = 1000` instead of 1500
   - Less data processing
   - Still sufficient for indicators

---

## 🔐 Security Best Practices

**Before Going Live:**

1. **Protect Credentials**
   ```bash
   # Windows
   icacls .env.prod /grant:r "%username%:F" /inheritance:r
   
   # Linux
   chmod 600 .env.prod
   ```

2. **Restrict Access**
   - Windows Service: Run with Limited User
   - Linux: Use dedicated `mt5trader` user
   - Docker: Use secrets volume

3. **Rotate Credentials**
   - Change MT5 password quarterly
   - Update API keys if exposed
   - Audit access logs monthly

4. **Firewall Rules**
   - Allow: Port 443 (HTTPS for data)
   - Allow: Port 25/587 (Email alerts, optional)
   - Block: Everything else by default

---

## 📞 Support & Maintenance

### Automated Monitoring

**Windows:**
- Service auto-restarts on crash
- Task Scheduler runs health checks every 5 minutes
- Logs rotate automatically

**Linux:**
- Systemd auto-restarts on failure
- Cron runs health checks hourly
- Logrotate compresses old logs

### Manual Checks

```bash
# Full health report
python deploy/health_check.py

# Recent trades
tail -20 logs/trades.csv

# System resources
tasklist /v | findstr python          # Windows
ps aux | grep python                  # Linux

# Service logs
type logs\bot_runner.log              # Windows
tail -f /var/log/mt5_trader/          # Linux
```

---

## 🎓 Additional Resources

- **Main Guide**: See DEPLOYMENT.md for detailed information
- **Config Template**: .env.example shows all available settings
- **Trading Strategy**: Read mt5_ai_trader/main.py comments
- **Risk Management**: See core/risk_manager.py
- **Logs**: Check logs/ folder for detailed execution logs

---

## 📝 Notes

- Always test on DEMO account before LIVE trading
- Start with small position sizes (0.5% risk per trade)
- Monitor first 2 weeks of live trading closely
- Keep backups of trained models
- Don't trade during major economic announcements
- Review performance metrics weekly

---

**Last Updated**: 2026-08-27
**Status**: Ready for Production ✅
