"""Server-Sent Events stream for the cockpit.

The audit itself runs synchronously (the offline replay model makes it near
instant), so the stream *replays* the run's real timeline events one at a time
with a small delay — the cockpit watches the plan and tool-calls unfold — and
then emits the full resolved :class:`AuditView` as a final ``state`` event. The
``from_seq`` cursor lets the client reconnect after a clarify/approve and animate
only the newly appended events.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator

from provenant.api.serialize import build_audit_view
from provenant.runtime import Runtime

__all__ = ["stream_audit"]


async def stream_audit(
    runtime: Runtime,
    thread_id: str,
    *,
    from_seq: int = 0,
    delay_s: float = 0.3,
) -> AsyncIterator[dict[str, str]]:
    state = runtime.load(thread_id)
    if state is None:
        yield {"event": "error", "data": json.dumps({"message": f"unknown thread {thread_id}"})}
        return

    for event in state.events:
        if event.seq < from_seq:
            continue
        yield {"event": "timeline", "data": event.model_dump_json()}
        if delay_s > 0:
            await asyncio.sleep(delay_s)

    view = build_audit_view(state, runtime.engine.signer)
    yield {"event": "state", "data": view.model_dump_json()}
    yield {"event": "done", "data": "{}"}
