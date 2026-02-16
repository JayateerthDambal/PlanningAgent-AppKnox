"""
Start the FastAPI server — just run: python start_api.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent

def main() -> None:
    venv_uvicorn = ROOT / ".venv" / "bin" / "uvicorn"
    uvicorn = str(venv_uvicorn) if venv_uvicorn.exists() else "uvicorn"

    cmd = [
        uvicorn,
        "api.app:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload",
        "--reload-dir", "api",
        "--reload-dir", "app",
    ]

    print(f"[INFO] Starting API server at http://localhost:8000")
    print(f"[INFO] Docs at http://localhost:8000/docs")
    print(f"[INFO] Press Ctrl+C to stop\n")

    try:
        subprocess.run(cmd, cwd=ROOT, check=True)
    except KeyboardInterrupt:
        print("\n[INFO] Server stopped.")
        sys.exit(0)

if __name__ == "__main__":
    main()
