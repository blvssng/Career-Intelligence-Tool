"""Start the Streamlit app and verify its health endpoint for CI."""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
ENV = os.environ.copy()
ENV.pop("DATABASE_URL", None)
command = [
    sys.executable, "-m", "streamlit", "run", "app.py",
    "--server.headless=true", "--server.address=127.0.0.1",
    "--server.port=8501", "--browser.gatherUsageStats=false",
]
process = subprocess.Popen(command, cwd=ROOT, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
try:
    for _ in range(45):
        if process.poll() is not None:
            raise RuntimeError(f"Streamlit exited early with code {process.returncode}")
        try:
            with urlopen("http://127.0.0.1:8501/_stcore/health", timeout=2) as response:
                if response.status == 200:
                    print("Streamlit health check passed")
                    break
        except (URLError, TimeoutError, OSError):
            time.sleep(1)
    else:
        raise RuntimeError("Streamlit health endpoint did not become ready")
finally:
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
