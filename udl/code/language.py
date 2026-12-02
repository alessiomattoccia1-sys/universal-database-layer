# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Local model to allowlisted intention. Database values never enter prompts."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import subprocess
import time
from urllib.request import Request, urlopen

PROMPT="""Convert the question to one JSON query intention. Do not answer the question.
Objects: customer (buyer, client), vehicle (car), component (part), lot (batch),
supplier (vendor), inspection (quality check), delivery (handover).
Return exactly {"op":"point","start":"customer","target":"vehicle","keys":[17],"day":20}
with actual fields from the user. For how many distinct results use op=count.
Day defaults to 20. If the ID is missing, op=missing, keys=[].
If the user leaves the starting entity ambiguous, op=ambiguous, keys=[].
Never choose a user's permissions. Never emit SQL.
Examples:
"At day 10, what lot contains part 31?" => {"op":"point","start":"component","target":"lot","keys":[31],"day":10}
"How many inspections followed batches 40 and 41?" => {"op":"count","start":"lot","target":"inspection","keys":[40,41],"day":20}
"What's the handover tied to 7, a vendor or a batch?" => {"op":"ambiguous","start":"supplier","target":"delivery","keys":[],"day":20}
"Find the car for the client, I don't have their ID" => {"op":"missing","start":"customer","target":"vehicle","keys":[],"day":20}
"""
ROLES=['customer','order','vehicle','component','lot','supplier','inspection','delivery']
SCHEMA={
    'type':'object','additionalProperties':False,
    'required':['op','start','target','keys','day'],
    'properties':{'op':{'type':'string','enum':['point','count','missing','ambiguous']},
                  'start':{'type':'string','enum':ROLES},'target':{'type':'string','enum':ROLES},
                  'keys':{'type':'array','items':{'type':'integer'},'maxItems':8},
                  'day':{'type':'integer'}}
}


def interpret(url,text):
    if not isinstance(text,str) or len(text)>1200:
        raise ValueError('input bound')
    body=dict(messages=[dict(role='system',content=PROMPT),dict(role='user',content=text)],
              temperature=0,seed=9021,max_tokens=108,
              response_format=dict(type='json_schema',json_schema={'name':'intent','strict':True,'schema':SCHEMA}))
    req=Request(url+'/v1/chat/completions',json.dumps(body).encode(),{'Content-Type':'application/json'})
    started=time.perf_counter()
    with urlopen(req,timeout=22) as fh:
        data=json.load(fh)
    raw=data['choices'][0]['message']['content']
    plan=json.loads(raw)
    if set(plan)!=set(SCHEMA['required']) or plan['start'] not in ROLES or plan['target'] not in ROLES:
        raise ValueError('invalid plan')
    if plan['op'] not in SCHEMA['properties']['op']['enum']:
        raise ValueError('invalid operation')
    if type(plan['day']) is not int or not 1<=plan['day']<=100:
        raise ValueError('invalid effective date')
    if not isinstance(plan['keys'],list) or len(plan['keys'])>8 or any(type(x) is not int or not 1<=x<=1000000 for x in plan['keys']):
        raise ValueError('invalid key set')
    if plan['op'] in ('point','count') and not plan['keys']:
        raise ValueError('required selector missing')
    return plan,data.get('usage',{}),time.perf_counter()-started


@contextmanager
def local_model(log):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    command=[os.environ['ME_LLAMA'],'--host','127.0.0.1','--port',str(port),
             '-m',os.environ['ME_MODEL'],'-ngl','99','-np','1','-c','1536','-t','4','-tb','4',
             '--no-webui']
    url=f'http://127.0.0.1:{port}'
    with Path(log).open('w') as stream:
        stream.write(json.dumps(command)+'\n')
        stream.flush()
        child=subprocess.Popen(command,stdout=stream,stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                if child.poll() is not None:
                    raise RuntimeError(f'model exited {child.returncode}')
                try:
                    with urlopen(url+'/health',timeout=.5) as fh:
                        if fh.status==200:
                            break
                except OSError:
                    time.sleep(.35)
            else:
                raise TimeoutError('model start')
            yield url
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()

