"""File de tâches : en développement, tâche de fond dans le processus API ; en charge, file Redis + workers.

TASK_QUEUE=inline  → BackgroundTasks de FastAPI (aucune dépendance).
TASK_QUEUE=redis   → la tâche est poussée dans Redis et exécutée par `python -m app.worker`
                     (autant de workers que nécessaire, sur une ou plusieurs machines).
Si Redis est injoignable, la tâche est exécutée en ligne : une demande n'est jamais perdue.
"""

import json
import logging
import uuid
from collections.abc import Callable
from functools import lru_cache
from typing import Any

from fastapi import BackgroundTasks

from app.core.config import get_settings

logger = logging.getLogger("app.tasks")


def _kyc_pipeline(case_id: str, attempt_id: str) -> None:
    from app.modules.kyc import service

    service.run_pipeline(uuid.UUID(case_id), uuid.UUID(attempt_id))


def _kyb_analyze(case_id: str) -> None:
    from app.modules.kyb import service

    service.run_analysis(uuid.UUID(case_id))


def _webhooks_dispatch() -> None:
    from app.modules.webhooks import service

    service.dispatch_pending()


def _emails_dispatch() -> None:
    from app.modules.notifications import service

    service.dispatch_pending()


TASKS: dict[str, Callable[..., None]] = {
    "kyc.pipeline": _kyc_pipeline,
    "kyb.analyze": _kyb_analyze,
    "webhooks.dispatch": _webhooks_dispatch,
    "emails.dispatch": _emails_dispatch,
}


@lru_cache
def redis_client() -> Any:
    import redis

    return redis.Redis.from_url(get_settings().redis_url, socket_connect_timeout=2, socket_timeout=10)


def run(name: str, kwargs: dict[str, Any]) -> None:
    TASKS[name](**kwargs)


def enqueue(background_tasks: BackgroundTasks | None, name: str, **kwargs: Any) -> None:
    """Planifie une tâche. Les arguments doivent être sérialisables en JSON (UUID convertis en texte)."""
    if name not in TASKS:
        raise KeyError(name)
    payload = {k: str(v) if isinstance(v, uuid.UUID) else v for k, v in kwargs.items()}
    settings = get_settings()
    if settings.task_queue == "redis":
        try:
            redis_client().rpush(settings.task_queue_name, json.dumps({"task": name, "kwargs": payload}))
            return
        except Exception:  # noqa: BLE001 - repli en ligne plutôt que perdre la tâche
            logger.warning("Redis injoignable, exécution de la tâche dans le processus API", extra={"task": name})
    if background_tasks is not None:
        background_tasks.add_task(run, name, payload)
    else:
        run(name, payload)
