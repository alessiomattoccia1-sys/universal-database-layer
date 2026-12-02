"""Supply Chain Explorer interface over the frozen UDL kernel."""
import argparse
import json
from pathlib import Path
from bench import runner

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('lot',type=int)
    p.add_argument('--world',type=int,default=101)
    p.add_argument('--day',type=int,default=20)
    p.add_argument('--work',type=Path,required=True)
    opt=p.parse_args()
    src,layer=runner(opt.world,opt.work)
    try:
        queries={}
        for target in ('vehicle','component','supplier','delivery'):
            queries[target]=layer.query(dict(op='point',start='lot',target=target,day=opt.day,keys=[opt.lot]))
        print(json.dumps({'lot':opt.lot,'world':opt.world,'sources':'physical synthetic fixture',
                          'queries':queries,'product_catalog':'unavailable in this fixture'},indent=2))
    finally:
        src.close()

