import os,sys,subprocess,time,urllib.request,json,sqlite3,asyncio,tempfile
from pathlib import Path
import httpx
BASE=Path(__file__).resolve().parents[2];TMP=Path(tempfile.mkdtemp());KEY='integration-test-secret-1234567890123456789'
ports={'sales':8042,'sentinel':8040,'shop':8041}
commands=[('NOVAMARKET_VENTAS',8042,'backend.main:app',{'DATABASE_URL':'sqlite:///'+str(TMP/'sales.db'),'INTEGRATION_API_KEY':KEY,'SENTINEL_URL':'http://localhost:8040','SHOP_URL':'http://localhost:8041','ADMIN_PASSWORD':'sales-test-password-only'}),('SENTINEL',8040,'backend.main:app',{'DATABASE_URL':'sqlite:///'+str(TMP/'sentinel.db'),'AI_MODE':'demo','TECHNICIAN_PASSWORD':'sentinel-test-password-only','INTEGRATION_API_KEY':KEY,'NOVAMARKET_MCP_URL':'http://127.0.0.1:8042/mcp/','NOVAMARKET_SALES_URL':'http://localhost:8042','NOVAMARKET_SHOP_URL':'http://localhost:8041'}),('NOVAMARKET_TIENDA',8041,'gateway:app',{'SALES_API_URL':'http://127.0.0.1:8042','SALES_PUBLIC_URL':'http://localhost:8042'})]
procs=[]
try:
 for folder,port,entry,vars in commands:
  log=open(TMP/(folder+'-split.log'),'w')
  procs.append(subprocess.Popen([sys.executable,'-m','uvicorn',entry,'--host','127.0.0.1','--port',str(port)],cwd=BASE/folder,env={**os.environ,**vars},stdout=log,stderr=log))
 for folder,port,entry,vars in commands:
  for _ in range(100):
   try:httpx.get(f'http://127.0.0.1:{port}/health',timeout=1,trust_env=False).raise_for_status();break
   except Exception:time.sleep(.1)
  else:raise RuntimeError('No arranca '+folder)
 sales=httpx.Client(base_url='http://127.0.0.1:8042',trust_env=False);shop=httpx.Client(base_url='http://127.0.0.1:8041',trust_env=False);sent=httpx.Client(base_url='http://127.0.0.1:8040',timeout=90,trust_env=False)
 assert sent.get('/api/runs').status_code==401
 assert sales.get('/api/sales/orders').status_code==401
 assert shop.post('/api/shop/sales',json={}).status_code==404
 assert sales.post('/mcp/',json={}).status_code==401
 assert sent.post('/api/auth/login',json={'password':'sentinel-test-password-only'}).status_code==200
 assert sales.post('/api/staff/login',json={'password':'sales-test-password-only'}).status_code==200
 products=shop.get('/api/shop/products');assert products.status_code==200,products.text
 checkout={'customer':'Julia Prueba','email':'julia@example.com','address':'Av Demo 123 Miraflores Lima','items':[{'product_id':'LAP-01','quantity':1}],'checkout_key':'test-purchase-remote-123456'}
 response=shop.post('/api/shop/checkout',json=checkout);assert response.status_code==201,response.text
 receipt=response.json();oid=receipt['order_id']
 assert shop.post('/api/shop/checkout',json=checkout).json()==receipt
 response=sales.post(f'/api/sales/orders/{oid}/process',json={'version':1,'scenario':'timeout'});assert response.status_code==200,response.text
 response=sent.get('/api/orders');assert response.status_code==200,response.text
 assert response.json()[0]['id']==oid
 run=sent.post('/api/runs',json={'objective':'Recupera el pedido bloqueado de NovaMarket y verifica el resultado','order_ids':[oid],'autonomy':'review'});assert run.status_code==202,run.text
 rid=run.json()['id']
 response=sent.post('/api/runs/'+rid+'/approve');assert response.status_code==200,response.text
 for _ in range(100):
  result=sent.get('/api/runs/'+rid).json()
  if result['status'] in ['completed','failed']:break
  time.sleep(.15)
 assert result['status']=='completed',result
 assert result['state']['results'][0]['result']=='recovered',result
 detail=sales.get('/api/sales/orders').json()[0];assert detail['fulfillment']=='ready',detail
 for action in ['ship','deliver']:
  res=sales.post(f'/api/sales/orders/{oid}/{action}',json={'version':detail['version']});assert res.status_code==200,res.text;detail=res.json()
 track=shop.post('/api/shop/tracking',json={'order_id':oid,'tracking_token':receipt['tracking_token']});assert track.json()['fulfillment']=='delivered',track.text
 assert sent.get('/api/runs/'+rid+'/report.pdf').content.startswith(b'%PDF')
 a=sqlite3.connect(TMP/'sentinel.db');b=sqlite3.connect(TMP/'sales.db')
 at={r[0] for r in a.execute("select name from sqlite_master where type='table'")};bt={r[0] for r in b.execute("select name from sqlite_master where type='table'")}
 assert 'orders' not in at and 'shop_orders' not in at and 'investigations' not in bt,(at,bt)
 print(json.dumps({'status':'passed','order_id':oid,'sentinel_tables':sorted(at),'sales_tables':sorted(bt),'remote_mcp':'real HTTP','checkout':'idempotent','delivery':'verified'}))
finally:
 for p in procs:p.terminate()
 for p in procs:p.wait(timeout=10)
