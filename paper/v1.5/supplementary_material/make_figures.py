# Copyright 2026 Alessio Mattoccia
# SPDX-License-Identifier: Apache-2.0
"""Deterministic vector figures from the derived editorial archive."""
import json
import math
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor

ROOT=Path(__file__).resolve().parents[1]
D=json.loads((ROOT/'supplementary_material/derived.json').read_text())
W=530
ink=HexColor('#18283b')
blue=HexColor('#146a63')
orange=HexColor('#a7452b')
slate=HexColor('#4d6074')
grid=HexColor('#dce5eb')
pale=HexColor('#eef5f4')
white=HexColor('#ffffff')
soft_rust=HexColor('#faeeea')

def new(name,h):
    c=canvas.Canvas(str(ROOT/'figures'/f'{name}.pdf'),pagesize=(W,h),invariant=True)
    c.setTitle(name)
    c.setLineCap(1)
    c.setLineJoin(1)
    return c

def tx(c,x,y,s,align='left',size=10,bold=False,color=ink):
    c.setFillColor(color)
    c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
    f={'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align]
    f(x,y,str(s))

def line(c,x,y,z,w,col=ink,width=.8,dash=None):
    c.setStrokeColor(col)
    c.setLineWidth(width)
    c.setDash(dash or [])
    c.line(x,y,z,w)
    c.setDash([])

def arrow(c,x,y,z,w,col=blue,dash=None):
    angle=math.atan2(w-y,z-x)
    line(c,x,y,z-3*math.cos(angle),w-3*math.sin(angle),col,1,dash)
    head=c.beginPath()
    head.moveTo(z,w)
    for offset in (-.5,.5):
        head.lineTo(z-5*math.cos(angle+offset),w-5*math.sin(angle+offset))
    head.close()
    c.setFillColor(col)
    c.drawPath(head,fill=1,stroke=0)

def box(c,x,y,w,h,top,lower='',shade=pale,accent=blue):
    c.setFillColor(shade)
    c.rect(x,y,w,h,fill=1,stroke=0)
    line(c,x,y,x+w,y,grid,.55)
    line(c,x,y+h,x+w,y+h,accent,1.3)
    tx(c,x+w/2,y+h/2+(3 if lower else -3),top,'center',10,True)
    if lower:
        tx(c,x+w/2,y+h/2-10,lower,'center',8,color=slate)

def marker(c,x,y,color=blue,kind='dot',solid=True):
    c.setStrokeColor(color)
    c.setFillColor(color if solid else white)
    if kind=='square':
        c.rect(x-2.7,y-2.7,5.4,5.4,stroke=1,fill=1)
    elif kind=='diamond':
        p=c.beginPath()
        p.moveTo(x,y+3.1)
        p.lineTo(x+3.1,y)
        p.lineTo(x,y-3.1)
        p.lineTo(x-3.1,y)
        p.close()
        c.drawPath(p,stroke=1,fill=1)
    else:
        c.circle(x,y,2.7,stroke=1,fill=1)

def series(c,points,color=blue,kind='dot',dash=None):
    for (x,y),(xx,yy) in zip(points,points[1:]):
        line(c,x,y,xx,yy,color,1.6,dash)
    for x,y in points:
        marker(c,x,y,color,kind)

def legend(c,x,y,text,color,kind='dot'):
    line(c,x,y+3,x+18,y+3,color,1)
    marker(c,x+9,y+3,color,kind)
    tx(c,x+23,y,text,size=9)

def panel(c,x,y,w,h,xr,yr,xt,yt,xlabel,ylabel,lx=False,ly=False):
    a=math.log10 if lx else lambda p:p
    b=math.log10 if ly else lambda p:p
    X=lambda v:x+w*(a(v)-a(xr[0]))/(a(xr[1])-a(xr[0]))
    Y=lambda v:y+h*(b(v)-b(yr[0]))/(b(yr[1])-b(yr[0]))
    for val,label in yt:
        yy=Y(val)
        line(c,x,yy,x+w,yy,grid,.55)
        tx(c,x-8,yy-3,label,'right',9,color=slate)
    for val,label in xt:
        xx=X(val)
        line(c,xx,y,xx,y-3,slate,.65)
        tx(c,xx,y-15,label,'center',9,color=slate)
    line(c,x,y,x+w,y,slate,.7)
    tx(c,x,y+h+10,ylabel,size=9,bold=True)
    tx(c,x+w/2,y-31,xlabel,'center',9)
    return X,Y

def category(n):
    return [(-.5,n-.5),[(i,str(i)) for i in range(n)]]

def diag_arch():
    c=new('01-architecture',173)
    for x,a,b in [(11,'Typed request','or bounded LLM IR'),(184,'Routing and checks','asserted ME01 catalog'),(360,'Connector execution','bounded predicates')]:
        box(c,x,105,159,40,a,b)
    arrow(c,170,125,184,125)
    arrow(c,343,125,360,125)
    box(c,11,45,159,36,'Historical ASLE','separate historical replay',white,slate)
    arrow(c,170,63,184,105,slate,[3,3])
    box(c,184,45,159,36,'B / C / D','scan / native / indexed')
    arrow(c,263,81,263,105)
    box(c,360,45,159,36,'Source evidence','version / path / result')
    arrow(c,440,105,440,81)
    tx(c,11,20,'A: explicit SQL baseline on the shared two-source fixture.',size=9,color=slate)
    c.save()

def diag_pipe():
    c=new('02-pipeline',141)
    values=[('Validate IR','roles and selector'),('Resolve paths','bounded search'),('Check policy','caller context'),('Read sources','parameterized SQL'),('Emit outcome','trace and value')]
    for i,(top,low) in enumerate(values):
        x=6+i*105
        box(c,x,57,98,36,top,low)
        if i<4:
            arrow(c,x+98,75,x+105,75)
    tx(c,6,115,'Input: typed intention + authoritative caller context',size=10,bold=True)
    tx(c,6,31,'Other dispositions: invalid, missing, ambiguous, denied, conflict, timeout, source failure.',size=9,color=slate)
    c.save()

def diag_auto():
    c=new('03-automotive',146)
    entries=D['demos'][0]['trace']
    tx(c,13,121,'Customer 7, day 20',bold=True)
    tx(c,515,121,'Delivery 59',align='right',bold=True)
    labels={'sqlite':'SQLite','duckdb':'DuckDB','parquet':'Parquet','postgres':'PostgreSQL','json':'JSON'}
    for i,e in enumerate(entries):
        x=5+i*75
        box(c,x,61,68,35,e['edge'].upper(),labels[e['backend']])
        if i<6:
            arrow(c,x+68,78,x+75,78)
    tx(c,12,33,'Seven archived physical edges, source version 1 for every edge.',size=9,color=slate)
    tx(c,12,19,'Parquet and JSON adapters execute through DuckDB.',size=9,color=slate)
    c.save()

def lookup():
    c=new('04-lookup',229)
    X,Y=panel(c,60,55,448,118,(.09,15),(0,.7),[(.1,'0.1'),(.5,'0.5'),(1,'1'),(5,'5'),(10,'10')],
         [(i/10,str(i/10)) for i in range(8)],'Stored decimal GB (log scale)','Elapsed (ms)',True)
    data=D['volume']
    for key,col,kind in [('layer',blue,'dot'),('outer',orange,'square')]:
        series(c,[(X(d['size_bytes']/1e9),Y(d[key]['p95']*1e3)) for d in data],col,kind)
    for d in data:
        xx=X(d['size_bytes']/1e9)
        lo,mid,hi=(Y(d['layer'][i]*1e3) for i in ('q25','p50','q75'))
        line(c,xx,lo,xx,hi,slate)
        line(c,xx-3,mid,xx+3,mid,slate)
    legend(c,63,200,'Layer residual p95',blue)
    legend(c,212,200,'End-to-end p95',orange,'square')
    tx(c,358,200,'IQR marks: residual (post hoc)',size=9,color=slate)
    c.save()

def scans():
    c=new('05-scans',225)
    X,Y=panel(c,62,54,446,119,(.09,15),(.07,70),
      [(.1,'0.1'),(.5,'0.5'),(1,'1'),(5,'5'),(10,'10')],[(.1,'0.1'),(1,'1'),(10,'10'),(50,'50')],
      'Stored decimal GB (log scale)','Summed connector time (s, log scale)',True,True)
    ds=D['volume']
    series(c,[(X(d['size_bytes']/1e9),Y(d['scan']['p50'])) for d in ds],orange,'diamond')
    for el in ds:
        xx=X(el['size_bytes']/1e9)
        for k,r in enumerate(el['scan_raw']):
            marker(c,xx+(-6,0,6)[k],Y(r),slate,'dot',False)
    legend(c,65,200,'Median per volume',orange,'diamond')
    tx(c,225,200,'Open circles: three observations per volume',size=9,color=slate)
    c.save()

def catalog():
    c=new('06-catalog',215)
    ticks=[(32,'32'),(100,'100'),(350,'350'),(500,'500'),(1000,'1,000')]
    x0,x1=50,310
    y0=55
    data=D['catalog']
    a=max(d['inventory_s']*1e6 for d in data)
    b=max(d['layer']['p95']*1e3 for d in data)
    for x,metric,top,maxy,user,c0 in [
        (x0,'inventory_s','Admission inventory (µs)',max(a*1.22,5),None,blue),
        (x1,'layer','Recurring layer p95 (ms)',max(b*1.22,.3),'p95',orange)]:
        ys=[(maxy*i/4,f'{maxy*i/4:.2f}'.rstrip('0').rstrip('.')) for i in range(5)]
        X,Y=panel(c,x,y0,204,107,(24,1250),(0,maxy),ticks,ys,'Physical files (log scale)',top,True)
        values=[d[metric]*1e6 if user is None else d[metric][user]*1e3 for d in data]
        series(c,[(X(d['databases']),Y(v)) for d,v in zip(data,values)],c0)
    line(c,280,54,280,176,grid,.65)
    tx(c,50,194,'Separate timing intervals and units',size=10,bold=True)
    c.save()

def bars(c,x,y,w,h,items,cap,ticks,ylabel,xlabel,log=False,bottom=0,col=blue):
    X,Y=panel(c,x,y,w,h,(-.5,len(items)-.5),(bottom,cap),[(i,k) for i,(k,_v) in enumerate(items)],
      ticks,xlabel,ylabel,False,log)
    bw=w/len(items)*.45
    for i,(_name,v) in enumerate(items):
        c.setFillColor(col)
        c.rect(X(i)-bw/2,Y(bottom),bw,max(0,Y(v)-Y(bottom)),stroke=0,fill=1)
        tx(c,X(i),Y(v)+5,f'{v:.3g}','center',8,True,col)
    return X,Y

def sim():
    c=new('07-simulation',213)
    ds=[next(s for s in reversed(D['sim']) if s['family']==k) for k in 'ABC']
    bars(c,55,54,193,111,[(d['family'],d['measured_inventory_and_build_s']) for d in ds],1.12,
         [(0,'0'),(.25,'0.25'),(.5,'0.5'),(.75,'0.75'),(1,'1')],'Measured inventory (s)','Virtual family',col=blue)
    bars(c,310,54,205,111,[(d['family'],d['modeled_point_service_s']) for d in ds],30,
         [(1e-5,'0.00001'),(.001,'0.001'),(.1,'0.1'),(10,'10')],'Modeled point-route service (s, log)','Virtual family',True,1e-5,orange)
    line(c,280,54,280,182,grid,.65)
    tx(c,55,195,'Host measurement',bold=True,color=blue)
    tx(c,310,195,'Source model output',bold=True,color=orange)
    c.save()

def baselines():
    c=new('08-baselines',213)
    f=D['federation']
    a={'A':f['A_elapsed']['p95'],**{k:v['p95'] for k,v in f['measured'].items()}}
    b={k:v['summary']['latency']['p95'] for k,v in D['worlds'].items()}
    bars(c,57,55,206,112,[(k,v*1e3) for k,v in sorted(a.items())],16,[(i,str(i)) for i in range(0,17,4)],
         'Common-case p95 (ms)','24 queries per arm',col=blue)
    bars(c,312,55,200,112,[(k,v*1e3) for k,v in sorted(b.items())],16,[(i,str(i)) for i in range(0,17,4)],
         'Structured p95 (ms)','144 queries per arm',col=slate)
    line(c,283,54,283,179,grid,.65)
    tx(c,57,190,'SQL overlap',bold=True,color=blue)
    tx(c,312,190,'Typed routing workload',bold=True)
    c.save()

def profile():
    c=new('09-profile',225)
    ds={m:sorted((s for s in D['profile'] if s['method']==m),key=lambda a:a['depth']) for m in 'CD'}
    ticks=[(2,'2'),(4,'4'),(7,'7')]
    x,y=panel(c,49,56,211,116,(1,8),(0,30),ticks,[(v,str(v)) for v in (0,10,20,30)],'Route depth (edges)','C inclusive totals (ms)')
    for key,col,mark in [('native_verification_inclusive',blue,'dot'),('persistence_initial',orange,'square')]:
        series(c,[(x(r['depth']),y(r['ns'][key]/1e6)) for r in ds['C']],col,mark)
    x,y=panel(c,306,56,207,116,(1,8),(0,.35),ticks,[(v,str(v)) for v in (0,.1,.2,.3)],'Route depth (edges)','Common wrappers, totals (ms)')
    for meth,style in [('C',None),('D',[3,2])]:
        for key,col,mark in [('serialization',blue,'dot'),('dependency_scan',orange,'square')]:
            series(c,[(x(r['depth']),y(r['ns'][key]/1e6)) for r in ds[meth]],col,mark,style)
    line(c,282,56,282,177,grid,.65)
    legend(c,49,213,'Verification',blue)
    legend(c,145,213,'Initial persistence',orange,'square')
    legend(c,306,213,'Serialization',blue)
    legend(c,406,213,'Dependencies',orange,'square')
    tx(c,306,198,'Solid C / dashed D',size=8,color=slate)
    c.save()

def language():
    c=new('10-language',246)
    rows=[('Definitive correct',155,blue),('Definitive incorrect',36,orange)]
    rows.extend((k.replace('_',' ').title(),D['language_statuses'][k],slate)
                for k in ('MODEL_ERROR','DENIED','MISSING','AMBIGUOUS','UNKNOWN'))
    x0=140
    base=41
    for n in (0,40,80,120,160):
        xx=x0+n*2.15
        line(c,xx,base,xx,base+169,grid,.65)
        tx(c,xx,base-15,str(n),'center',9)
    for i,(key,v,col) in enumerate(rows):
        yy=base+151-i*23
        tx(c,x0-9,yy+1,key,'right',10)
        c.setFillColor(col)
        c.rect(x0,yy-2,v*2.15,10,stroke=0,fill=1)
        tx(c,x0+v*2.15+6,yy,str(v),size=9,bold=True,color=col)
    tx(c,310,11,'Request count',align='center',size=9)
    c.save()

def ident():
    c=new('11-identifiability',167)
    for y,t,b in ((103,'World A','external target 99'),(49,'World B','external target 100')):
        box(c,15,y,140,38,t,b)
        arrow(c,155,y+19,200,94)
    box(c,200,74,132,40,'Same observation','authorized snapshot')
    arrow(c,332,94,372,94)
    box(c,372,74,142,40,'Same output 99','1 of 2 externally correct',soft_rust,orange)
    tx(c,15,20,'No deterministic definitive output agrees with both labels.',size=9,color=slate)
    c.save()

def campaigns():
    c=new('12-campaigns',190)
    rows=[('Exploratory studies','Exploratory','Heterogeneous tasks and controls'),
          ('Integration','Bounded laboratory PASS','Field NO-GO'),
          ('Qualification / revisions','FAIL','Original qualification decisions'),
          ('F01 / F02-P01','INCONCLUSIVE / BLOCKED','External subset / unavailable original snapshot'),
          ('ME01','Completed with limits','Global gate FAIL, selective gate PASS'),
          ('F04','PENDING','Independent replication')]
    for x,label in ((15,'Campaign'),(129,'Recorded disposition'),(305,'Scope')):
        tx(c,x,177,label,size=9,bold=True,color=slate)
    line(c,15,168,515,168,slate,.75)
    for i,(name,status,note) in enumerate(rows):
        y=152-i*25
        tone=orange if status in ('FAIL','INCONCLUSIVE / BLOCKED') else ink
        line(c,15,y-9,515,y-9,grid,.55)
        tx(c,15,y,name,size=9,bold=True)
        tx(c,129,y,status,size=9,bold=True,color=tone)
        tx(c,305,y,note,size=8,color=slate)
    c.save()

for f in (diag_arch,diag_pipe,diag_auto,lookup,scans,catalog,sim,baselines,profile,language,ident,campaigns):
    f()

