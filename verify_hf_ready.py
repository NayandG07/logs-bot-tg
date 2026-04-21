"""
Verify that the bot is ready for HuggingFace Spaces deployment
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

def main():
    print("=" * 60)
    print("  Verifying HuggingFace Spaces Deployment Readiness")
    print("=" * 60)
    
    all_good = True
    
    # Check required files for HF Spaces
    print("\n📁 Required Files for HuggingFace Spaces:")
    all_good &= check_file_exists("bot.py")
    all_good &= check_file_exists("requirements.txt")
    all_good &= check_file_exists("Dockerfile")
    all_good &= check_file_exists("README.md")
    all_good &= check_file_exists(".dockerignore")
    
    # Check that Render files are removed
    print("\n🗑️  Render Files (should be removed):")
    render_yaml = Path("render.yaml").exists()
    runtime_txt = Path("runtime.txt").exists()
    if not render_yaml:
        print("✅ render.yaml removed")
    else:
        print("⚠️ render.yaml still exists (should be removed)")
    
    if not runtime_txt:
        print("✅ runtime.txt removed")
    else:
        print("⚠️ runtime.txt still exists (should be removed)")
    
    # Check README has HF metadata
    print("\n📝 README.md Metadata:")
    if Path("README.md").exists():
        with open("README.md") as f:
            content = f.read()
            if "---" in content and "sdk: docker" in content:
                print("✅ HuggingFace metadata present")
            else:
                print("❌ Missing HuggingFace metadata (needs frontmatter)")
                all_good = False
    
    # Check Dockerfile
    print("\n🐳 Dockerfile:")
    if Path("Dockerfile").exists():
        with open("Dockerfile") as f:
            content = f.read()
            if "FROM python" in content and "CMD" in content:
                print("✅ Dockerfile looks good")
            else:
                print("❌ Dockerfile incomplete")
                all_good = False
    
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
    
    # Environment variables reminder
    print("\n🔐 Environment Variables (Set in HF Spaces Secrets):")
    print("⚠️  Remember to set these in HuggingFace Space settings:")
    print("    - TELEGRAM_BOT_TOKEN")
    print("    - TELEGRAM_CHAT_ID")
    print("    - BACKEND_URL (optional)")
    
    # Final verdict
    print("\n" + "=" * 60)
    if all_good:
        print("✅ ALL CHECKS PASSED - READY FOR HUGGINGFACE SPACES!")
        print("\nNext steps:")
        print("1. Create new Space at https://huggingface.co/spaces")
        print("2. Select 'Docker' as SDK")
        print("3. Upload these files to your Space")
        print("4. Set secrets in Space settings")
        print("5. Wait for build (~2-3 minutes)")
        print("\nSee HF_DEPLOYMENT.md for detailed steps.")
    else:
        print("❌ SOME CHECKS FAILED - FIX ISSUES BEFORE DEPLOYING")
        print("\nFix the issues marked with ❌ above.")
    print("=" * 60)
    
    return 0 if all_good else 1

if __name__ == "__main__":
    sys.exit(main())
