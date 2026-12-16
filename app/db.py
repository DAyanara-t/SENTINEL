import uuid
from datetime import datetime, timezone
from sqlalchemy import create_engine, String, JSON, Integer, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from .config import settings
class Base(DeclarativeBase): pass
def uid(): return str(uuid.uuid4())
def now(): return datetime.now(timezone.utc).isoformat()
engine=create_engine(settings.database_url,connect_args={'check_same_thread':False,'timeout':30} if settings.database_url.startswith('sqlite') else {},pool_pre_ping=True)
Session=sessionmaker(engine,expire_on_commit=False)
class Order(Base):
    __tablename__='orders'
    id:Mapped[str]=mapped_column(String(40),primary_key=True)
    customer:Mapped[str]=mapped_column(String(100))
    error:Mapped[str]=mapped_column(String(40))
    status:Mapped[str]=mapped_column(String(40),default='blocked')
    attempts:Mapped[int]=mapped_column(Integer,default=0)
class Run(Base):
    __tablename__='investigations'
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=uid)
    request_key:Mapped[str]=mapped_column(String(100),unique=True)
    objective:Mapped[str]=mapped_column(Text)
    status:Mapped[str]=mapped_column(String(40),default='queued')
    state:Mapped[dict]=mapped_column(JSON,default=dict)
    created_at:Mapped[str]=mapped_column(String(50),default=now)
class Ticket(Base):
    __tablename__='tickets'
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=uid)
    key:Mapped[str]=mapped_column(String(150),unique=True)
    order_id:Mapped[str]=mapped_column(String(40))
    reason:Mapped[str]=mapped_column(Text)
    created_at:Mapped[str]=mapped_column(String(50),default=now)
class Action(Base):
    __tablename__='actions'
    key:Mapped[str]=mapped_column(String(150),primary_key=True)
    order_id:Mapped[str]=mapped_column(String(40))
    result:Mapped[dict]=mapped_column(JSON)
class Event(Base):
    __tablename__='events'
    id:Mapped[str]=mapped_column(String(40),primary_key=True,default=uid)
    run_id:Mapped[str]=mapped_column(String(40),index=True)
    kind:Mapped[str]=mapped_column(String(60))
    detail:Mapped[dict]=mapped_column(JSON)
    at:Mapped[str]=mapped_column(String(50),default=now)
def initialize():
    Base.metadata.create_all(engine)
    with Session() as s:
        if s.get(Order,'NM-1001') is None:
            s.add_all([Order(id='NM-1001',customer='Lucía Torres',error='timeout'),Order(id='NM-1002',customer='Mateo Rojas',error='missing_address'),Order(id='NM-1003',customer='Valeria Díaz',error='inventory_conflict'),Order(id='NM-1004',customer='Bruno Vega',error='persistent_timeout')]);s.commit()
def audit(run_id,kind,detail):
    with Session() as s:s.add(Event(run_id=run_id,kind=kind,detail=detail));s.commit()
