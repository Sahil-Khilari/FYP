"""Start the RenalSense server.

    python backend/run.py            website and API on http://localhost:8000
    python backend/run.py --reload   restart automatically when backend code changes

The website is served from frontend/dist (build it with `npm run build` in frontend/).
"""
import argparse
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Start the RenalSense server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()
    print(f"RenalSense is running at http://localhost:{args.port}  (press Ctrl+C to stop)", flush=True)
    uvicorn.run("renalsense.main:get_app", factory=True, host=args.host, port=args.port, reload=args.reload,
                app_dir=str(Path(__file__).resolve().parent))
