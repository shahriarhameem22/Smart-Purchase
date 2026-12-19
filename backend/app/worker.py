"""The background worker:  python -m app.worker        (runs forever)
                           python -m app.worker once   (runs one round)"""
import logging
import sys
import time

from .config import get_settings
from .jobs import run_all

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)

if __name__ == "__main__":
    while True:
        try:
            run_all()
        except Exception:
            logging.exception("This round failed; trying again next time")
        if "once" in sys.argv:
            break
        time.sleep(get_settings().worker_interval_minutes * 60)
