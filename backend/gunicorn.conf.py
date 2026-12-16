import os


def _positive_int(name, default):
    value = int(os.environ.get(name, "").strip() or default)
    if value < 1:
        raise ValueError(f"{name} must be 1 or more.")
    return value


timeout = _positive_int("GUNICORN_TIMEOUT", 60)
workers = _positive_int("GUNICORN_WORKERS", os.environ.get("WEB_CONCURRENCY", "").strip() or 2)
threads = _positive_int("GUNICORN_THREADS", 4)
worker_class = "gthread"
