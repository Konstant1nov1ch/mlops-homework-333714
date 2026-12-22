from fastapi.testclient import TestClient
from mock_cloud import app, state

def test_mock_cloud_switches_without_real_credentials():
    state.update(mode='ok', calls=0)
    request={'messages':[{'role':'user','content':'Вопрос\n[1] Документ (Действует): Действует лимит 5000.'}]}
    with TestClient(app) as client:
        assert client.post('/v1/chat/completions',json=request).status_code==401
        headers={'Authorization':'Bearer demo-only'}
        assert client.post('/v1/chat/completions',json=request,headers=headers).json()['choices'][0]['message']['content']=='Действует лимит 5000 [1].'
        client.post('/control',json={'mode':'rate_limit'})
        limited=client.post('/v1/chat/completions',json=request,headers=headers)
        assert limited.status_code==429 and limited.headers['Retry-After']=='1'
        client.post('/control',json={'mode':'ok'})
        assert client.post('/v1/chat/completions',json=request,headers=headers).status_code==200
