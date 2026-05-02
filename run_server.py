import sys
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
    print(f"[INFO] Added to Python path: {SCRIPT_DIR}")

print("=" * 60)
print("SmartPantry AI API Server")
print("=" * 60)
print(f"Script location: {SCRIPT_DIR}")
print(f"Python: {sys.executable}")
print()

print("[INFO] Verifying imports...")
try:
    from app.main import app
    print(f"[OK] Successfully loaded app: {app.title} v{app.version}")
except ImportError as e:
    print(f"[ERROR] Failed to import app: {e}")
    print()
    print("Possible solutions:")
    print(f"  1. Run this script from: {SCRIPT_DIR}")
    print("  2. Or install the package: pip install -e .")
    print(f"  3. Or set PYTHONPATH: set PYTHONPATH={SCRIPT_DIR}")
    sys.exit(1)

print()
print("API Documentation will be available at:")
print("  Swagger UI:  http://localhost:8000/docs")
print("  ReDoc:       http://localhost:8000/redoc")
print()
print("Press Ctrl+C to stop the server")
print("=" * 60)
print()

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        reload_dirs=[os.path.join(SCRIPT_DIR, "app")],
    )
