"""Exercise the isolated mock-cloud -> CPU -> mock-cloud path."""
import argparse
import json
import time
import httpx

parser=argparse.ArgumentParser()
parser.add_argument('--portal',default='http://127.0.0.1:18085')
parser.add_argument('--mock',default='http://127.0.0.1:18086')
parser.add_argument('--query',default='Сколько активных подписчиков помещается в закрытый канал сейчас? Влияют ли непринятые приглашения?')
args=parser.parse_args()
results=[]
with httpx.Client(timeout=90) as client:
    for mode in ('ok','rate_limit','ok'):
        control=client.post(args.mock.rstrip('/')+'/control',json={'mode':mode})
        control.raise_for_status()
        if mode=='ok' and results:
            time.sleep(2)
        response=client.post(args.portal.rstrip('/')+'/api/ask',json={'query':args.query})
        response.raise_for_status()
        item=response.json()
        results.append({'mock_mode':mode,'route':item['route'],'reason':item['reason'],'answer':item['answer'],
                        'sources':[s['id']+'@'+s['version']+'#'+s['anchor'] for s in item['sources']]})
if [item['route'] for item in results]!=['cloud','local','cloud']:
    raise SystemExit('Switching sequence failed: '+json.dumps(results,ensure_ascii=False))
if not results[1]['answer'] or len({tuple(item['sources']) for item in results})!=1:
    raise SystemExit('Local answer or matching source context missing')
print(json.dumps({'test':'mock cloud -> local -> mock cloud','results':results},ensure_ascii=False,indent=2))
