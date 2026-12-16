import os,sys,json
from langchain_mcp_adapters.client import MultiServerMCPClient
from .config import ROOT,settings

def client():
    env={**os.environ,'DATABASE_URL':settings.database_url}
    return MultiServerMCPClient({name:{'command':sys.executable,'args':['-m','app.mcp_server',name],'transport':'stdio','cwd':str(ROOT),'env':env} for name in ('operations','tickets')})
def decode(value):
    if isinstance(value,dict):return value
    if isinstance(value,str):return json.loads(value)
    for block in value:
        if isinstance(block,dict) and block.get('type')=='text':return json.loads(block['text'])
    raise ValueError('Respuesta MCP sin JSON')
async def invoke(tools,name,args):
    t=next(t for t in tools if t.name==name)
    value=await t.ainvoke(args)
    if name=='list_orders' and isinstance(value,list):
        return [json.loads(b['text']) for b in value if isinstance(b,dict) and b.get('type')=='text']
    return decode(value)
