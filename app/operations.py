from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from .db import Session,Order,Action,Ticket,Run,Event

def list_orders():
    """Listar pedidos ficticios con estado, error e intentos de recuperación."""
    with Session() as s:
        return [{'id':o.id,'customer':o.customer,'error':o.error,'status':o.status,'attempts':o.attempts} for o in s.scalars(select(Order).order_by(Order.id))]
def get_order(order_id:str):
    """Consultar evidencia actual de un pedido NovaMarket por su identificador."""
    return next((o for o in list_orders() if o['id']==order_id),{'error':'not_found'})
def get_runbook():
    """Consultar procedimientos aprobados para los cuatro tipos de incidentes."""
    return {'timeout':'Reintentar sincronización una vez y verificar estado.','persistent_timeout':'Un reintento; si persiste, escalar.','missing_address':'Solicitar corrección humana; no inventar datos.','inventory_conflict':'Escalar a inventario; no alterar existencias.'}
def retry_order_sync(order_id:str,run_id:str):
    """Reintentar una sincronización temporal dentro de una investigación autorizada."""
    key=run_id+':retry:'+order_id
    try:
        with Session.begin() as s:
            old=s.get(Action,key)
            if old:return old.result
            r=s.get(Run,run_id)
            if not r or r.status!='running' or order_id not in r.state.get('order_ids',[]):raise ValueError('Investigación o alcance no válido')
            if r.state.get('autonomy')=='review' and not r.state.get('approved'):raise ValueError('Falta aprobación de esta investigación y alcance')
            o=s.get(Order,order_id)
            if not o or o.error not in ('timeout','persistent_timeout'):raise ValueError('Política: solo reintentos temporales')
            if o.status!='blocked':return {'status':o.status,'order_id':o.id,'changed':False}
            if o.attempts>=1:return {'status':'blocked','order_id':o.id,'changed':False,'reason':'Límite de un intento por pedido'}
            status='recovered' if o.error=='timeout' else 'blocked'
            changed=s.execute(update(Order).where(Order.id==order_id,Order.attempts==0,Order.status=='blocked').values(attempts=1,status=status)).rowcount
            if not changed:raise ValueError('Pedido modificado concurrentemente; volver a consultar')
            result={'status':status,'order_id':order_id,'changed':True}
            s.add(Action(key=key,order_id=order_id,result=result))
            s.add(Event(run_id=run_id,kind='action',detail=result))
            return result
    except IntegrityError:
        with Session() as s:
            old=s.get(Action,key)
            if old:return old.result
        raise

def create_ticket(order_id:str,run_id:str,reason:str):
    """Escalar un pedido del alcance a un ticket idempotente con su motivo."""
    key=run_id+':ticket:'+order_id
    try:
        with Session.begin() as s:
            r=s.get(Run,run_id)
            if not r or r.status!='running' or order_id not in r.state.get('order_ids',[]):raise ValueError('Alcance inválido')
            old=s.scalar(select(Ticket).where(Ticket.key==key))
            if old:return {'id':old.id,'order_id':old.order_id}
            t=Ticket(key=key,order_id=order_id,reason=reason);s.add(t);s.flush()
            s.add(Event(run_id=run_id,kind='ticket',detail={'ticket_id':t.id,'order_id':order_id,'reason':reason}))
            return {'id':t.id,'order_id':order_id}
    except IntegrityError:
        with Session() as s:
            t=s.scalar(select(Ticket).where(Ticket.key==key));return {'id':t.id,'order_id':t.order_id}
