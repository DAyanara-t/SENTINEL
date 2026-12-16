import uuid
from datetime import datetime,timezone
from sqlalchemy import create_engine,String,JSON,Text
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,sessionmaker
from .config import settings
class Base(DeclarativeBase):pass
def uid():return str(uuid.uuid4())
def now():return datetime.now(timezone.utc).isoformat()
engine=create_engine(settings.database_url,connect_args={'check_same_thread':False,'timeout':30} if settings.database_url.startswith('sqlite') else {},pool_pre_ping=True)
Session=sessionmaker(engine,expire_on_commit=False)
class Run(Base):
    __tablename__='investigations'
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=uid)
    request_key:Mapped[str]=mapped_column(String(100),unique=True)
    objective:Mapped[str]=mapped_column(Text)
    status:Mapped[str]=mapped_column(String(40),default='queued')
    state:Mapped[dict]=mapped_column(JSON,default=dict)
    created_at:Mapped[str]=mapped_column(String(50),default=now)
class Event(Base):
    __tablename__='events'
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=uid)
    run_id:Mapped[str]=mapped_column(String(40),index=True)
    kind:Mapped[str]=mapped_column(String(60))
    detail:Mapped[dict]=mapped_column(JSON)
    at:Mapped[str]=mapped_column(String(50),default=now)
def initialize():Base.metadata.create_all(engine)
def audit(run_id,kind,detail):
    with Session.begin() as s:s.add(Event(run_id=run_id,kind=kind,detail=detail))
