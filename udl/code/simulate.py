# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Parametric backend using the same describe/read contract as physical connectors."""
import math
import time
import zlib
from pathlib import Path
from engine import Layer,Sources,Policy,digest

SIZES=[10**12,10**13,10**14,10**15,10**16,10**17,10**18]
COUNTS=[32,100,350,1000,10000,50000,100000]


def calibrate(measured):
    small=measured['volume-55000']
    big=measured['volume-550000']
    heldout=measured['volume-220000']
    x0,x1=small['physical_bytes'],big['physical_bytes']
    p0,p1=small['point_sources']['p50'],big['point_sources']['p50']
    s0,s1=small['scan_sources']['p50'],big['scan_sources']['p50']
    p_gain=max(0,(p1-p0)/math.log(x1/x0))
    if s1>s0:
        s_rate=(x1-x0)/(s1-s0)
    else:
        s_rate=x1/s1
    ref={'reference_bytes':x0,'indexed_ref_s':p0,'indexed_log_penalty_s':p_gain,
         'scan_bytes_per_s':s_rate,'scan_fixed_s':max(0,s0-x0/s_rate),'holdout_bytes':heldout['physical_bytes']}
    h=heldout['physical_bytes']
    pred_point=p0+p_gain*math.log(h/x0)
    pred_scan=ref['scan_fixed_s']+h/s_rate
    for kind,pred in (('point',pred_point),('scan',pred_scan)):
        observed=heldout[kind+'_sources']['p50']
        ref[kind+'_holdout']=dict(measured_s=observed,predicted_s=pred,absolute_relative_error=abs(pred-observed)/observed)
    return ref


class Model:
    def __init__(self,total_bytes,sources,profile):
        self.b=total_bytes
        self.s=sources
        self.fit=profile
        self.per_source=max(1,total_bytes//max(sources,1))
        self.per_row=1800
        self.rows=max(1,self.per_source//self.per_row)
        self.partitions=max(1,min(100_000,self.rows//5_000_000))
        self.connections=4
        self.bandwidth=250_000_000

    def describe(self, edge):
        return ['k','v','t','tenant','payload']

    def read(self, edge,keys,day,tenant):
        if edge.get('simulate_faults') and zlib.crc32(str(keys).encode())%101==0:
            raise OSError('parametric unavailability')
        shard=max(1,self.rows//self.partitions)
        effective_rows=max(1,min(self.rows,shard*max(1,len(keys or []))))
        if keys is None:
            rows=[(self.rows,self.rows*self.per_row)]
            estimated=self.fit['scan_fixed_s']+(self.per_source/self.fit['scan_bytes_per_s'])
            bytes_read=self.per_source
        else:
            rows=[(int(k),int(k)+edge['step'],10) for k in keys
                  if isinstance(k,int) and 1<=k<=self.rows and day>=10]
            indexed_bytes=max(self.per_row,self.per_source//self.partitions)
            ratio=max(1,indexed_bytes/self.fit['reference_bytes'])
            equality=max(1,len(keys))
            if edge.get('indexed',True):
                bytes_read=4096*math.ceil(math.log(max(2,shard),128))*equality
                estimated=self.fit['indexed_ref_s']+self.fit['indexed_log_penalty_s']*math.log(ratio)
            else:
                bytes_read=effective_rows*self.per_row
                estimated=self.fit['scan_fixed_s']+bytes_read/self.fit['scan_bytes_per_s']
        skew=edge.get('skew',1)
        return rows,dict(simulated_rows=self.rows,partitions=self.partitions,skew=skew,simulated_read_bytes=bytes_read,
                         simulated_service_s=estimated*skew+len(rows)*32/self.bandwidth,
                         simulated_bandwidth=self.bandwidth,simulated_concurrency=self.connections)


class Catalog:
    def __init__(self,sources,structures,branch,depth,faults):
        self.count=sources
        self.structures=structures
        self.branch=branch
        self.depth=depth
        self.faults=faults

    def __iter__(self):
        # Every structure descriptor passes through the layer's admission scan.
        for i in range(self.structures):
            route=i<self.depth
            competing=self.depth<=i<self.depth+self.branch
            a='entry' if i==0 or competing else f'h{i}'
            b='goal' if i==self.depth-1 else f'h{i+1}' if route else f'candidate{i%8192}'
            yield dict(id=f'v{i}',file=f's{i%self.count}',table=f't{i%997}',engine='virtual',
                       source_type=a,target_type=b,version=1+i%3,
                       file_sha256=digest([i,1+i%3]) if route or competing else None,step=i%12+1,
                       simulate_faults=self.faults,skew=1+(i%7)/15,
                       indexed=(i%5!=4),
                       state='declared' if route or competing else 'candidate')


def run(measured, work):
    fit=calibrate(measured)
    rows=[]
    for fam in 'ABC':
        for i,(size,sv) in enumerate(zip(SIZES,COUNTS)):
            if fam=='A':
                s,b,n,depth=32,size,0,2
            elif fam=='B':
                s,b,n,depth=sv,10**15,i*10,3
            else:
                s,b,n,depth=sv,size,i*18,min(7,i+2)
            v=Model(b,s,fit)
            src=Sources(work,Policy(),virtual=v)
            c=Catalog(s,s*10,n,depth,fam=='C')
            started=time.perf_counter()
            layer=Layer(c,src,Path(work)/f'{fam}-{s}-{b}',complete=True)
            after=time.perf_counter()
            direct=layer.query(dict(op='point',start='entry',target='goal',keys=[12],day=35))
            scan=layer.query(dict(op='scan',start='entry',target='h1',keys=None,day=35))
            result=[12+sum(range(1,depth+1))]
            rows.append(dict(family=fam,total_bytes_simulated=b,virtual_sources=s,virtual_structures=s*10,
                 admitted_branches=n,depth=depth,catalog_wall_s=after-started,point=direct,
                 point_oracle_correct=direct['status']=='OK' and direct['value']==result,
                 scan=scan,events=src.trace,actual_layer_s=layer.timings,
                 source_schedule='serial caller; concurrency capacity is a model parameter',
                 assumption='equal source bytes with per-source row skew pressure multiplier',
                 model_config=dict(rows=v.rows,partitions=v.partitions,bandwidth=v.bandwidth,concurrency=v.connections)))
            print('simulation',fam,s,b,direct['status'],flush=True)
    return dict(calibration=fit,scenarios=rows)

