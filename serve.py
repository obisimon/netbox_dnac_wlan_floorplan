"""Production entry point: serves the app via waitress (pure-Python WSGI).

Run from the project root:
    python3 serve.py
or via the systemd unit (see deploy/).
"""
import os

from waitress import serve

import app

if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    threads = int(os.environ.get("WAITRESS_THREADS", "4"))
    serve(app.app, host=host, port=port, threads=threads)
