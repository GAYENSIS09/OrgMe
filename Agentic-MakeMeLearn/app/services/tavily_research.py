"""Current web research through Tavily's Search API."""

from __future__ import annotations

import re
from typing import Any

import httpx

from app.core.exceptions import ValidationError

_TAVILY_SEARCH_URL = "https://api.tavily.com/search"
_QUERY_LANGUAGE = re.compile(r"^[a-z]{2}$")


class TavilyResearchService:
    """Fetch concise, attributable search results for agent reasoning."""

    def __init__(self, api_key: str | None) -> None:
        self.api_key = (api_key or "").strip()

    async def search(
        self,
        query: str,
        *,
        max_results: int = 5,
        language: str | None = None,
    ) -> list[dict[str, Any]]:
        if not self.api_key:
            raise ValidationError(
                "La recherche Web est indisponible : configure TAVILY_API_KEY "
                "dans le fichier .env du backend."
            )

        payload: dict[str, Any] = {
            "query": query,
            "search_depth": "basic",
            "topic": "general",
            "max_results": max(1, min(max_results, 10)),
            "include_answer": False,
            "include_raw_content": False,
            "include_published_date": True,
        }
        language_code = (language or "").strip().lower().split("-", maxsplit=1)[0]
        if _QUERY_LANGUAGE.fullmatch(language_code):
            payload["language"] = language_code

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(
                    _TAVILY_SEARCH_URL,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise ValidationError(
                "La recherche Tavily a dépassé le délai autorisé. Réessaie."
            ) from exc
        except httpx.HTTPError as exc:
            raise ValidationError(
                "Impossible de joindre Tavily pour rechercher des sources Web."
            ) from exc

        if response.status_code == 401:
            raise ValidationError("La clé TAVILY_API_KEY est refusée par Tavily.")
        if response.status_code == 429:
            raise ValidationError(
                "Tavily limite temporairement les recherches. Réessaie dans quelques instants."
            )
        if response.status_code >= 400:
            raise ValidationError(
                f"La recherche Tavily a échoué (HTTP {response.status_code})."
            )

        try:
            body = response.json()
        except ValueError as exc:
            raise ValidationError("Tavily a renvoyé une réponse illisible.") from exc

        results = body.get("results", []) if isinstance(body, dict) else []
        normalized: list[dict[str, Any]] = []
        for result in results:
            if not isinstance(result, dict):
                continue
            url = str(result.get("url") or "").strip()
            if not url.startswith(("https://", "http://")):
                continue
            normalized.append(
                {
                    "title": str(result.get("title") or url)[:500],
                    "url": url,
                    "content": str(result.get("content") or "")[:1800],
                    "score": result.get("score"),
                    "published_date": result.get("published_date"),
                }
            )
        return normalized


__all__ = ["TavilyResearchService"]
