"""
VaidyaAI Telegram Bot
Interactive monitoring and log querying with real Supabase data
"""
import os
import asyncio
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv
import logging
from contextlib import asynccontextmanager

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from fastapi import FastAPI, Request
import uvicorn
from supabase import create_client, Client

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Configuration
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
BOT_WEBHOOK_PORT = int(os.getenv("PORT", "8001"))

# Supabase configuration
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# Initialize Supabase client
supabase: Optional[Client] = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        logger.info("Supabase client initialized")
    except Exception as e:
        logger.error(f"Failed to initialize Supabase: {e}")

# Telegram bot application
telegram_app = None
bot_task = None


async def send_telegram_message(text: str, parse_mode: str = "Markdown"):
    """Send a message to Telegram"""
    try:
        await telegram_app.bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text=text,
            parse_mode=parse_mode
        )
    except Exception as e:
        logger.error(f"Failed to send Telegram message: {e}")


def format_time_ago(dt: datetime) -> str:
    """Format datetime as 'X time ago'"""
    now = datetime.utcnow()
    if dt.tzinfo:
        dt = dt.replace(tzinfo=None)
    
    diff = now - dt
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return f"{int(seconds)}s ago"
    elif seconds < 3600:
        return f"{int(seconds / 60)}m ago"
    elif seconds < 86400:
        return f"{int(seconds / 3600)}h ago"
    else:
        return f"{int(seconds / 86400)}d ago"


# Telegram Bot Commands

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    await update.message.reply_text(
        "🤖 *VaidyaAI Monitoring Bot*\n\n"
        "📊 *Monitoring Commands:*\n"
        "/status - System health & stats\n"
        "/logs [feature] [count] - Recent logs\n"
        "/errors [hours] - Recent errors\n"
        "/models - Active models status\n"
        "/keys - API keys health\n\n"
        "📈 *Analytics Commands:*\n"
        "/usage [hours] - Token usage stats\n"
        "/features - Feature usage breakdown\n"
        "/providers - Provider performance\n\n"
        "🔧 *Utility Commands:*\n"
        "/ping - Check bot status\n"
        "/help - Detailed command help\n"
        "/about - Bot information",
        parse_mode="Markdown"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    await update.message.reply_text(
        "📚 *Detailed Command Help*\n\n"
        "**/status** - System health check\n"
        "Shows: Backend status, DB connection, recent activity\n\n"
        "**/logs [feature] [count]** - Get recent logs\n"
        "• `/logs` - Last 5 logs (all features)\n"
        "• `/logs osce 10` - Last 10 OSCE logs\n"
        "• `/logs clinical 20` - Last 20 clinical logs\n\n"
        "**/errors [hours]** - Get recent errors\n"
        "• `/errors` - Errors from last hour\n"
        "• `/errors 24` - Errors from last 24 hours\n\n"
        "**/models** - Active models status\n"
        "Shows which models are being used\n\n"
        "**/keys** - API keys health\n"
        "Shows key status and failure counts\n\n"
        "**/usage [hours]** - Token usage stats\n"
        "• `/usage` - Last 24 hours\n"
        "• `/usage 168` - Last week\n\n"
        "**/features** - Feature usage breakdown\n"
        "Shows which features are most used\n\n"
        "**/providers** - Provider performance\n"
        "Compare HuggingFace vs OpenRouter\n\n"
        "**/ping** - Check bot status\n"
        "**/about** - Bot information",
        parse_mode="Markdown"
    )


async def ping_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /ping command"""
    await update.message.reply_text("🏓 Pong! Bot is alive and running.")


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command - check system health with real data"""
    await update.message.reply_text("⏳ Checking system status...")
    
    try:
        if not supabase:
            await update.message.reply_text("❌ Database not configured")
            return
        
        # Get recent activity stats
        now = datetime.utcnow()
        hour_ago = now - timedelta(hours=1)
        
        # Count recent logs
        recent_logs = supabase.table("model_usage_logs")\
            .select("*", count="exact")\
            .gte("created_at", hour_ago.isoformat())\
            .execute()
        
        # Count recent errors
        recent_errors = supabase.table("model_usage_logs")\
            .select("*", count="exact")\
            .eq("success", False)\
            .gte("created_at", hour_ago.isoformat())\
            .execute()
        
        # Get last successful call
        last_success = supabase.table("model_usage_logs")\
            .select("created_at, feature")\
            .eq("success", True)\
            .order("created_at", desc=True)\
            .limit(1)\
            .execute()
        
        last_activity = "Never"
        if last_success.data:
            last_time = datetime.fromisoformat(last_success.data[0]["created_at"].replace("Z", "+00:00"))
            minutes_ago = int((now - last_time).total_seconds() / 60)
            last_activity = f"{minutes_ago}m ago ({last_success.data[0]['feature']})"
        
        status_message = (
            "✅ *System Status*\n\n"
            f"*Database:* Connected\n"
            f"*Last Activity:* {last_activity}\n"
            f"*Requests (1h):* {recent_logs.count}\n"
            f"*Errors (1h):* {recent_errors.count}\n"
            f"*Success Rate:* {((recent_logs.count - recent_errors.count) / recent_logs.count * 100) if recent_logs.count > 0 else 100:.1f}%"
        )
        
        await update.message.reply_text(status_message, parse_mode="Markdown")
    
    except Exception as e:
        logger.error(f"Error in status_command: {e}")
        await update.message.reply_text(f"❌ Error checking status: {str(e)[:100]}")


async def logs_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /logs command - get recent logs from database"""
    try:
        if not supabase:
            await update.message.reply_text("❌ Database not configured")
            return
        
        # Parse arguments
        args = context.args
        feature = args[0].lower() if len(args) > 0 else None
        count = min(int(args[1]) if len(args) > 1 else 10, 20)  # Max 20
        
        await update.message.reply_text(f"📋 Fetching last {count} logs{f' for {feature}' if feature else ''}...")
        
        # Query database
        query = supabase.table("model_usage_logs")\
            .select("created_at, feature, model, success, tokens_used")\
            .order("created_at", desc=True)\
            .limit(count)
        
        if feature and feature != "all":
            query = query.eq("feature", feature)
        
        result = query.execute()
        
        if not result.data:
            await update.message.reply_text("📋 No logs found")
            return
        
        # Format logs
        logs_message = f"📋 *Recent Logs{f' ({feature})' if feature else ''}*\n\n"
        
        for i, log in enumerate(result.data, 1):
            created = datetime.fromisoformat(log["created_at"].replace("Z", "+00:00"))
            time_ago = format_time_ago(created)
            status = "✅" if log["success"] else "❌"
            tokens = log.get("tokens_used", 0)
            
            logs_message += f"{i}. {status} {log['feature']} - {time_ago}"
            if tokens:
                logs_message += f" ({tokens} tokens)"
            logs_message += "\n"
        
        await update.message.reply_text(logs_message, parse_mode="Markdown")
    
    except ValueError:
        await update.message.reply_text("❌ Invalid count. Use: `/logs [feature] [count]`", parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in logs_command: {e}")
        await update.message.reply_text(f"❌ Error fetching logs: {str(e)[:100]}")


async def errors_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /errors command - get recent errors from database"""
    try:
        if not supabase:
            await update.message.reply_text("❌ Database not configured")
            return
        
        # Parse arguments
        hours = int(context.args[0]) if context.args else 1
        hours = min(hours, 168)  # Max 1 week
        
        await update.message.reply_text(f"🔍 Fetching errors from last {hours}h...")
        
        # Calculate time range
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        
        # Query errors
        result = supabase.table("model_usage_logs")\
            .select("created_at, feature, model, error_message")\
            .eq("success", False)\
            .gte("created_at", cutoff.isoformat())\
            .order("created_at", desc=True)\
            .limit(10)\
            .execute()
        
        if not result.data:
            await update.message.reply_text(f"✅ No errors in the last {hours}h!")
            return
        
        # Format errors
        errors_message = f"⚠️ *Errors (Last {hours}h)*\n\n*Total:* {len(result.data)}\n\n"
        
        for i, error in enumerate(result.data, 1):
            created = datetime.fromisoformat(error["created_at"].replace("Z", "+00:00"))
            time_ago = format_time_ago(created)
            error_msg = error.get("error_message", "Unknown error")[:50]
            
            errors_message += f"{i}. {error['feature']} - {time_ago}\n"
            errors_message += f"   `{error_msg}`\n\n"
        
        await update.message.reply_text(errors_message, parse_mode="Markdown")
    
    except ValueError:
        await update.message.reply_text("❌ Invalid hours. Use: `/errors [hours]`", parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in errors_command: {e}")
        await update.message.reply_text(f"❌ Error fetching errors: {str(e)[:100]}")


async def models_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /models command - show active models"""
    try:
        if not supabase:
            await update.message.reply_text("❌ Database not configured")
            return
        
        await update.message.reply_text("🤖 Fetching active models...")
        
        # Get models used in last 24 hours
        cutoff = datetime.utcnow() - timedelta(hours=24)
        
        result = supabase.table("model_usage_logs")\
            .select("model, success")\
            .gte("created_at", cutoff.isoformat())\
            .execute()
        
        if not result.data:
            await update.message.reply_text("📊 No model activity in last 24h")
            return
        
        # Count usage per model
        model_stats = {}
        for log in result.data:
            model = log["model"]
            if model not in model_stats:
                model_stats[model] = {"total": 0, "success": 0}
            model_stats[model]["total"] += 1
            if log["success"]:
                model_stats[model]["success"] += 1
        
        # Format message
        models_message = "🤖 *Active Models (24h)*\n\n"
        for model, stats in sorted(model_stats.items(), key=lambda x: x[1]["total"], reverse=True):
            success_rate = (stats["success"] / stats["total"] * 100) if stats["total"] > 0 else 0
            models_message += f"*{model.split('/')[-1]}*\n"
            models_message += f"  Calls: {stats['total']} | Success: {success_rate:.0f}%\n\n"
        
        await update.message.reply_text(models_message, parse_mode="Markdown")
    
    except Exception as e:
        logger.error(f"Error in models_command: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)[:100]}")


async def keys_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /keys command - show API keys health"""
    try:
        if not supabase:
            await update.message.reply_text("❌ Database not configured")
            return
        
        await update.message.reply_text("🔑 Fetching API keys status...")
        
        # Get API keys
        result = supabase.table("api_keys")\
            .select("id, provider, feature, is_active, failure_count, priority")\
            .order("provider")\
            .order("priority", desc=True)\
            .execute()
        
        if not result.data:
            await update.message.reply_text("🔑 No API keys found")
            return
        
        # Group by provider
        by_provider = {}
        for key in result.data:
            provider = key["provider"]
            if provider not in by_provider:
                by_provider[provider] = []
            by_provider[provider].append(key)
        
        # Format message
        keys_message = "🔑 *API Keys Status*\n\n"
        for provider, keys in by_provider.items():
            keys_message += f"*{provider.upper()}*\n"
            active = sum(1 for k in keys if k["is_active"])
            total_failures = sum(k["failure_count"] for k in keys)
            keys_message += f"  Active: {active}/{len(keys)} | Failures: {total_failures}\n\n"
        
        await update.message.reply_text(keys_message, parse_mode="Markdown")
    
    except Exception as e:
        logger.error(f"Error in keys_command: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)[:100]}")


async def usage_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /usage command - show token usage stats"""
    try:
        if not supabase:
            await update.message.reply_text("❌ Database not configured")
            return
        
        hours = int(context.args[0]) if context.args else 24
        hours = min(hours, 168)  # Max 1 week
        
        await update.message.reply_text(f"📊 Calculating usage for last {hours}h...")
        
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        
        result = supabase.table("model_usage_logs")\
            .select("tokens_used, feature, success")\
            .gte("created_at", cutoff.isoformat())\
            .execute()
        
        if not result.data:
            await update.message.reply_text(f"📊 No usage data for last {hours}h")
            return
        
        # Calculate stats
        total_tokens = sum(log.get("tokens_used", 0) for log in result.data)
        total_calls = len(result.data)
        successful_calls = sum(1 for log in result.data if log["success"])
        
        # Tokens by feature
        by_feature = {}
        for log in result.data:
            feature = log["feature"]
            tokens = log.get("tokens_used", 0)
            if feature not in by_feature:
                by_feature[feature] = 0
            by_feature[feature] += tokens
        
        usage_message = f"📊 *Usage Stats ({hours}h)*\n\n"
        usage_message += f"*Total Tokens:* {total_tokens:,}\n"
        usage_message += f"*Total Calls:* {total_calls}\n"
        usage_message += f"*Success Rate:* {(successful_calls/total_calls*100) if total_calls > 0 else 0:.1f}%\n\n"
        usage_message += "*By Feature:*\n"
        
        for feature, tokens in sorted(by_feature.items(), key=lambda x: x[1], reverse=True):
            usage_message += f"  {feature}: {tokens:,} tokens\n"
        
        await update.message.reply_text(usage_message, parse_mode="Markdown")
    
    except ValueError:
        await update.message.reply_text("❌ Invalid hours. Use: `/usage [hours]`", parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in usage_command: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)[:100]}")


async def features_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /features command - show feature usage breakdown"""
    try:
        if not supabase:
            await update.message.reply_text("❌ Database not configured")
            return
        
        await update.message.reply_text("📈 Analyzing feature usage...")
        
        cutoff = datetime.utcnow() - timedelta(hours=24)
        
        result = supabase.table("model_usage_logs")\
            .select("feature, success")\
            .gte("created_at", cutoff.isoformat())\
            .execute()
        
        if not result.data:
            await update.message.reply_text("📈 No feature usage in last 24h")
            return
        
        # Count by feature
        feature_stats = {}
        for log in result.data:
            feature = log["feature"]
            if feature not in feature_stats:
                feature_stats[feature] = {"total": 0, "success": 0}
            feature_stats[feature]["total"] += 1
            if log["success"]:
                feature_stats[feature]["success"] += 1
        
        features_message = "📈 *Feature Usage (24h)*\n\n"
        for feature, stats in sorted(feature_stats.items(), key=lambda x: x[1]["total"], reverse=True):
            success_rate = (stats["success"] / stats["total"] * 100) if stats["total"] > 0 else 0
            features_message += f"*{feature.upper()}*\n"
            features_message += f"  Calls: {stats['total']} | Success: {success_rate:.0f}%\n\n"
        
        await update.message.reply_text(features_message, parse_mode="Markdown")
    
    except Exception as e:
        logger.error(f"Error in features_command: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)[:100]}")


async def providers_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /providers command - compare provider performance"""
    try:
        if not supabase:
            await update.message.reply_text("❌ Database not configured")
            return
        
        await update.message.reply_text("🔄 Comparing providers...")
        
        cutoff = datetime.utcnow() - timedelta(hours=24)
        
        result = supabase.table("model_usage_logs")\
            .select("provider, success, tokens_used")\
            .gte("created_at", cutoff.isoformat())\
            .execute()
        
        if not result.data:
            await update.message.reply_text("🔄 No provider data in last 24h")
            return
        
        # Stats by provider
        provider_stats = {}
        for log in result.data:
            provider = log.get("provider", "unknown")
            if provider not in provider_stats:
                provider_stats[provider] = {"total": 0, "success": 0, "tokens": 0}
            provider_stats[provider]["total"] += 1
            if log["success"]:
                provider_stats[provider]["success"] += 1
            provider_stats[provider]["tokens"] += log.get("tokens_used", 0)
        
        providers_message = "🔄 *Provider Performance (24h)*\n\n"
        for provider, stats in sorted(provider_stats.items(), key=lambda x: x[1]["total"], reverse=True):
            success_rate = (stats["success"] / stats["total"] * 100) if stats["total"] > 0 else 0
            providers_message += f"*{provider.upper()}*\n"
            providers_message += f"  Calls: {stats['total']}\n"
            providers_message += f"  Success: {success_rate:.0f}%\n"
            providers_message += f"  Tokens: {stats['tokens']:,}\n\n"
        
        await update.message.reply_text(providers_message, parse_mode="Markdown")
    
    except Exception as e:
        logger.error(f"Error in providers_command: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)[:100]}")


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /about command - bot information"""
    about_message = (
        "ℹ️ *VaidyaAI Monitoring Bot*\n\n"
        "*Version:* 2.0.0\n"
        "*Platform:* HuggingFace Spaces\n"
        "*Database:* Supabase\n"
        "*Features:* Real-time monitoring, analytics, alerts\n\n"
        "*Commands:* /help for full list\n"
        "*Status:* /status for system health\n\n"
        "Built with ❤️ for VaidyaAI"
    )
    await update.message.reply_text(about_message, parse_mode="Markdown")


async def run_bot():
    """Run the Telegram bot with polling"""
    global telegram_app
    
    try:
        logger.info("Starting Telegram bot...")
        
        # Build application
        telegram_app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        
        # Add command handlers
        telegram_app.add_handler(CommandHandler("start", start_command))
        telegram_app.add_handler(CommandHandler("help", help_command))
        telegram_app.add_handler(CommandHandler("ping", ping_command))
        telegram_app.add_handler(CommandHandler("about", about_command))
        telegram_app.add_handler(CommandHandler("status", status_command))
        telegram_app.add_handler(CommandHandler("logs", logs_command))
        telegram_app.add_handler(CommandHandler("errors", errors_command))
        telegram_app.add_handler(CommandHandler("models", models_command))
        telegram_app.add_handler(CommandHandler("keys", keys_command))
        telegram_app.add_handler(CommandHandler("usage", usage_command))
        telegram_app.add_handler(CommandHandler("features", features_command))
        telegram_app.add_handler(CommandHandler("providers", providers_command))
        
        logger.info("Initializing bot...")
        await telegram_app.initialize()
        await telegram_app.start()
        
        logger.info("Starting polling...")
        await telegram_app.updater.start_polling(drop_pending_updates=True)
        
        logger.info("✅ Bot is now running and polling for updates!")
        
        # Keep running
        while True:
            await asyncio.sleep(1)
        
    except asyncio.CancelledError:
        logger.info("Bot polling cancelled")
        raise
    except Exception as e:
        logger.error(f"Error in run_bot(): {e}", exc_info=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for FastAPI"""
    global bot_task
    
    logger.info("Starting bot in background...")
    
    # Start bot in background task
    bot_task = asyncio.create_task(run_bot())
    
    logger.info(f"Bot server started on port {BOT_WEBHOOK_PORT}")
    
    yield
    
    logger.info("Shutting down bot...")
    
    # Stop bot
    if bot_task:
        bot_task.cancel()
        try:
            await bot_task
        except asyncio.CancelledError:
            pass
    
    if telegram_app:
        try:
            await telegram_app.updater.stop()
            await telegram_app.stop()
            await telegram_app.shutdown()
            logger.info("Bot stopped successfully")
        except Exception as e:
            logger.error(f"Error stopping bot: {e}")


# FastAPI app with lifespan
app = FastAPI(lifespan=lifespan)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "ok",
        "service": "VaidyaAI Telegram Bot",
        "bot_running": telegram_app is not None,
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "bot_initialized": telegram_app is not None,
        "polling": telegram_app is not None and telegram_app.running,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/webhook")
async def receive_webhook(request: Request):
    """Receive webhooks from VaidyaAI backend"""
    try:
        payload = await request.json()
        event = payload.get("event", "notification")
        
        # Format message based on event type
        if event == "model_timeout":
            message = (
                f"🔴 *Model Timeout*\n\n"
                f"*Feature:* {payload.get('feature')}\n"
                f"*Model:* `{payload.get('model')}`\n"
                f"*Timeout:* {payload.get('timeout_seconds')}s\n"
                f"*Time:* {payload.get('timestamp')}"
            )
        
        elif event == "api_key_failure":
            message = (
                f"❌ *API Key Failure*\n\n"
                f"*Provider:* {payload.get('provider')}\n"
                f"*Feature:* {payload.get('feature')}\n"
                f"*Key ID:* `{payload.get('key_id', 'N/A')[:8]}...`\n"
                f"*Error:* {payload.get('error', 'Unknown')[:200]}"
            )
        
        elif event == "fallback":
            message = (
                f"🔄 *Fallback Triggered*\n\n"
                f"*Provider:* {payload.get('provider')}\n"
                f"*Feature:* {payload.get('feature')}\n"
                f"*From:* `{payload.get('from_key_id')}`\n"
                f"*To:* `{payload.get('to_key_id')}`"
            )
        
        else:
            message = f"📢 *{event.replace('_', ' ').title()}*\n\n{payload}"
        
        await send_telegram_message(message)
        
        return {"status": "ok"}
    
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=BOT_WEBHOOK_PORT)
