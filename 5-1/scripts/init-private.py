"""Genera credenciales locales sin mostrarlas ni sobrescribirlas."""
from pathlib import Path
import os
import secrets
root = Path(__file__).resolve().parents[1]
private = root / 'private'
private.mkdir(mode=0o700, exist_ok=True)
path = private / 'wowza.env'
if not path.exists():
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as output:
        output.write('WSE_MGR_USER=wowza\nWSE_MGR_PASS=' + secrets.token_urlsafe(24) + '\n')
print('Configuración privada preparada (sin mostrar credenciales).')
