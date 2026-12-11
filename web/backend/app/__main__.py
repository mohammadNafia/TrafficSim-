"""Start the API (and the built frontend, if web/frontend/dist exists).

    python -m app [--host 127.0.0.1] [--port 8000]
"""

import argparse

import uvicorn


def main():
    parser = argparse.ArgumentParser(description="TrafficSim web server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()
    uvicorn.run("app.main:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
