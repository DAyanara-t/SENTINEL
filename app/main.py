import asyncio,logging
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI,HTTPException,BackgroundTasks
from fastapi.responses import FileResponse, Response
from .presentation import presentation
from .reports import pdf_report
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from sqlalchemy import select,update
from sqlalchemy.exc import IntegrityError
from .config import ROOT,settings
from .db import Session,Run,Ticket,Event,initialize,audit,uid
from .operations import list_orders
from .graph import build_graph

@asynccontextmanager
async def lifespan(app):
    initialize()
    with Session() as s:
        for r in s.scalars(select(Run).where(Run.status.in_(['running','queued']))):
            r.status='interrupted'
        s.commit()
    yield
app=FastAPI(title='SENTINEL · NovaMarket',version='0.2.0',lifespan=lifespan)
app.mount('/static',StaticFiles(directory=ROOT/'app/static'),name='static')
class NewRun(BaseModel):
    objective:str=Field(min_length=10,max_length=1500)
    order_ids:list[str]=Field(min_length=1,max_length=20)
    autonomy:Literal['auto','review']='review'
    request_key:str=Field(default_factory=uid,min_length=1,max_length=100)
def view(r):return {'id':r.id,'objective':r.objective,'status':r.status,'state':r.state,'created_at':r.created_at}
async def execute(rid):
    try:
        with Session() as s:
            changed=s.execute(update(Run).where(Run.id==rid,Run.status.in_(['queued','interrupted'])).values(status='running')).rowcount;s.commit()
            if not changed:return
            state=s.get(Run,rid).state
        graph=await build_graph()
        async with asyncio.timeout(180):
            result=await graph.ainvoke(state)
        with Session() as s:r=s.get(Run,rid);r.state=result;r.status='completed';s.commit()
    except Exception as exc:
        logging.exception('Investigación fallida %s',rid)
        with Session() as s:
            r=s.get(Run,rid);r.status='failed';r.state={**r.state,'error':f'Falló la ejecución ({type(exc).__name__}). Revisa consola, dependencias y configuración.'};s.commit()
        audit(rid,'failure',{'error_type':type(exc).__name__})
@app.get('/')
def home():return FileResponse(ROOT/'app/static/index.html')
@app.get('/health')
def health():return {'status':'ok','mode':settings.ai_mode,'version':'0.2.0'}
@app.get('/api/config')
def config():return {'mode':settings.ai_mode,'model':settings.gemini_model,'gemini_configured':bool(settings.gemini_api_key),'scope':'Simulador local. Sin autenticación de usuarios en v0.1.'}
@app.get('/api/orders')
def orders():return list_orders()
@app.get('/api/tickets')
def tickets():
    with Session() as s:return [{'id':t.id,'order_id':t.order_id,'reason':t.reason} for t in s.scalars(select(Ticket))]
@app.get('/api/runs')
def runs():
    with Session() as s:return [view(r) for r in s.scalars(select(Run).order_by(Run.created_at.desc()).limit(100))]
@app.get('/api/runs/{rid}')
def run(rid:str):
    with Session() as s:
        r=s.get(Run,rid)
        if not r:raise HTTPException(404,'Investigación inexistente')
        return {**view(r),'presentation':presentation(r.state),'events':[{'kind':e.kind,'detail':e.detail,'at':e.at} for e in s.scalars(select(Event).where(Event.run_id==rid).order_by(Event.at))]}
@app.post('/api/runs',status_code=202)
def create(req:NewRun,background:BackgroundTasks):
    known={o['id'] for o in list_orders()}
    if not set(req.order_ids)<=known:raise HTTPException(422,'Pedidos desconocidos')
    if settings.ai_mode not in ('demo','gemini'):raise HTTPException(422,'AI_MODE debe ser demo o gemini')
    if settings.ai_mode=='gemini' and (not settings.gemini_api_key or not settings.gemini_model):raise HTTPException(422,'Configura GEMINI_API_KEY y GEMINI_MODEL en .env y reinicia')
    try:
        with Session() as s:
            old=s.scalar(select(Run).where(Run.request_key==req.request_key))
            if old:return view(old)
            rid=uid();state={'run_id':rid,'objective':req.objective,'order_ids':sorted(set(req.order_ids)),'autonomy':req.autonomy,'approved':False}
            r=Run(id=rid,request_key=req.request_key,objective=req.objective,status='awaiting_approval' if req.autonomy=='review' else 'queued',state=state)
            s.add(r);s.commit();response=view(r)
    except IntegrityError:
        with Session() as s:return view(s.scalar(select(Run).where(Run.request_key==req.request_key)))
    audit(rid,'created',{'scope':state['order_ids'],'autonomy':req.autonomy,'mode':settings.ai_mode})
    if req.autonomy=='auto':background.add_task(execute,rid)
    return response
@app.post('/api/runs/{rid}/approve')
def approve(rid:str,background:BackgroundTasks):
    with Session() as s:
        r=s.get(Run,rid)
        if not r:raise HTTPException(404)
        if r.status!='awaiting_approval':raise HTTPException(409,'Estado no aprobable')
        state={**r.state,'approved':True}
        changed=s.execute(update(Run).where(Run.id==rid,Run.status=='awaiting_approval').values(status='queued',state=state)).rowcount;s.commit()
        if not changed:raise HTTPException(409)
    audit(rid,'approval',{'scope':state['order_ids'],'policy':'Solo reintento temporal y tickets; sin modificación de datos'})
    background.add_task(execute,rid);return {'status':'queued'}
@app.post('/api/runs/{rid}/reject')
def reject(rid:str):
    with Session() as s:
        changed=s.execute(update(Run).where(Run.id==rid,Run.status=='awaiting_approval').values(status='rejected')).rowcount;s.commit()
        if not changed:raise HTTPException(409)
    audit(rid,'rejected',{});return {'status':'rejected'}
@app.post('/api/runs/{rid}/resume')
def resume(rid:str,background:BackgroundTasks):
    with Session() as s:
        r=s.get(Run,rid)
        if not r or r.status not in ('interrupted','failed'):raise HTTPException(409)
        changed=s.execute(update(Run).where(Run.id==rid,Run.status.in_(['interrupted','failed'])).values(status='queued')).rowcount;s.commit()
        if not changed:raise HTTPException(409)
    audit(rid,'resume',{'strategy':'Reejecutar grafo con acciones idempotentes; sin checkpoints LangGraph en v0.1'})
    background.add_task(execute,rid);return {'status':'queued'}

@app.get('/api/runs/{rid}/report.pdf')
def download_pdf(rid:str):
    with Session() as s:
        r=s.get(Run,rid)
        if not r:raise HTTPException(404,'Investigación inexistente')
        data=pdf_report(r)
    return Response(data,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="SENTINEL_informe_{rid[:8]}.pdf"'})
