"""Periodic task declarations for Celery Beat."""

from __future__ import annotations

from celery.schedules import crontab

from app.workers.celery_app import celery_app

celery_app.conf.beat_schedule = {
    "drain-outbox-every-30s": {
        "task": "app.workers.tasks.process_outbox_batch",
        "schedule": 30.0,
    },
    "send-due-reminders-every-minute": {
        "task": "app.workers.tasks.send_due_reminders",
        "schedule": 60.0,
    },
    "send-motivation-daily": {
        "task": "app.workers.tasks.send_motivation",
        "schedule": crontab(hour=8, minute=0),
    },
    "purge-old-audit-events-daily": {
        "task": "app.workers.tasks.purge_old_audit_events",
        "schedule": crontab(hour=3, minute=30),
    },
}

__all__ = ["celery_app"]
