"""Run with python -m app.tasks.worker. One bounded job at a time."""
import logging
import signal
import time

from sqlalchemy.orm import Session

from app.database.session import get_engine
from app.system.monitor import pulse
from app.tasks.service import claim, execute_claim

log = logging.getLogger("javarchive.worker")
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
                pulse(db, 'worker')
                claimed = claim(db)
                if claimed:
                    execute_claim(db, *claimed)
                else:
                    time.sleep(2)
        except Exception:
            log.warning("Worker iteration failed; retrying database access")
            time.sleep(5)


if __name__ == "__main__":
    main()
