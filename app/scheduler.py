"""The every-minute closing job (docs/04 sections 1 and 7.2).

APScheduler runs inside the web process. gunicorn has one worker, so there is
exactly one scheduler; the job is still safe if a second copy ever runs.
The scheduler starts on the first web request, not at import, so CLI commands
(flask init-db, set-demo-passwords) and tests never start it. On Railway the
health check is that first request.
"""

import logging
import threading

from apscheduler.schedulers.background import BackgroundScheduler

log = logging.getLogger("app.scheduler")
_started = False
_start_lock = threading.Lock()


def _job(app):
    from app.db import connect
    from app.services.closing import run_close_job

    with app.app_context():
        conn = connect(app.config["DATABASE"])
        try:
            run_close_job(conn=conn)
        except Exception:
            log.exception("CLOSE_JOB failed")
        finally:
            conn.close()


def start(app):
    global _started
    with _start_lock:
        if _started:
            return
        scheduler = BackgroundScheduler(timezone="UTC", daemon=True)
        scheduler.add_job(_job, "interval", seconds=60, args=[app], id="close_auctions",
                          max_instances=1, coalesce=True, misfire_grace_time=30)
        scheduler.start()
        _started = True
        log.info("SCHEDULER started: closing job every 60 seconds")
        _job(app)  # catch up at once after a deploy or restart


def init_app(app):
    if not app.config.get("SCHEDULER_ENABLED") or app.testing:
        return

    @app.before_request
    def _start_scheduler():
        if not _started:
            threading.Thread(target=start, args=(app,), daemon=True).start()
