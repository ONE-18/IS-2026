"""Genera contraseñas locales sin mostrarlas. No se incluyen en Git."""
from pathlib import Path
import os
import secrets
private = Path(__file__).resolve().parent / 'private'
private.mkdir(mode=0o700, exist_ok=True)
path = private / 'accounts.env'
if not path.exists():
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'w') as f:
        for variable in ('CLAVEBOT', 'CLAVEALUMNO', 'CLAVECOMPANERO'):
            f.write(variable + '=' + secrets.token_urlsafe(18) + '\n')
print('Credenciales privadas preparadas; no se muestran.')
