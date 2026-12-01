import uuid
from typing import Any

from app.core.crypto import DataCipher, DecryptionError
from app.shared.storage.base import StorageError


class S3EncryptedStorage:
    """Stockage objet compatible S3 (AWS S3, Cloudflare R2, Backblaze B2, MinIO…).

    Les fichiers sont chiffrés par l'application avant l'envoi : le fournisseur ne voit jamais d'image en clair.
    Les clés produites ont la même forme que le stockage local, ce qui permet de migrer sans changer la base.
    """

    def __init__(
        self,
        *,
        bucket: str,
        cipher: DataCipher,
        endpoint_url: str | None,
        region: str,
        access_key_id: str,
        secret_access_key: str,
        prefix: str = "",
        client: Any = None,
    ) -> None:
        self._bucket = bucket
        self._cipher = cipher
        self._prefix = prefix.strip("/")
        if client is None:
            import boto3
            from botocore.config import Config

            client = boto3.client(
                "s3",
                endpoint_url=endpoint_url or None,
                region_name=region or "auto",
                aws_access_key_id=access_key_id,
                aws_secret_access_key=secret_access_key,
                config=Config(signature_version="s3v4", retries={"max_attempts": 5, "mode": "standard"}),
            )
        self._client = client

    def _object_key(self, key: str) -> str:
        if ".." in key or key.startswith("/"):
            raise StorageError("Clé de stockage invalide")
        return f"{self._prefix}/{key}" if self._prefix else key

    def save(self, *, organization_id: uuid.UUID, case_id: uuid.UUID, data: bytes) -> str:
        key = f"{organization_id}/{case_id}/{uuid.uuid4().hex}.bin"
        try:
            self._client.put_object(
                Bucket=self._bucket,
                Key=self._object_key(key),
                Body=self._cipher.encrypt(data),
                ContentType="application/octet-stream",
            )
        except Exception as exc:  # noqa: BLE001 - toute erreur fournisseur devient une erreur de stockage
            raise StorageError("Écriture impossible sur le stockage objet") from exc
        return key

    def load(self, key: str) -> bytes:
        try:
            response = self._client.get_object(Bucket=self._bucket, Key=self._object_key(key))
            payload = response["Body"].read()
        except Exception as exc:  # noqa: BLE001
            raise StorageError("Fichier introuvable") from exc
        try:
            return self._cipher.decrypt(payload)
        except DecryptionError as exc:
            raise StorageError("Fichier illisible") from exc

    def delete(self, key: str) -> None:
        try:
            self._client.delete_object(Bucket=self._bucket, Key=self._object_key(key))
        except Exception as exc:  # noqa: BLE001
            raise StorageError("Suppression impossible") from exc
