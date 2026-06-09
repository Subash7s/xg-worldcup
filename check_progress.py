"""
check_progress.py - Run this to see data download progress
"""
import requests
import time

print("=" * 55)
print("  World Cup xG Data — Download Progress")
print("=" * 55)

while True:
    try:
        r = requests.get("http://localhost:8000/api/loading-status", timeout=5).json()
        status   = r.get("status", "?")
        progress = r.get("progress", 0)
        message  = r.get("message", "")
        bar_len  = 40
        filled   = int(bar_len * progress / 100)
        bar      = "█" * filled + "░" * (bar_len - filled)
        print(f"\r  [{bar}] {progress:3d}%  {message[:45]:<45}", end="", flush=True)
        if status == "done":
            print("\n\n  ✅ All data loaded! Open http://localhost:8501")
            break
        elif status == "error":
            print(f"\n\n  ❌ Error: {message}")
            break
    except Exception as e:
        print(f"\r  Waiting for backend... ({e})", end="")
    time.sleep(8)
