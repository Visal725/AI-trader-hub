# MT5 AI Trader - Deployment Package Summary

## 🎯 Overview

Your MT5 AI Trading Bot is now ready for production deployment. This package includes everything needed to run the bot 24/7 for daily use across different platforms.

---

## 📦 What's Included

### 📖 Documentation
```
DEPLOYMENT.md      ← Comprehensive deployment guide (11 sections)
QUICK_START.md     ← Quick reference and daily operations guide
.env.example       ← Template for environment variables
```

### 🔧 Automation Scripts

**Windows:**
- `deploy/install_service.bat` - Automatic Windows Service setup
- `deploy/start_bot.py` - Bot runner with auto-restart
- `deploy/health_check.py` - Monitor bot status
- `deploy/backup_models.py` - Automated backups

**Linux/VPS:**
- `deploy/setup_linux.sh` - Automatic Linux setup (run as root)
- All other scripts above (same for Linux)

**Docker:**
- `Dockerfile` - Containerization
- `docker-compose.yml` - Easy deployment

---

## 🚀 Three Deployment Paths

### Path 1: Windows (Recommended for Beginners)
**Best for**: Local desktop, simple setup
- ⏱️ Setup time: 15 minutes
- 📊 Resources: Low (your PC)
- 🔌 Uptime: 99% (while PC is on)
- 💰 Cost: Free

**Steps:**
1. Edit `.env.prod` with your MT5 credentials
2. Train model: `python main.py train --symbol EURUSD --bars 5000`
3. Run: `deploy\install_service.bat` (as Administrator)
4. Bot runs as Windows Service automatically

---

### Path 2: Linux/VPS (Recommended for Professionals)
**Best for**: 24/7 operation, cloud deployment
- ⏱️ Setup time: 5 minutes (automated)
- 📊 Resources: Low (0.5GB RAM, $3-5/month)
- 🔌 Uptime: 99.9% (always on)
- 💰 Cost: $3-10/month for VPS

**Providers:**
- DigitalOcean ($5/month)
- Contabo ($3.99/month)
- Vultr ($2.50/month)
- AWS t3.small (free tier eligible)

**Steps:**
1. SSH into VPS
2. Run: `curl -fsSL https://raw.githubusercontent.com/your_repo/mt5_ai_trader/main/deploy/setup_linux.sh | sudo bash`
3. Edit: `sudo nano /opt/mt5_trader/.env.prod`
4. Start: `sudo systemctl start mt5trader`

---

### Path 3: Docker (Most Flexible)
**Best for**: Consistent environments, easy scaling
- ⏱️ Setup time: 10 minutes
- 📊 Resources: Medium (1GB RAM)
- 🔌 Uptime: Flexible (any platform)
- 💰 Cost: Varies

**Platforms:**
- Local Docker Desktop
- AWS ECS
- Azure Container Instances
- DigitalOcean App Platform
- Google Cloud Run

**Steps:**
1. Install Docker and Docker Compose
2. Create `.env.prod`
3. Run: `docker-compose up -d`
4. Monitor: `docker-compose logs -f`

---

## ⚙️ Configuration (All Platforms)

### 1. Copy Environment Template
```bash
cp .env.example .env.prod
```

### 2. Edit with Your MT5 Credentials
```bash
# Windows
notepad .env.prod

# Linux
nano .env.prod
```

### 3. Required Fields
```env
MT5_LOGIN=your_account_number
MT5_PASSWORD=your_password
MT5_SERVER=your_broker_server
MT5_TERMINAL_PATH=C:/Program Files/MetaTrader 5/terminal64.exe  # Windows only

DEMO_MODE=true     # Start with true, change to false after testing
```

### 4. Optional Settings
See `.env.example` for:
- Risk management (position sizing, daily loss limits)
- Trading indicators (RSI, MACD, Bollinger Bands)
- AI model parameters
- News filter settings
- Telegram alerts

---

## 📚 Learning Path

**Beginner (1-2 weeks):**
1. Read: QUICK_START.md
2. Setup on your Windows PC
3. Train model on demo data
4. Monitor backtest results
5. Run on DEMO account for 1 week

**Intermediate (2-4 weeks):**
1. Read: DEPLOYMENT.md (Sections 1-5)
2. Deploy to VPS or cloud
3. Setup monitoring (health_check.py)
4. Configure backups (backup_models.py)
5. Review logs and performance

**Advanced (4+ weeks):**
1. Read: Full DEPLOYMENT.md
2. Customize strategy (modify config.py)
3. Retrain models regularly
4. Implement multi-account setup
5. Scale to production

---

## 🎯 Step-by-Step Deployment

### For Windows Users (Recommended Start)

**Step 1: Prepare (30 minutes)**
```bash
# Open PowerShell as Administrator
cd C:\Users\YourName\Downloads\mt5_ai_trader

# Copy environment file
copy .env.example .env.prod

# Edit with notepad
notepad .env.prod
# Fill in: MT5_LOGIN, MT5_PASSWORD, MT5_SERVER
```

**Step 2: Train Model (1-3 hours)**
```bash
# This pulls data and trains AI
python mt5_ai_trader/main.py train --symbol EURUSD --bars 5000
```

**Step 3: Backtest (30 minutes)**
```bash
# Verify strategy performance
python mt5_ai_trader/main.py backtest --symbol EURUSD --bars 10000 --balance 50000

# Results should show:
# - Win Rate > 45%
# - Profit Factor > 1.5
# - Max Drawdown < 20%
```

**Step 4: Install Service (5 minutes)**
```bash
# Run as Administrator
deploy\install_service.bat
```

**Step 5: Verify (5 minutes)**
```bash
# Check service is running
sc query MT5Trader

# Run health check
python deploy/health_check.py

# View logs
type logs\bot_runner.log
```

**Step 6: Monitor Daily (2 minutes)**
```bash
# Run each morning
python deploy/health_check.py

# Check recent trades
type logs\trades.csv | tail -5
```

---

### For Linux/VPS Users

**Step 1: Rent VPS (5 minutes)**
- Choose provider (DigitalOcean, Contabo, etc.)
- Select: Ubuntu 22.04 LTS, 1GB RAM, $3-5/month
- Get IP address

**Step 2: Connect & Setup (5 minutes)**
```bash
# SSH into VPS
ssh root@your_vps_ip

# Run automated setup
curl -fsSL https://path/to/deploy/setup_linux.sh | bash
```

**Step 3: Configure (10 minutes)**
```bash
# Edit credentials
nano /opt/mt5_trader/.env.prod
```

**Step 4: Start (2 minutes)**
```bash
# Start bot
sudo systemctl start mt5trader
sudo systemctl enable mt5trader

# View logs
journalctl -u mt5trader -f
```

**Step 5: Monitor (1 minute daily)**
```bash
# Health check
python /opt/mt5_trader/deploy/health_check.py
```

---

## 📊 Monitoring & Maintenance

### Automated Monitoring (Built-in)
- ✅ Bot auto-restarts on crash
- ✅ Health checks run automatically
- ✅ Backups created daily
- ✅ Logs rotate and compress
- ✅ Errors logged and tracked

### Manual Monitoring Commands

**Check if Bot is Running**
```bash
# Windows
tasklist | findstr "python"
sc query MT5Trader

# Linux
systemctl status mt5trader
ps aux | grep main.py
```

**View Recent Trades**
```bash
# Windows
type logs\trades.csv | findstr %DATE%

# Linux
tail -20 /opt/mt5_trader/logs/trades.csv
```

**Full Health Report**
```bash
# All platforms
python deploy/health_check.py
```

**Stop the Bot**
```bash
# Windows
net stop MT5Trader

# Linux
sudo systemctl stop mt5trader

# Docker
docker-compose down
```

**Restart the Bot**
```bash
# Windows
net stop MT5Trader && net start MT5Trader

# Linux
sudo systemctl restart mt5trader

# Docker
docker-compose restart mt5_trader
```

---

## 🚨 Important Safety Guidelines

### Before Going Live:

1. **Start Small**
   - Risk 0.5% per trade
   - Max loss per day: 3%
   - Test with small account first

2. **Test Thoroughly**
   - Always test on DEMO account first
   - Run backtest for 6+ months of data
   - Monitor live trades for 2 weeks minimum

3. **Never Skip Verification**
   - Check win rate > 45%
   - Verify profit factor > 1.5
   - Confirm max drawdown < 20%
   - Ensure Sharpe ratio > 1.0

4. **Security**
   - Never commit .env files to git
   - Rotate credentials quarterly
   - Use strong passwords
   - Set file permissions to 600 (Linux)

5. **Monitoring**
   - Monitor daily (2 minutes)
   - Review weekly performance
   - Check logs for errors
   - Verify backups work

---

## 🔗 File Structure

```
mt5_ai_trader/
├── DEPLOYMENT.md                 ← Read this for full details
├── QUICK_START.md               ← Read this for quick reference
├── .env.example                 ← Copy to .env.prod and edit
├── Dockerfile                   ← For Docker deployment
├── docker-compose.yml           ← For Docker Compose
│
├── deploy/
│   ├── start_bot.py             ← Main bot runner (auto-restart)
│   ├── health_check.py          ← Monitor bot status
│   ├── backup_models.py         ← Automated backups
│   ├── install_service.bat      ← Windows service setup
│   ├── setup_linux.sh           ← Linux/VPS setup
│   └── nssm.exe                 ← Windows service manager (auto-downloaded)
│
├── mt5_ai_trader/
│   ├── main.py                  ← Entry point (train/backtest/live)
│   ├── config.py                ← Configuration
│   ├── ai/                      ← AI models
│   ├── core/                    ← Core functionality
│   ├── engine/                  ← Trading engine
│   └── utils/                   ← Utilities
│
├── logs/                        ← Logs and trading history
│   ├── app.log                  ← Application log
│   ├── trades.csv               ← Trade history
│   └── signals.csv              ← Signal log
│
├── models/                      ← Trained AI models
│   └── model_*.joblib
│
└── backups/                     ← Automated backups
    └── 20260827_120000/         ← Timestamped backups
```

---

## 💡 Tips & Best Practices

### Performance Tips
- Increase `POLL_SECONDS` to 120 for lower CPU usage
- Reduce `RETRAIN_EVERY_N_BARS` to train less frequently
- Use smaller `LOOKBACK_BARS` if data fetching is slow

### Reliability Tips
- Set `MAX_DAILY_LOSS_PCT` conservatively (3%)
- Use `USE_TRAILING_STOP = true` to protect profits
- Enable `NEWS_FILTER_ENABLED = true` to avoid high-impact news
- Keep backups in multiple locations

### Security Tips
- Store .env.prod in secure location only
- Use separate MT5 account for bot trading
- Enable 2FA on MT5 account if available
- Rotate passwords quarterly
- Monitor account activity regularly

---

## ❓ FAQ

**Q: How much does it cost to run?**
- Windows PC: $0 (uses your electricity)
- Linux VPS: $3-10/month
- Docker on cloud: $5-20/month

**Q: How long does setup take?**
- Windows: 15-30 minutes
- Linux: 5 minutes (automated)
- Docker: 10 minutes

**Q: Can I run multiple accounts?**
- Yes! Each account needs separate setup
- Advanced setup: See DEPLOYMENT.md Section 6

**Q: What's the minimum win rate?**
- Minimum: 40% (but aim for >45%)
- Profit factor must be > 1.5 regardless

**Q: Can I change settings while bot is running?**
- Stop bot first, edit config.py, restart
- Changes to .env.prod don't require restart

**Q: How do I recover from a crash?**
- Built-in auto-restart handles this
- Check logs for root cause
- Run `python deploy/health_check.py`

---

## 📞 Support Resources

### Documentation
- **DEPLOYMENT.md** - Full deployment guide
- **QUICK_START.md** - Quick reference
- **config.py** - Configuration options
- **main.py** - Code comments

### Troubleshooting
- Check `logs/app.log` for errors
- Run `python deploy/health_check.py`
- Review `logs/bot_runner.log`
- Check MT5 terminal connection

### Community
- GitHub Issues: Report bugs
- GitHub Discussions: Ask questions
- Check closed issues for similar problems

---

## ✅ Ready to Deploy?

### Choose Your Path:

**Option A: Windows** (Fastest)
1. Read QUICK_START.md
2. Edit .env.prod
3. Run deploy\install_service.bat
4. Done! ✓

**Option B: Linux/VPS** (Most Reliable)
1. Rent VPS ($3-5/month)
2. Run deploy/setup_linux.sh
3. Edit /opt/mt5_trader/.env.prod
4. Done! ✓

**Option C: Docker** (Most Flexible)
1. Install Docker
2. Run docker-compose up -d
3. Done! ✓

---

**Status**: ✅ Production Ready
**Last Updated**: 2026-08-27
**Version**: 1.0

Start with QUICK_START.md!
