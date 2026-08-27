FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY mt5_ai_trader/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create necessary directories
RUN mkdir -p logs models backups /var/log/supervisor

# Create supervisor config for process monitoring
RUN echo '[supervisord]\n\
nodaemon=true\n\
logfile=/var/log/supervisor/supervisord.log\n\
pidfile=/var/run/supervisord.pid\n\
\n\
[program:mt5_trader]\n\
command=python /app/deploy/start_bot.py\n\
directory=/app\n\
stdout_logfile=/app/logs/supervisor.log\n\
stderr_logfile=/app/logs/supervisor_error.log\n\
autostart=true\n\
autorestart=true\n\
startsecs=10\n\
stopwaitsecs=10\n\
priority=999' > /etc/supervisor/conf.d/mt5_trader.conf

# Health check
HEALTHCHECK --interval=300s --timeout=30s --start-period=30s --retries=3 \
    CMD python deploy/health_check.py > /dev/null 2>&1 || exit 1

# Run supervisor
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/supervisord.conf"]
