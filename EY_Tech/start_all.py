#!/usr/bin/env python3
"""Start script to run info-agent (if present) and then Ey Tech's app.py.

Behavior:
- Attempts to locate an info-agent app file under integrations/info_agent_v2 and start it as a subprocess.
- If the info-agent appears to be FastAPI (has "uvicorn" import or "main:app"), tries to run with uvicorn.
- Falls back to running `python <path>/app.py` for the info-agent.
- Waits a few seconds for the server to come up, then runs Ey Tech's app.py in the foreground.
- Use Ctrl+C to stop both processes.

Note: This script does not create daemonization or robust health checks. It's a convenience dev tool.
"""
import os, subprocess, time, sys, signal
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
EY_APP = Path("/mnt/data/ey_tech/Ey Tech/app.py").resolve()

# locate info-agent app file
info_agent_root = ROOT / "integrations" / "info_agent_v2"
candidate = None
for p in info_agent_root.rglob("app.py"):
    candidate = p
    break

proc = None
try:
    if candidate and candidate.exists():
        print("Found info-agent app at", candidate)
        # Try to start with uvicorn if available
        uvicorn_cmd = None
        # If there's a pyproject or requirements that includes uvicorn, try uvicorn
        if any("uvicorn" in (f.read_text().lower()) for f in info_agent_root.glob("**/*") if f.is_file() and f.suffix in (".txt",".py","")):
            # attempt uvicorn with module path
            # we will attempt to run `python -m uvicorn app:app --host 127.0.0.1 --port 8000`
            uvicorn_cmd = [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8000"]
        if uvicorn_cmd:
            print("Starting info-agent with uvicorn command:", " ".join(uvicorn_cmd))
            proc = subprocess.Popen(uvicorn_cmd, cwd=candidate.parent, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        else:
            # fallback to running python app.py
            print("Starting info-agent with python:", sys.executable, candidate)
            proc = subprocess.Popen([sys.executable, str(candidate)], cwd=candidate.parent, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        # give it some time to start
        print("Waiting 3 seconds for info-agent to start...")
        time.sleep(3)
    else:
        print("No info-agent app.py found; skipping server start. Relying on fallback import mode.")

    print("Starting Ey Tech app:", EY_APP)
    # Run Ey Tech app in the foreground (block). It will use INFO_AGENT_URL or fallback import.
    os.execv(sys.executable, [sys.executable, str(EY_APP)])
except KeyboardInterrupt:
    print("Interrupted, terminating subprocesses...")
    if proc:
        proc.terminate()
    raise
except Exception as e:
    print("Error starting services:", e)
    if proc:
        proc.terminate()
    raise
