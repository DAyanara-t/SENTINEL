import os,tempfile,asyncio
from pathlib import Path
_tmp=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+str(Path(_tmp.name)/'test.db')
os.environ['AI_MODE']='demo'
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app
from app.db import Session,Run,Order,Ticket,Action,initialize
from app.operations import retry_order_sync

def test_end_to_end_real_mcp():
    with TestClient(app) as c:
        assert c.get('/health').status_code==200
        payload={'objective':'Investiga y recupera los pedidos bloqueados','autonomy':'review','order_ids':['NM-1001','NM-1002','NM-1003','NM-1004'],'request_key':'e2e'}
        r=c.post('/api/runs',json=payload).json();rid=r['id']
        assert r['status']=='awaiting_approval'
        with Session() as s: assert s.get(Order,'NM-1001').attempts==0
        assert c.post('/api/runs/'+rid+'/approve').status_code==200
        detail=c.get('/api/runs/'+rid).json()
        assert detail['status']=='completed',detail
        results={v['order_id']:v['result'] for v in detail['state']['results']}
        assert results=={'NM-1001':'recovered','NM-1002':'escalated','NM-1003':'escalated','NM-1004':'escalated'}
        assert len(c.get('/api/tickets').json())==3
        assert c.post('/api/runs',json=payload).json()['id']==rid
        assert c.post('/api/runs/'+rid+'/approve').status_code==409
        assert c.get('/').status_code==200
        assert c.get('/static/tailwind.css').status_code==200

def test_policy_and_idempotency():
    initialize()
    with Session() as s:
        r=Run(id='policy',request_key='policy',objective='test',status='running',state={'order_ids':['NM-1001'],'autonomy':'review','approved':False});s.add(r);s.commit()
    try:retry_order_sync('NM-1001','policy')
    except ValueError:pass
    else:raise AssertionError('Se permitió sin aprobación')
    with Session() as s:
        r=s.get(Run,'policy');r.state={**r.state,'approved':True,'order_ids':['NM-1001','NM-1003']};s.commit()
    try:retry_order_sync('NM-1003','policy')
    except ValueError:pass
    else:raise AssertionError('Se permitió cambiar inventario')
    try:retry_order_sync('NM-1002','policy')
    except ValueError:pass
    else:raise AssertionError('Se permitió salir del alcance')
    with Session() as s:
        # Reuse persisted action result from end-to-end run without changing order again.
        action=s.scalar(select(Action).where(Action.order_id=='NM-1001'))
        if action:
            rid=action.key.split(':retry:')[0]
            assert retry_order_sync('NM-1001',rid)==action.result

def test_invalid_scope_and_rejection():
    with TestClient(app) as c:
        assert c.post('/api/runs',json={'objective':'Investiga pedidos','order_ids':['BAD']}).status_code==422
        r=c.post('/api/runs',json={'objective':'Revisar sin ejecutar','order_ids':['NM-1002'],'request_key':'reject'}).json()
        assert c.post('/api/runs/'+r['id']+'/reject').status_code==200
        assert c.post('/api/runs/'+r['id']+'/approve').status_code==409

def test_gemini_investigator_with_mocked_provider(monkeypatch):
    from app import graph as module
    from app.config import settings
    from langchain_core.messages import AIMessage
    import langchain_google_genai
    called={}
    class FakeAgent:
        async def ainvoke(self,payload,config):
            called['payload']=payload
            return {'messages':[AIMessage(content='Diagnóstico de prueba con proveedor simulado.',usage_metadata={'input_tokens':12,'output_tokens':8,'total_tokens':20})]}
    def factory(model,tools,system_prompt):
        called['tools']=[t.name for t in tools]
        return FakeAgent()
    monkeypatch.setattr(module,'create_agent',factory)
    monkeypatch.setattr(langchain_google_genai,'ChatGoogleGenerativeAI',lambda **kwargs:object())
    monkeypatch.setattr(settings,'ai_mode','gemini')
    monkeypatch.setattr(settings,'gemini_api_key','fake-test-key')
    monkeypatch.setattr(settings,'gemini_model','fake-test-model')
    with TestClient(app) as c:
        r=c.post('/api/runs',json={'objective':'Diagnostica el pedido sin modificar datos personales','order_ids':['NM-1002'],'autonomy':'auto','request_key':'mock-gemini'}).json()
        d=c.get('/api/runs/'+r['id']).json()
        assert d['status']=='completed',d
        assert set(called['tools'])=={'get_order','get_runbook'}
        assert d['state']['usage']=={'input_tokens':12,'output_tokens':8,'llm_calls':1}

def test_resume_avoids_duplicate_tickets():
    with TestClient(app) as c:
        r=c.post('/api/runs',json={'objective':'Analiza el conflicto del pedido','order_ids':['NM-1003'],'autonomy':'auto','request_key':'resume'}).json()
        rid=r['id']
        assert c.get('/api/runs/'+rid).json()['status']=='completed'
        before=len(c.get('/api/tickets').json())
        with Session() as s:
            record=s.get(Run,rid);record.status='failed';s.commit()
        assert c.post('/api/runs/'+rid+'/resume').status_code==200
        assert c.get('/api/runs/'+rid).json()['status']=='completed'
        assert len(c.get('/api/tickets').json())==before

def test_missing_gemini_config_is_rejected(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings,'ai_mode','gemini')
    monkeypatch.setattr(settings,'gemini_api_key','')
    with TestClient(app) as c:
        assert c.post('/api/runs',json={'objective':'Investiga pedidos bloqueados','order_ids':['NM-1001']}).status_code==422

def test_diagnosis_legacy_normalization_and_html_safety():
    from app.presentation import diagnosis_text,presentation
    legacy=str([{'type':'text','text':'### Diagnóstico\n\n**NM-1001** recuperado.','extras':{'signature':'PRIVATE_METADATA'}}])
    assert diagnosis_text(legacy)=='### Diagnóstico\n\n**NM-1001** recuperado.'
    data=presentation({'diagnosis':legacy})
    assert '<h3>Diagnóstico</h3>' in data['diagnosis_html']
    assert '<strong>NM-1001</strong>' in data['diagnosis_html']
    assert 'PRIVATE_METADATA' not in data['diagnosis_html']
    unsafe=presentation({'diagnosis':'<script>alert(1)</script>\n[bad](javascript:alert(1))'})['diagnosis_html']
    assert '<script>' not in unsafe
    assert 'href="javascript:' not in unsafe

def test_report_pdf_and_old_saved_diagnosis():
    from io import BytesIO
    from pypdf import PdfReader
    with TestClient(app) as c:
        with Session() as s:
            s.add(Run(id='pdf-legacy',request_key='pdf-legacy',objective='Informe con evidencia y metadatos antiguos',status='completed',state={'order_ids':['NM-1001'],'diagnosis':str([{'type':'text','text':'### Evidencia\n\nEl pedido **NM-1001** fue recuperado.\n\n- Verificación completada.','extras':{'signature':'SECRET_SIGNATURE'}}]),'results':[{'order_id':'NM-1001','result':'recovered'}]}));s.commit()
        d=c.get('/api/runs/pdf-legacy').json()
        assert d['presentation']['diagnosis'].startswith('### Evidencia')
        response=c.get('/api/runs/pdf-legacy/report.pdf')
        assert response.status_code==200
        assert response.headers['content-type']=='application/pdf'
        assert 'attachment;' in response.headers['content-disposition']
        text='\n'.join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)
        assert 'NM-1001' in text and 'Diagnóstico' in text
        assert 'SECRET_SIGNATURE' not in text
        assert 'Resultados verificados' not in text
        assert c.get('/api/runs/nonexistent/report.pdf').status_code==404
