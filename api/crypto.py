import os
from cryptography.fernet import Fernet

_MASTER_KEY = os.environ.get("ZTB_MASTER_KEY")
if not _MASTER_KEY:
    raise RuntimeError("ZTB_MASTER_KEY manquante dans l'environnement (.env)")

_fernet = Fernet(_MASTER_KEY.encode())

def encrypt_secret(plain: str) -> str:
    return _fernet.encrypt(plain.encode()).decode()

def decrypt_secret(token: str) -> str:
    return _fernet.decrypt(token.encode()).decode()
