"""Fixed names for the trace labels you pass to `ask(..., metadata=...)`.

LangSmith groups traces by the exact key `thread_id`. Building the dict here
means a typo cannot silently stop the grouping.
"""

from uuid import UUID


def _text(name: str, value: str | UUID | None, *, required: bool = False) -> str | None:
    if value is None:
        if required:
            raise ValueError(f"{name} is required")
        return None
    text = str(value).strip()
    if not text:
        raise ValueError(f"{name} must not be blank")
    return text


def trace_labels(
    *,
    session_id: str | UUID,
    task_id: str | UUID | None = None,
    user_id: str | UUID | None = None,
) -> dict[str, str]:
    """Labels for one question.

    session_id becomes LangSmith's `thread_id`, so all questions of one session
    show as one thread. task_id is the A2A task, and user_id should be an opaque
    ID. Labels go to LangSmith with the trace: no secrets, names or account numbers.
    """
    labels = {
        "thread_id": _text("session_id", session_id, required=True),
        "a2a_task_id": _text("task_id", task_id),
        "user_id": _text("user_id", user_id),
    }
    return {key: value for key, value in labels.items() if value is not None}
