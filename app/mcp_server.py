"""Local MCP stdio servers. Internal trusted processes; not public HTTP APIs."""
import sys
from mcp.server.fastmcp import FastMCP
from . import operations as ops
server=FastMCP('sentinel-'+sys.argv[1])
if sys.argv[1]=='operations':
    server.tool()(ops.list_orders)
    server.tool()(ops.get_order)
    server.tool()(ops.get_runbook)
    server.tool()(ops.retry_order_sync)
else:
    server.tool()(ops.create_ticket)
if __name__=='__main__':server.run(transport='stdio')
