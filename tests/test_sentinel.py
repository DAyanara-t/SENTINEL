
import os,tempfile,json,base64
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
_tmp=tempfile.TemporaryDirectory();os.environ['DATABASE_URL']='sqlite:///'+str(Path(_tmp.name)/'sentinel.db');os.environ['TECHNICIAN_PASSWORD']='test-tech'
from backend.main import app
from backend.presentation import presentation,diagnosis_text
from backend.mcp_client import issue_permit
from backend.db import Session,Run

def test_normalize_and_escape():
    text=str([{'type':'text','text':'### Hallazgo\n**Verificado**','extras':{'signature':'PRIVATE'}}])
    data=presentation({'diagnosis':text});assert '<strong>Verificado</strong>' in data['diagnosis_html'];assert 'PRIVATE' not in data['diagnosis_html']
    assert '<script>' not in presentation({'diagnosis':'<script>alert(1)</script>'})['diagnosis_html']
def test_permit_requires_approval():
    state={'run_id':'r','order_ids':['NM-X'],'autonomy':'review','approved':False}
    with pytest.raises(ValueError):issue_permit(state)
    token=issue_permit({**state,'approved':True});payload=token.split('.')[0];claims=json.loads(base64.urlsafe_b64decode(payload+'='*(-len(payload)%4)))
    assert claims['order_ids']==['NM-X'] and claims['approved'] is True

def test_technical_access_and_saved_pdf():
    with TestClient(app) as c:
        assert c.get('/api/runs').status_code==401
        assert c.get('/').url.path=='/login'
        assert c.post('/api/auth/login',json={'password':'bad'}).status_code==401
        assert c.post('/api/auth/login',json={'password':'test-tech'}).status_code==200
        with Session.begin() as s:s.add(Run(id='pdf-unit',request_key='pdf-unit',objective='Informe archivado independiente de NovaMarket',status='completed',state={'order_ids':['NM-X'],'diagnosis':'### Diagnóstico\nPedido verificado.','results':[]}))
        r=c.get('/api/runs/pdf-unit/report.pdf');assert r.status_code==200 and r.content.startswith(b'%PDF')
        assert c.get('/api/runs/pdf-unit').json()['status']=='completed'
        c.post('/api/auth/logout');assert c.get('/api/runs').status_code==401
