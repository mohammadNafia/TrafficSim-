"""One-command start for the TrafficSim web app (Windows, macOS and Linux).

    python start.py              # install what is missing, build the frontend once, serve on :8000
    python start.py --rebuild    # rebuild the frontend first
    python start.py --dev        # API on :8000 + Vite dev server on :5173 (hot reload)
    python start.py --port 9000 --host 0.0.0.0

Needs Python 3.10+ and Node.js 20+ (only to build the frontend).
"""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent
BACKEND = WEB / "backend"
FRONTEND = WEB / "frontend"


def run(cmd: list[str], cwd: Path) -> None:
    print(f"> {' '.join(cmd)}  (in {cwd.relative_to(WEB.parent)})", flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def npm() -> str:
    exe = shutil.which("npm") or shutil.which("npm.cmd")
    if not exe:
        sys.exit("Node.js / npm was not found. Install Node.js 20+ from https://nodejs.org and try again.")
    return exe


def ensure_backend() -> None:
    missing = [m for m in ("fastapi", "uvicorn", "pydantic") if importlib.util.find_spec(m) is None]
    if missing:
        run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], BACKEND)


def ensure_frontend(build: bool) -> None:
    if not (FRONTEND / "node_modules").exists():
        run([npm(), "ci" if (FRONTEND / "package-lock.json").exists() else "install"], FRONTEND)
    if build:
        run([npm(), "run", "build"], FRONTEND)


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the TrafficSim web app")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--rebuild", action="store_true", help="rebuild the frontend")
    parser.add_argument("--dev", action="store_true", help="run the Vite dev server too")
    args = parser.parse_args()

    ensure_backend()
    api = [sys.executable, "-m", "app", "--host", args.host, "--port", str(args.port)]

    if args.dev:
        ensure_frontend(build=False)
        server = subprocess.Popen(api + ["--reload"], cwd=BACKEND)
        print("\nAPI: http://%s:%d   App (dev): http://127.0.0.1:5173\n" % (args.host, args.port), flush=True)
        try:
            subprocess.run([npm(), "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173"], cwd=FRONTEND)
        finally:
            server.terminate()
        return

    ensure_frontend(build=args.rebuild or not (FRONTEND / "dist" / "index.html").exists())
    print(f"\nOpen http://{args.host}:{args.port}  (Ctrl+C to stop)\n", flush=True)
    try:
        subprocess.run(api, cwd=BACKEND)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
