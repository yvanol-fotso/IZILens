"""Worker de la file Redis : `python -m app.worker` (lancer plusieurs processus pour monter en charge).

Fiabilité :
- chaque tâche est déplacée atomiquement dans une liste « en cours » propre au worker (BLMOVE) ;
- si un worker s'arrête brutalement, ses tâches sont remises en file par le prochain worker qui démarre
  (son battement de cœur a expiré) ;
- une tâche en échec est journalisée puis abandonnée : le pipeline KYC marque déjà le dossier en
  « incident technique » relançable depuis le tableau de bord.
Fonctionne sous Windows, Linux et macOS (pas de fork).
"""

import json
import logging
import os
import signal
import socket
import threading
import time

from app import models_registry  # noqa: F401  # enregistre tous les modèles
from app.core.config import get_settings
from app.core.tasks import redis_client, run
from app.infrastructure.logging.setup import configure_logging

logger = logging.getLogger("app.worker")
HEARTBEAT_SECONDS = 15
HEARTBEAT_TTL = 60


class Worker:
    def __init__(self) -> None:
        settings = get_settings()
        self.queue = settings.task_queue_name
        self.id = f"{socket.gethostname()}-{os.getpid()}"
        self.processing = f"{self.queue}:processing:{self.id}"
        self.heartbeat_key = f"{self.queue}:worker:{self.id}"
        self.redis = redis_client()
        self.stopping = threading.Event()

    def _heartbeat(self) -> None:
        while not self.stopping.is_set():
            try:
                self.redis.set(self.heartbeat_key, "1", ex=HEARTBEAT_TTL)
            except Exception:  # noqa: BLE001
                logger.warning("Battement de cœur Redis impossible")
            self.stopping.wait(HEARTBEAT_SECONDS)

    def recover_orphans(self) -> None:
        """Remet en file les tâches des workers disparus (battement de cœur expiré)."""
        prefix = f"{self.queue}:processing:"
        for raw_key in self.redis.scan_iter(match=f"{prefix}*"):
            key = raw_key.decode() if isinstance(raw_key, bytes) else raw_key
            worker_id = key[len(prefix) :]
            if worker_id == self.id or self.redis.exists(f"{self.queue}:worker:{worker_id}"):
                continue
            moved = 0
            while self.redis.lmove(key, self.queue, "RIGHT", "LEFT"):
                moved += 1
            if moved:
                logger.warning("Tâches remises en file", extra={"worker": worker_id, "count": moved})

    def run_forever(self) -> None:
        threading.Thread(target=self._heartbeat, name="heartbeat", daemon=True).start()
        self.recover_orphans()
        logger.info("Worker démarré", extra={"worker": self.id, "queue": self.queue})
        while not self.stopping.is_set():
            try:
                raw = self.redis.blmove(self.queue, self.processing, 5, "LEFT", "RIGHT")
            except Exception:  # noqa: BLE001
                logger.exception("Redis injoignable, nouvelle tentative dans 5 s")
                time.sleep(5)
                continue
            if raw is None:
                continue
            try:
                job = json.loads(raw)
                started = time.monotonic()
                run(job["task"], job.get("kwargs") or {})
                logger.info(
                    "Tâche terminée",
                    extra={"task": job["task"], "duration_ms": round((time.monotonic() - started) * 1000)},
                )
            except Exception:  # noqa: BLE001
                logger.exception("Tâche en échec")
            finally:
                self.redis.lrem(self.processing, 1, raw)
        self.redis.delete(self.heartbeat_key)
        logger.info("Worker arrêté", extra={"worker": self.id})

    def stop(self, *_: object) -> None:
        self.stopping.set()


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    if settings.ocr_preload:
        from app.shared.ocr.engine import get_engine

        threading.Thread(target=get_engine().load, name="ocr-preload", daemon=True).start()
    worker = Worker()
    signal.signal(signal.SIGINT, worker.stop)
    signal.signal(signal.SIGTERM, worker.stop)
    worker.run_forever()


if __name__ == "__main__":
    main()
