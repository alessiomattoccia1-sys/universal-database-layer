"""Independent installation smoke test, deliberately tiny and portable."""
import sqlite3
import sys
from pathlib import Path
from engine import Layer,Policy,Sources

output=Path(sys.argv[1])
output.mkdir(parents=True)
db=output/'fixture.sqlite'
with sqlite3.connect(db) as f:
    f.execute('CREATE TABLE facts(k,v,t,tenant,payload)')
    f.executemany('INSERT INTO facts VALUES (?,?,?,?,?)',[(1,88,10,'lab','r'),(1,600,10,'alternate','r')])
base=dict(id='a01',engine='sqlite',file='fixture.sqlite',table='facts',version=1,
          file_sha256='audit-fixture',source_type='entry',target_type='target',state='declared')
query=dict(op='point',start='entry',target='target',keys=[1],day=35)
for method in ('C','D'):
    p=Policy()
    con=Sources(output,p)
    layer=Layer([base],con,output/method,method,complete=True)
    actual=layer.query(query)
    assert actual['status']=='OK' and actual['value']==[88]
    assert layer.query({**query,'tenant':'alternate'})['value']==[600]
    p.denied.add('a01')
    observed=layer.query(query)
    assert observed['status']=='DENIED' and observed['trace']==[]
    print(method,'lookup, tenant isolation, revocation verified')
    con.close()
print('CLEAN CORE PASS')

