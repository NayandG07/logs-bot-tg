"""
Verify that the bot is ready for Render deployment
"""
import os
import sys
from pathlib import Path

def check_file_exists(filename, required=True):
    """Check if a file exists"""
    exists = Path(filename).exists()
    status = "✅" if exists else ("❌" if required else "⚠️")
    print(f"{status} {filename}")
    return exists

def check_env_var(var_name):
    """Check if environment variable is set"""
    value = os.getenv(var_name)
    exists = value is not None and value != ""
    status = "✅" if exists else "❌"
    masked = f"{value[:8]}..." if exists and len(value) > 8 else value
    print(f"{status} {var_name} = {masked if exists else 'NOT SET'}")
    return exists

def main():
    print("=" * 60)
    print("  Verifying Telegram Bot Deployment Readiness")
    print("=" * 60)
    
    all_good = True
    
    # Check required files
    print("\n📁 Required Files:")
    all_good &= check_file_exists("bot.py")
    all_good &= check_file_exists("requirements.txt")
    all_good &= check_file_exists("render.yaml")
    all_good &= check_file_exists("runtime.txt")
    all_good &= check_file_exists(".gitignore")
    
    # Check documentation
    print("\n📚 Documentation:")
    check_file_exists("README.md", required=False)
    check_file_exists("DEPLOYMENT.md", required=False)
    check_file_exists("DEPLOY_CHECKLIST.md", required=False)
    
    # Check environment variables (local)
    print("\n🔐 Environment Variables (Local .env):")
    from dotenv import load_dotenv
    load_dotenv()
    
    all_good &= check_env_var("TELEGRAM_BOT_TOKEN")
    all_good &= check_env_var("TELEGRAM_CHAT_ID")
    check_env_var("BACKEND_URL")
    
    # Check Python version
    print("\n🐍 Python Version:")
    py_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 11):
        print(f"✅ Python {py_version} (compatible)")
    else:
        print(f"⚠️ Python {py_version} (recommend 3.11+)")
    
    # Check dependencies
    print("\n📦 Dependencies:")
    try:
        import telegram
        print(f"✅ python-telegram-bot {telegram.__version__}")
    except ImportError:
        print("❌ python-telegram-bot not installed")
        all_good = False
    
    try:
        import fastapi
        print(f"✅ fastapi {fastapi.__version__}")
    except ImportError:
        print("❌ fastapi not installed")
        all_good = False
    
    try:
        import uvicorn
        print(f"✅ uvicorn installed")
    except ImportError:
        print("❌ uvicorn not installed")
        all_good = False
    
    # Check .env is in .gitignore
    print("\n🔒 Security:")
    if Path(".gitignore").exists():
        with open(".gitignore") as f:
            gitignore = f.read()
            if ".env" in gitignore:
                print("✅ .env is in .gitignore (secrets protected)")
            else:
                print("⚠️ .env not in .gitignore (add it!)")
    
    # Final verdict
    print("\n" + "=" * 60)
    if all_good:
        print("✅ ALL CHECKS PASSED - READY TO DEPLOY!")
        print("\nNext steps:")
        print("1. Push to GitHub: git push origin main")
        print("2. Deploy on Render: https://dashboard.render.com")
        print("3. Add environment variables in Render dashboard")
        print("4. Update backend TELEGRAM_WEBHOOK_URL")
        print("\nSee DEPLOY_CHECKLIST.md for detailed steps.")
    else:
        print("❌ SOME CHECKS FAILED - FIX ISSUES BEFORE DEPLOYING")
        print("\nFix the issues marked with ❌ above.")
    print("=" * 60)
    
    return 0 if all_good else 1

if __name__ == "__main__":
    sys.exit(main())
