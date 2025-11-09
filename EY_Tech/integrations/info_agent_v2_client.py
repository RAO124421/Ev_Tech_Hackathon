
"""
Auto-generated API client to call the info_agent_v2 service.
This client assumes the info-agent can be run as a separate process (server) exposing HTTP endpoints,
or that its functions can be invoked by importing modules (fallback).
"""

import requests
import importlib
import subprocess
import sys
import os
from pathlib import Path
import time

BASE_URL = os.environ.get("INFO_AGENT_URL", "http://127.0.0.1:8000")

def call_endpoint(path, method="GET", json=None, params=None, timeout=10):
    url = BASE_URL.rstrip("/") + "/" + path.lstrip("/")
    try:
        resp = requests.request(method, url, json=json, params=params, timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        raise RuntimeError(f"HTTP call to info-agent failed: {e}")

# Fallback: try to import a known function from the packaged info_agent
def import_fallback(func_path):
    try:
        module_name, func_name = func_path.rsplit(".",1)
        sys.path.insert(0, str(Path(__file__).parent/"info_agent_v2"))
        mod = importlib.import_module(module_name)
        return getattr(mod, func_name)
    except Exception as e:
        raise RuntimeError(f"Fallback import failed: {e}")

# Example wrapper
def perform_task(payload):
    """
    Tries HTTP API first, falls back to local import.
    """
    try:
        return call_endpoint("/perform_task", method="POST", json=payload)
    except Exception:
        # try fallback
        try:
            fn = import_fallback("main.perform_task")
            return fn(payload)
        except Exception as e:
            return {"error": "both http and import failed", "details": str(e)}
