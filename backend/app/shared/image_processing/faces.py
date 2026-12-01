"""Détection, recadrage et comparaison de visages (OpenCV YuNet + SFace, modèles ONNX libres).

- YuNet  : détection du visage et de 5 points (yeux, nez, coins de la bouche).
- SFace  : empreinte faciale (128 dimensions) et similarité cosinus.

Les modèles sont téléchargés une seule fois dans FACE_MODELS_DIR (ou copiés à la main en production
sans accès Internet, voir `scripts/download_face_models.py`). Aucune image n'est envoyée à un tiers.
"""

import logging
import threading
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from app.core.config import get_settings

logger = logging.getLogger("app.faces")

MODELS = {
    "yunet": (
        "face_detection_yunet_2023mar.onnx",
        "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
    ),
    "sface": (
        "face_recognition_sface_2021dec.onnx",
        "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx",
    ),
}
ENGINE = "opencv-yunet-sface"
ENGINE_VERSION = "2023.1"
MIN_MODEL_BYTES = 100_000  # un fichier plus petit est un pointeur Git LFS, pas un modèle


class FaceEngineUnavailable(Exception):
    """Modèles absents ou illisibles : le contrôle devient « non concluant », jamais un refus."""


@dataclass(frozen=True)
class Face:
    box: tuple[float, float, float, float]  # x, y, largeur, hauteur
    landmarks: tuple[tuple[float, float], ...]  # œil, œil, nez, bouche, bouche
    score: float
    raw: np.ndarray  # ligne YuNet (15 valeurs) nécessaire à l'alignement SFace

    @property
    def area(self) -> float:
        return self.box[2] * self.box[3]

    @property
    def yaw_ratio(self) -> float:
        """Position du nez entre les deux yeux, centrée sur 0 (visage de face).

        Sur une image non inversée (caméra brute), une valeur positive signifie que la personne
        a tourné la tête vers SA gauche ; négative, vers SA droite.
        """
        (ax, _), (bx, _) = sorted(self.landmarks[:2], key=lambda p: p[0])
        width = max(bx - ax, 1.0)
        return (self.landmarks[2][0] - ax) / width - 0.5


def decode(image_bytes: bytes) -> np.ndarray:
    array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(array, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Image illisible")
    return image


def encode_jpeg(image: np.ndarray, quality: int = 90) -> bytes:
    ok, buffer = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise ValueError("Encodage JPEG impossible")
    return buffer.tobytes()


class FaceEngine:
    """Chargement paresseux et unique des modèles ; inférence sérialisée (objets OpenCV non thread-safe)."""

    def __init__(self, models_dir: Path, auto_download: bool) -> None:
        self._dir = models_dir
        self._auto_download = auto_download
        self._lock = threading.Lock()
        self._detector = None
        self._recognizer = None

    def _model_path(self, name: str) -> Path:
        filename, url = MODELS[name]
        path = self._dir / filename
        if path.exists() and path.stat().st_size >= MIN_MODEL_BYTES:
            return path
        if not self._auto_download:
            raise FaceEngineUnavailable(f"Modèle {filename} absent de {self._dir}")
        self._dir.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".part")
        logger.info("Téléchargement du modèle %s", filename)
        try:
            urllib.request.urlretrieve(url, temporary)  # noqa: S310 - URL fixe du dépôt OpenCV
        except Exception as exc:  # noqa: BLE001
            temporary.unlink(missing_ok=True)
            raise FaceEngineUnavailable(f"Téléchargement de {filename} impossible") from exc
        if temporary.stat().st_size < MIN_MODEL_BYTES:
            temporary.unlink(missing_ok=True)
            raise FaceEngineUnavailable(f"Fichier {filename} invalide")
        temporary.replace(path)
        return path

    def _load(self) -> None:
        if self._detector is not None:
            return
        try:
            self._detector = cv2.FaceDetectorYN.create(str(self._model_path("yunet")), "", (320, 320), 0.6, 0.3, 5000)
            self._recognizer = cv2.FaceRecognizerSF.create(str(self._model_path("sface")), "")
        except FaceEngineUnavailable:
            self._detector = self._recognizer = None
            raise
        except cv2.error as exc:
            self._detector = self._recognizer = None
            raise FaceEngineUnavailable("Modèles de visage illisibles") from exc

    def models_ready(self) -> bool:
        """Les deux modèles sont-ils présents dans FACE_MODELS_DIR (sans téléchargement) ?"""
        return all(
            (self._dir / filename).exists() and (self._dir / filename).stat().st_size >= MIN_MODEL_BYTES
            for filename, _ in MODELS.values()
        )

    def preload(self) -> None:
        with self._lock:
            self._load()

    def detect(self, image: np.ndarray) -> list[Face]:
        with self._lock:
            self._load()
            height, width = image.shape[:2]
            scale = min(1.0, 1280 / max(height, width))
            work = cv2.resize(image, (round(width * scale), round(height * scale))) if scale < 1 else image
            self._detector.setInputSize((work.shape[1], work.shape[0]))
            _, rows = self._detector.detect(work)
        faces: list[Face] = []
        for row in rows if rows is not None else []:
            row = row.copy()
            row[:14] /= scale
            points = tuple((float(row[4 + 2 * i]), float(row[5 + 2 * i])) for i in range(5))
            faces.append(Face((float(row[0]), float(row[1]), float(row[2]), float(row[3])), points, float(row[14]), row))
        return sorted(faces, key=lambda f: f.area, reverse=True)

    def embedding(self, image: np.ndarray, face: Face) -> np.ndarray:
        with self._lock:
            self._load()
            aligned = self._recognizer.alignCrop(image, face.raw)
            return self._recognizer.feature(aligned).copy()

    def similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        with self._lock:
            self._load()
            return float(self._recognizer.match(a, b, cv2.FaceRecognizerSF_FR_COSINE))


_engine: FaceEngine | None = None
_engine_lock = threading.Lock()


def get_face_engine() -> FaceEngine:
    global _engine
    with _engine_lock:
        if _engine is None:
            settings = get_settings()
            _engine = FaceEngine(settings.face_models_dir, settings.face_models_auto_download)
        return _engine


def set_face_engine(engine: FaceEngine | None) -> None:
    """Injecte un moteur de substitution (tests) ou réinitialise le moteur par défaut."""
    global _engine
    with _engine_lock:
        _engine = engine


# ----------------------------------------------------------------------------- opérations métier


@dataclass(frozen=True)
class Portrait:
    image: bytes  # JPEG recadré
    embedding: list[float]
    score: float
    box: tuple[int, int, int, int]


def crop_face(image: np.ndarray, face: Face, *, margin_x: float = 0.35, margin_y: float = 0.5) -> np.ndarray:
    x, y, w, h = face.box
    height, width = image.shape[:2]
    left = max(int(x - w * margin_x), 0)
    top = max(int(y - h * margin_y), 0)
    right = min(int(x + w * (1 + margin_x)), width)
    bottom = min(int(y + h * (1 + margin_y * 0.7)), height)
    return image[top:bottom, left:right].copy()


def extract_portrait(document_jpeg: bytes) -> Portrait | None:
    """Recadre la photo d'identité imprimée sur le document (le plus grand visage détecté)."""
    engine = get_face_engine()
    image = decode(document_jpeg)
    faces = engine.detect(image)
    if not faces:
        return None
    face = faces[0]
    crop = crop_face(image, face)
    if crop.shape[0] < 48 or crop.shape[1] < 48:
        return None
    if crop.shape[0] < 320:  # agrandit les petites photos pour un affichage lisible
        ratio = 320 / crop.shape[0]
        crop = cv2.resize(crop, (round(crop.shape[1] * ratio), 320), interpolation=cv2.INTER_CUBIC)
    vector = engine.embedding(image, face)
    x, y, w, h = (int(v) for v in face.box)
    return Portrait(encode_jpeg(crop), vector.flatten().astype(float).tolist(), round(face.score, 4), (x, y, w, h))
