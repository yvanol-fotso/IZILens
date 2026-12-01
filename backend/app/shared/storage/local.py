import os
import uuid
from functools import lru_cache
from pathlib import Path

from app.core.config import get_settings
from app.core.crypto import DataCipher, DecryptionError, get_cipher
from app.shared.storage.base import StorageBackend, StorageError


class LocalEncryptedStorage:
    """Stockage disque chiffré au repos ; remplaçable par un stockage objet via StorageBackend."""

    def __init__(self, root: Path, cipher: DataCipher) -> None:
        self._root = root.resolve()
        self._cipher = cipher
        self._root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str) -> Path:
        path = (self._root / key).resolve()
        if self._root not in path.parents:
            raise StorageError("Clé de stockage invalide")
        return path

    def save(self, *, organization_id: uuid.UUID, case_id: uuid.UUID, data: bytes) -> str:
        key = f"{organization_id}/{case_id}/{uuid.uuid4().hex}.bin"
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(self._cipher.encrypt(data))
        os.replace(temporary, path)  # écriture atomique : jamais de fichier partiel
        return key

    def load(self, key: str) -> bytes:
        path = self._resolve(key)
        try:
            return self._cipher.decrypt(path.read_bytes())
        except FileNotFoundError as exc:
            raise StorageError("Fichier introuvable") from exc
        except DecryptionError as exc:
            raise StorageError("Fichier illisible") from exc

    def delete(self, key: str) -> None:
        self._resolve(key).unlink(missing_ok=True)


@lru_cache
def get_storage() -> StorageBackend:
    """Choisit le stockage selon l'environnement : S3/R2 si S3_BUCKET est renseigné, sinon disque local."""
    settings = get_settings()
    if settings.uses_object_storage:
        from app.shared.storage.s3 import S3EncryptedStorage

        return S3EncryptedStorage(
            bucket=settings.s3_bucket or "",
            cipher=get_cipher(),
            endpoint_url=settings.s3_endpoint_url,
            region=settings.s3_region,
            access_key_id=settings.s3_access_key_id or "",
            secret_access_key=settings.s3_secret_access_key or "",
            prefix=settings.s3_prefix,
        )
    return LocalEncryptedStorage(settings.storage_dir, get_cipher())
