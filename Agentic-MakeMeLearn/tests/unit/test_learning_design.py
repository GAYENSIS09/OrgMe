from __future__ import annotations

import json

import pytest

from app.core.exceptions import ValidationError
from app.db.enums import GoalDomain
from app.db.models.goal import Goal
from app.db.models.preference import Preference
from app.db.models.profile import UserSkill
from app.db.models.resource import ResourceSegment
from app.services.learning_design import generate_design


def _goal(description: str | None = None) -> Goal:
    return Goal(
        user_id="user-1",
        domain=GoalDomain.LEARNING,
        title="Maîtriser Python",
        description=description,
    )


def _payload(topics: list[str], resource_id: str | None = "resource-1") -> str:
    objectives = [f"Objectif {index + 1}" for index in range(4)] + topics
    return json.dumps(
        {
            "title": "Parcours Python généré par le modèle",
            "summary": "Parcours personnalisé produit par le LLM.",
            "modules": [
                {
                    "title": module_title,
                    "objectives": objectives[:4],
                    "prerequisites": ["Python", "Statistiques"],
                    "activities": [
                        {
                            "title": f"Activité {module_title} {index + 1}",
                            "activity_type": activity_type,
                            "estimated_minutes": 30 + index * 10,
                            "objectives": [f"Objectif activité {index + 1}"] + topics,
                            "strategy_tags": ["pratique active"],
                            "resource_id": resource_id,
                        }
                        for index, activity_type in enumerate(("reading", "practice"))
                    ],
                }
                for module_title in ("Fondamentaux", "Application")
            ],
        },
        ensure_ascii=False,
    )


async def test_generate_design_uses_model_output_and_all_context(fake_model) -> None:
    topics = [f"Sujet {index}" for index in range(9)]
    segments = [
        ResourceSegment(
            user_id="user-1",
            resource_id="resource-1",
            label=f"Segment {index}",
            topic=topic,
            start_page=index + 1,
            end_page=index + 1,
        )
        for index, topic in enumerate(topics)
    ]

    design = await generate_design(
        _goal(),
        preferences=None,
        skills=[UserSkill(user_id="user-1", name="Python")],
        segments=segments,
        extra_context=["Contexte A"],
        source_resource_id="resource-1",
        model=fake_model(_payload(topics)),
    )

    assert design.title == "Parcours Python généré par le modèle"
    assert len(design.modules) == 2
    assert all(len(module.activities) == 2 for module in design.modules)
    covered = " ".join(
        objective
        for module in design.modules
        for objective in (
            *module.objectives,
            *(objective for activity in module.activities for objective in activity.objectives),
        )
    )
    assert all(topic in covered for topic in topics)
    assert all(
        activity.resource_id == "resource-1"
        for module in design.modules
        for activity in module.activities
    )


async def test_generate_design_rejects_unknown_resource(fake_model) -> None:
    with pytest.raises(ValidationError, match="not in the user context"):
        await generate_design(
            _goal(),
            preferences=None,
            skills=[],
            segments=[],
            extra_context=None,
            source_resource_id="resource-1",
            model=fake_model(_payload([], resource_id="intrus")),
        )


async def test_generate_design_accepts_flexible_activity_and_nested_resources(
    fake_model,
) -> None:
    payload = json.loads(_payload([], resource_id=None))
    payload["attributes"] = {"courses": [{"name": "Biologie"}]}
    module = payload["modules"][0]
    module["attributes"] = {"chapter": "Cellule"}
    activity = module["activities"][0]
    activity["activity_type"] = "field_observation"
    activity["attributes"] = {"location": "laboratoire", "equipment": ["microscope"]}
    activity["resources"] = [
        {
            "title": "Vidéo de référence",
            "kind": "video",
            "url": "https://example.com/video",
            "description": "Présentation du sujet",
        },
        {
            "title": "Document fourni",
            "kind": "pdf",
            "resource_id": "resource-1",
        },
    ]

    design = await generate_design(
        _goal(),
        preferences=None,
        skills=[],
        segments=[],
        extra_context=["Ressource vidéo : https://example.com/video"],
        source_resource_id="resource-1",
        model=fake_model(json.dumps(payload)),
    )

    generated = design.modules[0].activities[0]
    assert design.attributes["courses"][0]["name"] == "Biologie"
    assert design.modules[0].attributes["chapter"] == "Cellule"
    assert generated.activity_type == "field_observation"
    assert generated.attributes["location"] == "laboratoire"
    assert len(generated.resources) == 2


async def test_generate_design_rejects_url_not_in_context(fake_model) -> None:
    payload = json.loads(_payload([], resource_id=None))
    payload["modules"][0]["activities"][0]["resources"] = [
        {
            "title": "Lien non vérifié",
            "kind": "web",
            "url": "https://unknown.example/resource",
        }
    ]
    with pytest.raises(ValidationError, match="URL that is not in the user context"):
        await generate_design(
            _goal(),
            preferences=None,
            skills=[],
            segments=[],
            extra_context=None,
            source_resource_id=None,
            model=fake_model(json.dumps(payload)),
        )


async def test_generate_design_rejects_omitted_source_topic(fake_model) -> None:
    segment = ResourceSegment(
        user_id="user-1",
        resource_id="resource-1",
        label="Segment 1",
        topic="Sujet oublié",
        start_page=1,
        end_page=1,
    )
    with pytest.raises(ValidationError, match="omitted source topics"):
        await generate_design(
            _goal(),
            preferences=Preference(user_id="user-1"),
            skills=[],
            segments=[segment],
            extra_context=None,
            source_resource_id="resource-1",
            model=fake_model(_payload([])),
        )
