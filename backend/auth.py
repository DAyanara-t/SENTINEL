
import secrets,hashlib
from datetime import datetime,timezone,timedelta
from fastapi import APIRouter,Request,Response,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import String
from sqlalchemy.orm import Mapped,mapped_column
from .db import Base,Session,now
from .config import settings
router=APIRouter()
class TechnicianSession(Base):
    __tablename__='technician_sessions'
    token_hash:Mapped[str]=mapped_column(String(64),primary_key=True)
    expires_at:Mapped[str]=mapped_column(String(50))
def hashed(value):return hashlib.sha256(value.encode()).hexdigest()
def logged_in(request):
    with Session() as s:
        token=s.get(TechnicianSession,hashed(request.cookies.get('sentinel_session','')))
        return bool(token and token.expires_at>now())
class Login(BaseModel):password:str=Field(min_length=1,max_length=200)
@router.post('/api/auth/login')
def login(body:Login,response:Response):
    if not secrets.compare_digest(body.password.encode(),settings.technician_password.encode()):raise HTTPException(401,'Contraseña incorrecta')
    value=secrets.token_urlsafe(32)
    with Session.begin() as s:s.add(TechnicianSession(token_hash=hashed(value),expires_at=(datetime.now(timezone.utc)+timedelta(hours=8)).isoformat()))
    response.set_cookie('sentinel_session',value,httponly=True,samesite='strict',max_age=28800)
    return {'authenticated':True}
@router.post('/api/auth/logout')
def logout(request:Request,response:Response):
    with Session.begin() as s:
        x=s.get(TechnicianSession,hashed(request.cookies.get('sentinel_session','')))
        if x:s.delete(x)
    response.delete_cookie('sentinel_session');return {'authenticated':False}
