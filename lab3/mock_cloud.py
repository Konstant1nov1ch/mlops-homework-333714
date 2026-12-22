"""A controllable local-only provider for demonstrating routing."""
import re
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI()
state = {'mode': 'ok', 'calls': 0}

class Mode(BaseModel):
    mode: str

@app.get('/health')
async def health():
    return {'status': 'ready'}

@app.get('/state')
async def get_state():
    return state

@app.post('/control')
async def control(value: Mode):
    if value.mode not in {'ok', 'rate_limit'}:
        raise HTTPException(400, 'unsupported mode')
    state['mode'] = value.mode
    return state

@app.post('/v1/chat/completions')
async def completion(body: dict, authorization: str | None = Header(default=None)):
    if authorization != 'Bearer demo-only':
        raise HTTPException(401, 'demo credential required')
    state['calls'] += 1
    if state['mode'] == 'rate_limit':
        return JSONResponse({'error': {'code': 'rate_limit'}}, status_code=429, headers={'Retry-After': '1'})
    content = body['messages'][-1]['content']
    first = next((line for line in content.splitlines() if line.startswith('[1] ')), '')
    text = first.split('): ', 1)[-1]
    sentence = re.split(r'(?<=[.!?])\s+', text)[0].strip().rstrip('.!?')
    if not sentence:
        raise HTTPException(400, 'no test context')
    return {'choices': [{'message': {'content': sentence + ' [1].'}}]}
