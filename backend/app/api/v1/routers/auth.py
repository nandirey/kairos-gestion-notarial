from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.session import get_async_session
from app.core.security import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from app.api.v1.schemas.usuario import Token, UsuarioResponse, UsuarioCreate
from app.services.usuario_service import UsuarioService

router = APIRouter()

@router.post("/login", response_model=Token, tags=["Auth"])
async def login_access_token(
    db: AsyncSession = Depends(get_async_session),
    form_data: OAuth2PasswordRequestForm = Depends()
) -> Token:
    """OAuth2 compatible token login, get an access token for future requests."""
    user = await UsuarioService.authenticate_usuario(
        db, email=form_data.username, password=form_data.password
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    elif not user.activo:
        raise HTTPException(status_code=400, detail="Inactive user")
        
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user.id_usuario, expires_delta=access_token_expires
    )
    return Token(access_token=access_token, token_type="bearer")

@router.post("/register", response_model=UsuarioResponse, tags=["Auth"])
async def register_user(
    user_in: UsuarioCreate,
    db: AsyncSession = Depends(get_async_session)
):
    """Create new user."""
    try:
        user = await UsuarioService.create_usuario(db, user_in)
        return user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
