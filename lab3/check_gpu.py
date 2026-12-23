"""Check the control questions through a configured GPU-backed portal."""
import argparse
import ast
import json
import time
from pathlib import Path
import httpx

parser=argparse.ArgumentParser()
parser.add_argument('--url',default='http://127.0.0.1:18901')
parser.add_argument('--output',default='gpu-results.json')
parser.add_argument('--interval',type=float,default=25.0,help='seconds between cloud attempts')
parser.add_argument('--case',action='append',help='check only the specified case; may be repeated')
args=parser.parse_args()
if args.interval<20:
    parser.error('interval must be at least 20 seconds')
tree=ast.parse((Path(__file__).parent/'evaluate.py').read_text())
cases=ast.literal_eval(next(node.value for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id=='cases' for target in node.targets)))
if args.case:
    requested=set(args.case)
    cases=[case for case in cases if case[0] in requested]
    if not cases or len(cases)!=len(requested): parser.error('unknown case')
results=[]
with httpx.Client(timeout=100) as client:
    for number,(name,query,expected,statuses) in enumerate(cases):
        if number: time.sleep(args.interval)
        body={'query':query}
        if statuses: body['statuses']=statuses
        attempts=[]
        for attempt in range(4):
            started=time.monotonic()
            try:
                response=client.post(args.url.rstrip('/')+'/api/ask',json=body)
                response.raise_for_status()
                data=response.json()
                item={'case':name,'route':data['route'],'reason':data['reason'],'answer':data['answer'],
                      'sources':[s['id']+'@'+s['version']+'#'+s['anchor'] for s in data['sources']],
                      'expected_documents':expected,'seconds':round(time.monotonic()-started,2)}
            except (httpx.HTTPError,ValueError,KeyError) as error:
                item={'case':name,'error':type(error).__name__}
            attempts.append({k:item.get(k) for k in ('route','reason','seconds','error')})
            print(json.dumps({'case':name,'attempt':attempt+1,**attempts[-1]},ensure_ascii=False),flush=True)
            if item.get('route')=='cloud' or item.get('reason') not in ('rate_limit','cloud_unavailable') or attempt==3: break
            time.sleep(65)
        item['attempts']=attempts
        results.append(item)
        Path(args.output).write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
        if item.get('route')!='cloud':
            raise SystemExit('GPU response was not obtained; results are partial')
print('All control questions received a cloud response; review their facts and citations.')
