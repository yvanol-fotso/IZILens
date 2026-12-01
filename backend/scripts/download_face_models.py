"""Télécharge les modèles de visage (YuNet + SFace) dans FACE_MODELS_DIR.

Usage : python scripts/download_face_models.py
En production sans accès Internet : lancez-le sur une machine connectée et copiez le dossier var/models.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.shared.image_processing.faces import get_face_engine  # noqa: E402


def main() -> None:
    engine = get_face_engine()
    engine.preload()
    print("Modèles de visage prêts.")


if __name__ == "__main__":
    main()
