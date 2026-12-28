import os
from datetime import datetime, timedelta
import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from database import get_db
from models import Usuario

load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "nexora-os-chave-local-desenvolvimento-2026")
ALGORITHM = "HS256"
TOKEN_EXPIRA_HORAS = 24

security = HTTPBearer()


def criar_hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_senha(senha: str, senha_hash: str) -> bool:
    try:
        return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8"))
    except Exception:
        return False


def criar_token_acesso(usuario: Usuario) -> str:
    payload = {
        "sub": str(usuario.id),
        "empresa_id": usuario.empresa_id,
        "perfil": usuario.perfil,
        "exp": datetime.utcnow() + timedelta(hours=TOKEN_EXPIRA_HORAS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def usuario_autenticado(
    credenciais: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> Usuario:
    try:
        dados = jwt.decode(credenciais.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        uid = int(dados.get("sub"))
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado.")

    usuario = db.query(Usuario).filter(Usuario.id == uid, Usuario.ativo == True).first()
    if not usuario:
        raise HTTPException(status_code=401, detail="Usuário não encontrado ou inativo.")
    return usuario
