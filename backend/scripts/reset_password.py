"""Réinitialise le mot de passe d'un utilisateur existant.

Usage : python scripts/reset_password.py --email admin@kafintech.com
"""

import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from app import models_registry  # noqa: E402,F401
from app.core.database import session_scope  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.modules.users.models import User  # noqa: E402
from app.modules.users.schemas import validate_password_strength  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--email", required=True)
    email = parser.parse_args().email.lower()

    password = getpass.getpass("Nouveau mot de passe (12 caractères min.) : ")
    if password != getpass.getpass("Confirmez le mot de passe : "):
        sys.exit("Les deux saisies sont différentes, rien n'a été modifié.")
    validate_password_strength(password)

    with session_scope() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            sys.exit(f"Aucun utilisateur {email}")
        user.password_hash = hash_password(password)
        db.commit()
    print(f"+ mot de passe mis à jour pour {email}")


if __name__ == "__main__":
    main()