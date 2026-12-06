import hmac
import os
import sqlite3
import uvicorn
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from mcp.server.fastmcp import FastMCP
import kb

class MCPAccess:
    def __init__(self, app, token, allowed_origins):
        self.app, self.token, self.allowed_origins = app, token, allowed_origins
    async def __call__(self, scope, receive, send):
        if scope['type']=='http' and scope['path'].rstrip('/')=='/mcp':
            headers=Headers(scope=scope)
            origin=headers.get('origin')
            if origin and origin not in self.allowed_origins:
                await JSONResponse({'error':'origin forbidden'},status_code=403)(scope,receive,send); return
            authorization=headers.get('authorization','')
            if self.token and not hmac.compare_digest(authorization.encode('utf-8'),('Bearer '+self.token).encode('utf-8')):
                await JSONResponse({'error':'unauthorized'},status_code=401)(scope,receive,send); return
        await self.app(scope,receive,send)
mcp = FastMCP('line-kb', host=os.getenv('HOST', '127.0.0.1'), port=int(os.getenv('PORT', '18081')), stateless_http=True)
@mcp.custom_route('/health', methods=['GET'])
async def health(request):
    try:
        with sqlite3.connect(f'file:{kb.INDEX}?mode=ro', uri=True) as db:
            db.execute('SELECT digest FROM meta').fetchone()
        return JSONResponse({'status': 'ready'})
    except sqlite3.Error:
        return JSONResponse({'status': 'not_ready'}, status_code=503)
@mcp.tool()
def search_docs(query: str, statuses: list[str] | None = None, path: str | None = None, version: str | None = None) -> list[dict]:
    """Search document sections. Default status is Действует; pass Архив or Черновик explicitly."""
    return kb.search_docs(query, statuses, path, version)
@mcp.tool()
def get_doc(doc_id: str, version: str) -> dict:
    """Get an exact document revision."""
    doc=kb.get_doc(doc_id,version)
    if doc is None: raise ValueError('Document revision not found')
    return doc
@mcp.tool()
def list_sections() -> list[dict]:
    """List document hierarchy and revisions."""
    return kb.list_sections()
if __name__ == '__main__':
    host=os.getenv('HOST','127.0.0.1'); token=os.getenv('MCP_API_KEY','')
    if host not in ('127.0.0.1','localhost','::1') and not token:
        raise RuntimeError('MCP_API_KEY required when listening on a network interface')
    origins={x.strip() for x in os.getenv('MCP_ALLOWED_ORIGINS','').split(',') if x.strip()}
    app=MCPAccess(mcp.streamable_http_app(),token,origins)
    uvicorn.run(app,host=host,port=int(os.getenv('PORT','18081')))
