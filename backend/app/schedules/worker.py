"""Independent scheduler; never performs provider execution itself."""
import logging
import signal
import time

from sqlalchemy.orm import Session

from app.database.session import get_engine
from app.system.monitor import pulse
from app.schedules.service import dispatch_due

stopping = False


def stop(*_):
    global stopping
    stopping = True


def main():
    logging.basicConfig(level=logging.INFO)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while not stopping:
        try:
            with Session(get_engine()) as db:
                pulse(db, 'scheduler')
                dispatch_due(db)
        except Exception:
            logging.warning("Scheduler iteration failed")
        time.sleep(5)


if __name__ == "__main__":
    main()
