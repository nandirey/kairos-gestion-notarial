from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from jwt.exceptions import InvalidTokenError
import jwt

from app.infrastructure.database.session import get_async_session
from app.core.security import SECRET_KEY, ALGORITHM
from app.models.core import Usuario
from app.services.usuario_service import UsuarioService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_async_session)
) -> Usuario:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
    except InvalidTokenError:
        raise credentials_exception
        
    import uuid
    try:
        user_id_uuid = uuid.UUID(user_id_str)
    except ValueError:
        raise credentials_exception
        
    user = await UsuarioService.get_usuario(db, id_usuario=user_id_uuid)
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(
    current_user: Usuario = Depends(get_current_user)
) -> Usuario:
    if not current_user.activo:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
