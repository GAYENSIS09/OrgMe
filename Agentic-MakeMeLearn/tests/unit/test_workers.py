from __future__ import annotations

from celery.schedules import crontab

import app.workers.tasks  # noqa: F401 - registers tasks on the Celery app
from app.workers.celery_app import celery_app
from app.workers.schedules import celery_app as configured_app


def test_celery_app_registers_tasks_and_beat_schedule() -> None:
    assert celery_app.main == "agentic_make_me_learn"
    assert configured_app is celery_app
    schedule = configured_app.conf.beat_schedule
    assert set(schedule) == {
        "drain-outbox-every-30s",
        "send-due-reminders-every-minute",
        "send-motivation-daily",
        "purge-old-audit-events-daily",
    }
    assert schedule["drain-outbox-every-30s"] == {
        "task": "app.workers.tasks.process_outbox_batch",
        "schedule": 30.0,
    }
    assert schedule["send-due-reminders-every-minute"] == {
        "task": "app.workers.tasks.send_due_reminders",
        "schedule": 60.0,
    }
    motivation = configured_app.conf.beat_schedule["send-motivation-daily"]
    assert motivation["task"] == "app.workers.tasks.send_motivation"
    assert isinstance(motivation["schedule"], crontab)
    assert motivation["schedule"].hour == {8}
    assert motivation["schedule"].minute == {0}
    purge = configured_app.conf.beat_schedule["purge-old-audit-events-daily"]
    assert purge["task"] == "app.workers.tasks.purge_old_audit_events"
    assert isinstance(purge["schedule"], crontab)
    assert purge["schedule"].hour == {3}
    assert purge["schedule"].minute == {30}
    expected = {
        "app.workers.tasks.process_outbox_batch",
        "app.workers.tasks.generate_roadmap",
        "app.workers.tasks.schedule_roadmap",
        "app.workers.tasks.send_due_reminders",
        "app.workers.tasks.send_motivation",
        "app.workers.tasks.purge_old_audit_events",
        "app.workers.tasks.enqueue_document_analysis",
    }
    assert expected.issubset(set(celery_app.tasks))
