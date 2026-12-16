import json,hashlib,hmac,time,base64
import httpx
from langchain_mcp_adapters.client import MultiServerMCPClient
from .config import settings

def http_client(headers=None,timeout=None,auth=None):
    return httpx.AsyncClient(headers=headers,timeout=timeout or 30,auth=auth,follow_redirects=True,trust_env=False)
def client():
    return MultiServerMCPClient({'novamarket':{'transport':'streamable_http','httpx_client_factory':http_client,'url':settings.novamarket_mcp_url,'headers':{'Authorization':'Bearer '+settings.integration_api_key}}})
def issue_permit(state):
    if state.get('autonomy')=='review' and not state.get('approved'):raise ValueError('La investigación no fue aprobada')
    claims={'iss':'sentinel','run_id':state['run_id'],'order_ids':state['order_ids'],'approved':True,'exp':int(time.time())+600}
    payload=base64.urlsafe_b64encode(json.dumps(claims,separators=(',',':')).encode()).decode().rstrip('=')
    signature=hmac.new(settings.integration_api_key.encode(),payload.encode(),hashlib.sha256).hexdigest()
    return payload+'.'+signature
async def invoke(tools,name,args):
    tool=next(t for t in tools if t.name==name)
    value=await tool.ainvoke(args)
    if isinstance(value,str):return json.loads(value)
    if isinstance(value,dict):return value
    values=[json.loads(x['text']) for x in value if isinstance(x,dict) and x.get('type')=='text']
    if name in ('list_orders','list_tickets'):
        if len(values)==1 and isinstance(values[0],list):return values[0]
        return values
    if not values:raise ValueError('La herramienta MCP no devolvió datos')
    return values[0]
async def remote(name,args=None):
    tools=await client().get_tools()
    return await invoke(tools,name,args or {})
