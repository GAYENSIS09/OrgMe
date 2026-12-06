"""Roadmap generation service.

A generated roadmap is versioned and linked to its source resource and run.
It contains pedagogical activities only; calendar placement is added later by
the scheduling service.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import ModelUnavailableError, NotFoundError, ValidationError
from app.db.enums import ActivityStatus, RoadmapStatus
from app.db.models.resource import ResourceSegment
from app.db.models.roadmap import Roadmap
from app.models.factory import build_model, create_chat_model
from app.models.routing import ModelRouter, ModelRoutingError, RoutingRequest, TaskKind
from app.repositories.activity_repository import ActivityRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.preference_repository import PreferenceRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.resource_repository import ResourceRepository
from app.repositories.roadmap_repository import RoadmapRepository
from app.schemas.learning import (
    ActivityResource,
    LearningDesign,
    RoadmapRead,
    RoadmapSummary,
)
from app.services.learning_design import generate_design
from app.services.tavily_research import TavilyResearchService

ROADMAP_CREATED = "ROADMAP_CREATED"


class LearningDesignerService:
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        goals: GoalRepository | None = None,
        roadmaps: RoadmapRepository | None = None,
        activities: ActivityRepository | None = None,
        resources: ResourceRepository | None = None,
        profiles: ProfileRepository | None = None,
        preferences: PreferenceRepository | None = None,
        outbox: OutboxRepository | None = None,
        *,
        model: Any | None = None,
        settings: Settings | None = None,
        router: ModelRouter | None = None,
        require_web_research: bool | None = None,
        enable_web_research: bool | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.goals = goals or GoalRepository(session, user_id)
        self.roadmaps = roadmaps or RoadmapRepository(session, user_id)
        self.activities = activities or ActivityRepository(session, user_id)
        self.resources = resources or ResourceRepository(session, user_id)
        self.profiles = profiles or ProfileRepository(session, user_id)
        self.preferences = preferences or PreferenceRepository(session, user_id)
        self.outbox = outbox or OutboxRepository(session, user_id)
        self._model = model
        self.settings = settings or get_settings()
        self.router = router or ModelRouter(self.settings)
        self.require_web_research = (
            require_web_research if require_web_research is not None else model is None
        )
        self.enable_web_research = (
            enable_web_research if enable_web_research is not None else model is None
        )

    @property
    def model(self) -> Any:
        """Resolve the real model lazily so read-only calls need no provider."""

        if self._model is None:
            self._model = build_model(
                self.settings, task=TaskKind.CHAT, router=self.router
            )
        return self._model

    async def design(
        self,
        goal_id: str,
        *,
        source_resource_id: str | None = None,
        extra_context: list[str] | None = None,
    ) -> LearningDesign:
        goal = await self.goals.get(goal_id)
        if goal is None:
            raise NotFoundError("Goal not found")

        segments = await self._segments(source_resource_id)
        preferences = await self.preferences.get_preferences()
        research = TavilyResearchService(self.settings.tavily_api_key)
        language = preferences.language if preferences else "fr"
        research_query = " ".join(
            part
            for part in (
                goal.title,
                goal.description or "",
                str(getattr(goal.domain, "value", goal.domain)),
                "connaissances récentes sources fiables apprentissage",
            )
            if part
        )
        web_research = (
            await research.search(research_query, max_results=6, language=language)
            if self.enable_web_research and research.api_key
            else []
        )
        if self.require_web_research and not web_research:
            if not research.api_key:
                raise ValidationError(
                    "La recherche Web est indisponible : configure TAVILY_API_KEY "
                    "dans le fichier .env du backend."
                )
            raise ValidationError(
                "Tavily n'a trouvé aucune source Web exploitable pour cet objectif."
            )
        skills = await self.profiles.list_skills()
        design_args = {
            "goal": goal,
            "preferences": preferences,
            "skills": skills,
            "segments": segments,
            "extra_context": extra_context,
            "source_resource_id": source_resource_id,
            "web_research": web_research,
        }
        if self._model is not None:
            # Explicit model injection is used by tests and embedding clients.
            design = await generate_design(**design_args, model=self._model)
        else:
            async def generate_with_route(route: Any) -> LearningDesign:
                return await generate_design(
                    **design_args,
                    model=create_chat_model(route),
                )

            try:
                _, design = await self.router.call_with_fallback(
                    RoutingRequest(task=TaskKind.CHAT), generate_with_route
                )
            except ModelRoutingError as exc:
                raise ModelUnavailableError(
                    f"La génération du parcours a échoué avec tous les fournisseurs configurés : {exc}"
                ) from exc
        if not design.modules:
            raise ValidationError("The generated design has no modules")
        if self.enable_web_research and research.api_key:
            await self._attach_activity_resources(
                design,
                goal_title=goal.title,
                language=language,
                research=research,
            )
        return design

    @staticmethod
    async def _attach_activity_resources(
        design: LearningDesign,
        *,
        goal_title: str,
        language: str,
        research: TavilyResearchService,
    ) -> None:
        """Search each activity and persist attributable web recommendations."""

        activities = [
            (module, activity)
            for module in design.modules
            for activity in module.activities
        ]
        semaphore = asyncio.Semaphore(3)

        async def search_activity(module: Any, activity: Any) -> tuple[Any, list[dict]]:
            query = " ".join(
                part
                for part in (
                    goal_title,
                    module.title,
                    activity.title,
                    " ".join(activity.objectives),
                    "cours tutoriel documentation",
                )
                if part
            )
            async with semaphore:
                results = await research.search(
                    query, max_results=3, language=language
                )
            return activity, results

        search_results = await asyncio.gather(
            *(search_activity(module, activity) for module, activity in activities)
        )
        retrieved_at = datetime.now(UTC).isoformat()
        for activity, results in search_results:
            known_urls = {
                str(resource.url).rstrip("/").casefold()
                for resource in activity.resources
                if resource.url is not None
            }
            for result in results:
                url = result["url"]
                if url.rstrip("/").casefold() in known_urls:
                    continue
                score = result.get("score")
                if isinstance(score, (int, float)) and score < 0.15:
                    continue
                activity.resources.append(
                    ActivityResource(
                        title=result["title"],
                        kind="web",
                        url=url,
                        description=result.get("content") or None,
                        rationale="Source Web trouvée pour cette activité.",
                        attributes={
                            "provider": "tavily",
                            "relevance_score": score,
                            "published_date": result.get("published_date"),
                            "retrieved_at": retrieved_at,
                        },
                    )
                )
                known_urls.add(url.rstrip("/").casefold())

    async def generate(
        self,
        goal_id: str,
        *,
        source_resource_id: str | None = None,
        run_id: str | None = None,
        extra_context: list[str] | None = None,
    ) -> Roadmap:
        design = await self.design(
            goal_id, source_resource_id=source_resource_id, extra_context=extra_context
        )
        version = await self.roadmaps.next_version(goal_id)
        roadmap = await self.roadmaps.add(
            self.roadmaps.new(
                goal_id=goal_id,
                title=design.title,
                version=version,
                status=RoadmapStatus.DRAFT,
                attributes=design.attributes,
                source_resource_id=source_resource_id,
                created_by_run_id=run_id,
            )
        )

        previous_activity_ids: list[str] = []
        for position, module_plan in enumerate(design.modules, start=1):
            module = await self.roadmaps.modules.add(
                self.roadmaps.modules.new(
                    roadmap_id=roadmap.id,
                    position=position,
                    title=module_plan.title,
                    objectives=module_plan.objectives,
                    prerequisites=module_plan.prerequisites,
                    attributes=module_plan.attributes,
                )
            )
            for activity_plan in module_plan.activities:
                resource_items = [
                    resource.model_dump(mode="json")
                    for resource in activity_plan.resources
                ]
                if activity_plan.resource_id and not any(
                    item.get("resource_id") == activity_plan.resource_id
                    for item in resource_items
                ):
                    resource_items.insert(
                        0, {"resource_id": activity_plan.resource_id}
                    )
                await self.activities.add(
                    self.activities.new(
                        module_id=module.id,
                        title=activity_plan.title,
                        activity_type=activity_plan.activity_type,
                        estimated_minutes=activity_plan.estimated_minutes,
                        objectives=activity_plan.objectives,
                        status=ActivityStatus.PLANNED,
                        depends_on=list(previous_activity_ids),
                        strategy_tags=activity_plan.strategy_tags,
                        attributes=activity_plan.attributes,
                        resources=resource_items,
                        resource_id=activity_plan.resource_id,
                    )
                )
            previous_activity_ids = [
                activity.id
                for activity in await self.activities.list_for_module(module.id)
            ]

        await self.roadmaps.activate(roadmap)
        await self.outbox.enqueue(
            event_type=ROADMAP_CREATED,
            aggregate_type="roadmap",
            aggregate_id=roadmap.id,
            payload={
                "roadmap_id": roadmap.id,
                "goal_id": goal_id,
                "version": version,
                "source_resource_id": source_resource_id,
            },
            idempotency_key=f"{ROADMAP_CREATED.lower()}:{roadmap.id}",
        )
        await self.session.commit()
        return roadmap

    async def list(self, *, goal_id: str | None = None) -> list[RoadmapSummary]:
        """Return the user's roadmaps so clients can show every generated path."""

        if goal_id is None:
            roadmaps = await self.roadmaps.list(
                limit=100, order_by=Roadmap.created_at.desc()
            )
        else:
            roadmaps = await self.roadmaps.list_for_goal(goal_id, limit=100)
        goal_titles = {
            goal.id: goal.title for goal in await self.goals.list(limit=500)
        }
        return [
            RoadmapSummary.model_validate(
                {
                    "id": roadmap.id,
                    "user_id": roadmap.user_id,
                    "goal_id": roadmap.goal_id,
                    "goal_title": goal_titles.get(roadmap.goal_id),
                    "title": roadmap.title,
                    "version": roadmap.version,
                    "status": roadmap.status,
                    "source_resource_id": roadmap.source_resource_id,
                    "created_by_run_id": roadmap.created_by_run_id,
                    "created_at": roadmap.created_at,
                }
            )
            for roadmap in roadmaps
        ]

    async def delete(self, roadmap_id: str) -> None:
        """Delete a roadmap and the calendar sessions of its activities."""

        roadmap = await self.roadmaps.get(roadmap_id)
        if roadmap is None:
            raise NotFoundError("Roadmap not found")
        activity_ids = {
            activity.id
            for activity in await self.activities.list_for_roadmap(roadmap_id)
        }
        # Imported lazily to keep the designer free of calendar concerns at
        # import time.
        # pylint: disable-next=import-outside-toplevel
        from app.repositories.calendar_repository import CalendarRepository

        await CalendarRepository(self.session, self.user_id).delete_for_activities(
            activity_ids
        )
        await self.roadmaps.delete(roadmap)
        await self.session.commit()

    async def read(self, roadmap_id: str) -> RoadmapRead:
        roadmap = await self.roadmaps.get(roadmap_id)
        if roadmap is None:
            raise NotFoundError("Roadmap not found")
        modules = await self.roadmaps.list_modules(roadmap.id)
        all_activities = await self.activities.list_for_roadmap(roadmap.id)
        payload = []
        for module in modules:
            payload.append(
                {
                    "id": module.id,
                    "roadmap_id": module.roadmap_id,
                    "position": module.position,
                    "title": module.title,
                    "objectives": module.objectives,
                    "prerequisites": module.prerequisites,
                    "attributes": module.attributes,
                    "activities": [
                        {
                            "id": activity.id,
                            "module_id": activity.module_id,
                            "title": activity.title,
                            "activity_type": activity.activity_type,
                            "estimated_minutes": activity.estimated_minutes,
                            "status": activity.status,
                            "depends_on": activity.depends_on,
                            "strategy_tags": activity.strategy_tags,
                            "objectives": activity.objectives,
                            "attributes": activity.attributes,
                            "resources": activity.resources
                            or (
                                [{"resource_id": activity.resource_id}]
                                if activity.resource_id
                                else []
                            ),
                            "resource_id": activity.resource_id,
                        }
                        for activity in all_activities
                        if activity.module_id == module.id
                    ],
                }
            )
        return RoadmapRead.model_validate(
            {
                "id": roadmap.id,
                "user_id": roadmap.user_id,
                "goal_id": roadmap.goal_id,
                "title": roadmap.title,
                "version": roadmap.version,
                "status": roadmap.status,
                "attributes": roadmap.attributes,
                "source_resource_id": roadmap.source_resource_id,
                "created_by_run_id": roadmap.created_by_run_id,
                "modules": payload,
            }
        )

    async def _segments(
        self, source_resource_id: str | None
    ) -> list[ResourceSegment]:
        if source_resource_id is not None:
            resource = await self.resources.get(source_resource_id)
            if resource is None:
                raise NotFoundError("Resource not found")
            return await self.resources.list_segments(source_resource_id)

        segments: list[ResourceSegment] = []
        for resource in await self.resources.list(limit=50):
            segments.extend(await self.resources.list_segments(resource.id))
        return segments
