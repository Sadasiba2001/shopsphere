import os

timeout = int(os.environ.get("GUNICORN_TIMEOUT", "60"))
