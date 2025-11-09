
Combined project: Ey Tech (main) + info-agent-v2 integrated.

How to run:
1. Install dependencies:
   pip install -r requirements_merged.txt

2A (preferred): If info-agent exposes an HTTP server, start it separately and set:
   export INFO_AGENT_URL=http://127.0.0.1:8000
   Then run:
   python app.py

2B (fallback): If you don't run a server, the combined project will try to import functions directly from the
packaged info_agent_v2 code under integrations/info_agent_v2. Ensure PYTHONPATH includes the project root if needed.

Notes:
- app.py was automatically patched to import integrations.info_agent_v2_client.perform_task.
- Check integrations/info_agent_v2 for the original info-agent code.


## Optional: start both services with start_all.py

A convenience script `start_all.py` is included to try to start the info-agent server (if present)
and then run the Ey Tech app. Usage:

```
python start_all.py
```

The script will attempt to run the info-agent using `uvicorn` (if it looks like a FastAPI app)
or `python app.py` otherwise. It waits a few seconds and then runs `app.py` for Ey Tech.

