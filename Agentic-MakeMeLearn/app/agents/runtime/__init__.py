"""Agent runtime exports.

Imports are lazy because the tool registry depends on :mod:`verification`
while the runner depends on the registry. Eager re-exports here would create a
package-level import cycle depending on which module is imported first.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.agents.runtime.runner import AgentRequest, AgentRuntime

__all__ = ["AgentRequest", "AgentRuntime"]


def __getattr__(name: str) -> Any:
    if name in {"AgentRequest", "AgentRuntime"}:
        # pylint: disable-next=import-outside-toplevel
        from app.agents.runtime.runner import AgentRequest, AgentRuntime

        return {
            "AgentRequest": AgentRequest,
            "AgentRuntime": AgentRuntime,
        }[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
