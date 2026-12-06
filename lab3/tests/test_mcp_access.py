from fastapi.testclient import TestClient
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from server import MCPAccess

async def ok(request):
    return JSONResponse({'ok': True})

def test_mcp_requires_token_and_checks_origin():
    app=Starlette(routes=[Route('/mcp',ok,methods=['GET','POST']),Route('/health',ok)])
    with TestClient(MCPAccess(app,'secret',{'https://portal.example'})) as client:
        assert client.get('/health').status_code==200
        assert client.get('/mcp').status_code==401
        assert client.post('/mcp',headers={'Authorization':'Bearer wrong'}).status_code==401
        assert client.post('/mcp',headers={'Authorization':'Bearer secret','Origin':'https://evil.example'}).status_code==403
        assert client.get('/mcp',headers={'Authorization':'Bearer secret','Origin':'https://portal.example'}).status_code==200
        assert client.get('/mcp',headers={'Authorization':'Bearer secret'}).status_code==200
