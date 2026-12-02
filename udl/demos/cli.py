# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Three research demos backed by the same measured Layer."""
import argparse
import json
from pathlib import Path
from bench import BANK, PG, runner
from language import local_model,interpret


def execute(name,world,work,text=None,key=7, *, banks=BANK, postgres=PG):
    flow={'automotive':('customer','delivery'),'supply':('lot','vehicle')}
    connector,layer=runner(world,work,banks=banks,postgres=postgres)
    model_info=None
    try:
        if name=='enterprise':
            text=text or 'What inspection relates to the vehicle and component trail for customer 16?'
            with local_model(work/'demo-model.log') as endpoint:
                ir,tokens,latency=interpret(endpoint,text)
            model_info=dict(question=text,tokens=tokens,latency_s=latency)
        else:
            start,target=flow[name]
            ir=dict(op='point',start=start,target=target,day=20,keys=[key])
        return dict(application=name,world=world,model=model_info,intention=ir,
                    sourcing="Physical local research fixture",answer=layer.query(ir))
    finally:
        connector.close()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('application',choices=['automotive','supply','enterprise'])
    p.add_argument('--world',type=int,default=101)
    p.add_argument('--key',type=int,default=7)
    p.add_argument('--text')
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--banks', type=Path, default=BANK)
    p.add_argument('--postgres', default=PG, help='Connection string for the isolated fixture')
    opt=p.parse_args()
    opt.work.mkdir(exist_ok=True,parents=True)
    print(json.dumps(execute(opt.application,opt.world,opt.work,opt.text,opt.key,banks=opt.banks,postgres=opt.postgres),indent=2))

