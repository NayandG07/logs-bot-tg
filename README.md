# VaidyaAI Telegram Monitoring Bot

Interactive monitoring bot for VaidyaAI backend - receive alerts and query logs via Telegram.

## Features

- 🔔 **Real-time Alerts**: Receive notifications for model timeouts, API failures, etc.
- 💬 **Interactive Commands**: Query system status, logs, and errors
- 🔄 **Hybrid Monitoring**: Works alongside Discord webhooks
- 📊 **Real Data**: Connected to Supabase for live statistics

## Commands

### Monitoring
- `/start` - Welcome message and command list
- `/status` - System health & real-time stats
- `/logs [feature] [count]` - Recent logs from database
- `/errors [hours]` - Recent errors
- `/models` - Active models and performance
- `/keys` - API keys health status

### Analytics
- `/usage [hours]` - Token usage statistics
- `/features` - Feature usage breakdown
- `/providers` - Provider performance comparison

### Utility
- `/ping` - Check bot status
- `/help` - Detailed command help
- `/about` - Bot information

## Setup

### Prerequisites
- Python 3.11+
- Telegram bot token (from @BotFather)
- Your Telegram chat ID
- Supabase credentials

### Installation

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Create `.env` file:**
```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
PORT=8001
```

3. **Run the bot:**
```bash
python bot.py
```

4. **Test in Telegram:**
```
/start
/status
/logs
```

## Deployment Options

### Option 1: Local (Simplest)
```bash
python bot.py
```
- ✅ Works immediately
- ✅ Free
- ⚠️ Requires PC to be on

### Option 2: Replit (Recommended for 24/7)
1. Import from GitHub to Replit
2. Add secrets in Replit dashboard
3. Click "Run"
4. Use cron-job.org to keep alive (ping every 1 min)

### Option 3: VPS (Production)
- Deploy to DigitalOcean, Linode, AWS EC2
- Use systemd or PM2 for auto-restart
- Most reliable, ~$5-10/month

## Architecture

```
Backend (Live) → Sends webhooks → Bot → Telegram
                                   ↓
                              Supabase DB
                                   ↓
                              Discord (also)
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather | Yes |
| `TELEGRAM_CHAT_ID` | Your Telegram user ID | Yes |
| `SUPABASE_URL` | Supabase project URL | Yes |
| `SUPABASE_KEY` | Supabase anon key | Yes |
| `PORT` | Server port (default: 8001) | No |

## Webhook Endpoint

The bot exposes a webhook endpoint for receiving notifications from the backend:

```
POST /webhook
Content-Type: application/json

{
  "event": "model_timeout",
  "feature": "osce",
  "model": "m42-health/Llama3-Med42-70B",
  "timeout_seconds": 180,
  "timestamp": "2026-03-03T22:00:00Z"
}
```

## Health Checks

- `GET /` - Basic health check
- `GET /health` - Detailed health status

## Tech Stack

- **python-telegram-bot** 21.0 - Telegram Bot API wrapper
- **FastAPI** - Web framework for webhook endpoint
- **uvicorn** - ASGI server
- **supabase** - Database client
- **aiohttp** - Async HTTP client

## Troubleshooting

**Bot not responding:**
- Check bot is running
- Verify token is correct
- Check internet connection

**Commands return "No logs":**
- Verify Supabase credentials
- Check database has data
- Look at bot logs for errors

**Webhook not working:**
- Verify backend `TELEGRAM_WEBHOOK_URL` is correct
- Check bot is accessible from backend
- Test with: `curl http://localhost:8001/health`

## Development

**Run locally:**
```bash
python bot.py
```

**Test commands:**
```bash
# In Telegram
/start
/status
/logs osce 10
/errors 24
```

**Check logs:**
Bot logs to console with timestamps and log levels.

## License

Part of VaidyaAI project.

## Support

For issues or questions, check the logs or contact the development team.
