from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pymupdf
from fastapi.testclient import TestClient

from app.api.v1.dependencies import (
    get_activity_note_service,
    get_agent_service,
    get_learning_designer,
)
from app.backends.filesystem_backend import FilesystemBackend
from app.core.config import Settings, get_settings
from app.core.security import get_current_user_id
from app.db.session import get_db_session
from app.main import app
from app.services.agent_service import AgentService
from app.services.activity_note_service import ActivityNoteService
from app.services.learning_designer_service import LearningDesignerService

_DESIGN_JSON = """{
  "title": "Parcours API",
  "summary": "Parcours généré par le modèle pour le test API.",
  "modules": [
    {
      "title": "Module 1",
      "objectives": ["Objectif API"],
      "prerequisites": [],
      "activities": [
        {
          "title": "Activité 1",
          "activity_type": "reading",
          "estimated_minutes": 30,
          "objectives": ["Lire"],
          "strategy_tags": [],
          "resource_id": null
        },
        {
          "title": "Activité 2",
          "activity_type": "practice",
          "estimated_minutes": 30,
          "objectives": ["Pratiquer"],
          "strategy_tags": [],
          "resource_id": null
        }
      ]
    }
  ]
}"""

def _client(session, user_id: str, settings: Settings, fake_model) -> TestClient:
    async def override_session():
        yield session

    async def override_user() -> str:
        return user_id

    def override_settings() -> Settings:
        return settings

    def override_agent_service() -> AgentService:
        return AgentService(
            session,
            user_id,
            FilesystemBackend(settings.storage_local_root),
            settings,
            model=fake_model("Bonjour, je peux vous aider avec votre parcours."),
        )

    def override_learning_designer() -> LearningDesignerService:
        return LearningDesignerService(
            session, user_id, model=fake_model(_DESIGN_JSON)
        )

    app.dependency_overrides[get_db_session] = override_session
    app.dependency_overrides[get_current_user_id] = override_user
    app.dependency_overrides[get_settings] = override_settings
    app.dependency_overrides[get_agent_service] = override_agent_service
    app.dependency_overrides[get_learning_designer] = override_learning_designer
    app.dependency_overrides[get_activity_note_service] = lambda: ActivityNoteService(
        session, user_id
    )
    return TestClient(app)


def test_rest_flow_is_user_scoped(session, user, settings, fake_model):
    client = _client(session, user.id, settings, fake_model)
    try:
        registered = client.post(
            "/api/v1/users/register",
            json={
                "email": f"api-{uuid4().hex}@example.test",
                "full_name": "API User",
                "profile": {"academic_level": "master"},
            },
        )
        assert registered.status_code == 201, registered.text

        goal = client.post(
            "/api/v1/goals",
            json={
                "domain": "habit",
                "title": "Lire 20 minutes par jour",
                "priority": 8,
            },
        )
        assert goal.status_code == 201, goal.text
        goal_id = goal.json()["id"]

        goals = client.get("/api/v1/goals")
        assert goals.status_code == 200
        assert any(item["id"] == goal_id for item in goals.json())

        pdf_document = pymupdf.open()
        pdf_page = pdf_document.new_page()
        pdf_page.insert_text((72, 90), "API generated document")
        pdf = pdf_document.tobytes()
        upload = client.post(
            "/api/v1/files/upload",
            files={"file": ("api.pdf", pdf, "application/pdf")},
        )
        assert upload.status_code == 200, upload.text
        resource_id = upload.json()["resource_id"]

        resources = client.get("/api/v1/files")
        assert resources.status_code == 200
        assert [item["id"] for item in resources.json()] == [resource_id]

        opened = client.get(f"/api/v1/files/{resource_id}/open")
        assert opened.status_code == 200
        assert opened.content == pdf

        analysis = client.post(f"/api/v1/documents/{resource_id}/analyze")
        assert analysis.status_code == 200, analysis.text
        assert analysis.json()["page_count"] >= 1

        text_upload = client.post(
            "/api/v1/files/upload",
            files={
                "file": (
                    "notes.txt",
                    b"CHAPTER 1 Python\nLes fonctions sont utiles.",
                    "text/plain",
                )
            },
        )
        assert text_upload.status_code == 200, text_upload.text
        text_id = text_upload.json()["resource_id"]
        text_analysis = client.post(f"/api/v1/documents/{text_id}/analyze")
        assert text_analysis.status_code == 200, text_analysis.text
        assert text_analysis.json()["analysis_mode"] == "local"
        assert text_analysis.json()["file_format"] == "text"
        opened_text = client.get(f"/api/v1/files/{text_id}/open")
        assert opened_text.headers["content-type"].startswith("text/plain")

        chat = client.post(
            "/api/v1/conversations",
            json={"thread_id": "api-thread", "title": "API"},
        )
        assert chat.status_code == 201, chat.text

        message = client.post(
            "/api/v1/conversations/api-thread/messages",
            json={"content": "Bonjour"},
        )
        assert message.status_code == 200, message.text
        messages = client.get("/api/v1/conversations/api-thread/messages")
        assert messages.status_code == 200
        assert messages.json()[0]["content"] == "Bonjour"

        roadmap = client.post(
            "/api/v1/roadmaps/generate",
            json={"goal_id": goal_id, "source_resource_id": resource_id},
        )
        assert roadmap.status_code == 201, roadmap.text
        roadmap_id = roadmap.json()["id"]
        assert roadmap.json()["modules"]

        roadmaps = client.get("/api/v1/roadmaps")
        assert roadmaps.status_code == 200, roadmaps.text
        assert any(item["id"] == roadmap_id for item in roadmaps.json())

        roadmaps_for_goal = client.get(
            "/api/v1/roadmaps", params={"goal_id": goal_id}
        )
        assert roadmaps_for_goal.status_code == 200, roadmaps_for_goal.text
        assert [item["id"] for item in roadmaps_for_goal.json()] == [roadmap_id]

        schedule = client.post(
            f"/api/v1/roadmaps/{roadmap_id}/schedule",
            json={
                "start_date": datetime(2026, 2, 2, 9, 0, tzinfo=timezone.utc).isoformat(),
                "days": 2,
            },
        )
        assert schedule.status_code == 200, schedule.text
        assert schedule.json()["events_created"] > 0

        events = client.get(
            "/api/v1/calendar/events",
            params={
                "start": datetime(2026, 2, 1, tzinfo=timezone.utc).isoformat(),
                "end": datetime(2026, 2, 10, tzinfo=timezone.utc).isoformat(),
            },
        )
        assert events.status_code == 200
        assert events.json()

        revisions = client.get("/api/v1/calendar/revisions")
        assert revisions.status_code == 200
        assert revisions.json()

        notifications = client.get("/api/v1/notifications")
        assert notifications.status_code == 200
        assert notifications.json() == []

        observed = client.get("/api/v1/observability/metrics")
        assert observed.status_code == 200
        assert isinstance(observed.json(), dict)

        audit = client.get("/api/v1/observability/audit")
        assert audit.status_code == 200
        assert isinstance(audit.json(), list)

        activity_id = roadmap.json()["modules"][0]["activities"][0]["id"]
        note = client.post(
            f"/api/v1/learning/activities/{activity_id}/notes",
            json={"title": "À retenir", "content": "Bien compris", "rating": 5},
        )
        assert note.status_code == 201, note.text
        assert note.json()["title"] == "À retenir"
        notes = client.get(f"/api/v1/learning/activities/{activity_id}/notes")
        assert notes.status_code == 200 and len(notes.json()) == 1
        assert (
            client.post(
                "/api/v1/learning/quiz/generate",
                json={"activity_id": activity_id},
            ).status_code
            == 404
        )
        assert client.get("/api/v1/learning/mastery").status_code == 404

        answer = client.post(
            "/api/v1/agents/chat",
            json={"thread_id": "api-agent", "message": "Bonjour"},
        )
        assert answer.status_code == 200, answer.text
        assert answer.json()["status"] == "succeeded"
        assert answer.json()["answer"]
    finally:
        app.dependency_overrides.clear()
