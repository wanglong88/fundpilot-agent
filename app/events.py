from typing import Callable, Awaitable, Any

EventEmitter = Callable[
    [str, dict[str, Any]],
    Awaitable[None]
]


async def emit_event(
    on_event: EventEmitter | None,
    event_type: str,
    **data
):
    if on_event is not None:
        await on_event(event_type, data)