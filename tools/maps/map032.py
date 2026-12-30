"""Render the English 0.3.2 or 0.3.3 network diagram from a source checkout.

Usage: python map032.py REPO OUTPUT_DIRECTORY
The bundled standard_tracks.json.gz contains only the station/track context
from the 0.3.1 author map, rescaled to game X,Z metres. Power is recomputed
from the current 57 JSON layouts. The OWC detail is a schematic.
"""
from collections import defaultdict
from pathlib import Path
import csv, gzip, json, math, sys
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A3, landscape

repo, out = map(Path, sys.argv[1:])
out.mkdir(exist_ok=True, parents=True)
cat = repo/'unity_project/Assets/Catenary'
version = json.loads((repo/'info.json').read_bytes())['Version']
assert version in {'0.3.2', '0.3.3'}
optional_rails = version == '0.3.3'
layouts = {p.stem: json.loads(p.read_bytes()) for p in sorted((cat/'Scenery').glob('scenery_*.json'))}
assert len(layouts) == 57
rows = [row for layout in layouts.values() for row in layout]
feed = {r['map_location']:r['supply_voltage'] for r in rows if 'map_location' in r}
assert len(rows)==20056 and len(feed)==15 and 'FF1500' not in feed
# Identify side rails by conductor type. The 1,100 V GF trolley wire stays live.
rail_stations = set()
if optional_rails:
    counts = {}
    for name, layout in layouts.items():
        rails = [row for row in layout if row.get('wire_type') in ('side_rail', 'termination_rail')]
        if rails:
            assert all(feed[r['substation']] == 1100 for r in rails)
            counts[name] = len(rails)
    assert counts == {'scenery_SM':269, 'scenery_IME':163, 'scenery_MF-Industrial':613, 'scenery_GF':115}
    rail_stations = {name.removeprefix('scenery_').split('-')[0] for name in counts}
tracks = json.loads(gzip.decompress(Path(__file__).with_name('standard_tracks.json.gz').read_bytes()))
with (cat/'wires.csv').open() as fp:
    tail = {r['Type']:4 if r['IsEndAnchor'].lower()=='true' else 0 for r in csv.DictReader(fp)}
cream='#f9f8f1'
ink='#122f35'
minor='#3f5c5f'
line='#b6c9c2'
teal='#006b60'
navy='#13343b'
water='#70e4ce'
amber='#ffcf67'
rose='#ff927d'
gray='#859e9e'
neutral='#fff1b7'
white='#ffffff'
voltage={1500:water,1650:water,1100:amber,750:rose,825:rose,0:neutral}
feed['NEUTRAL']=0
spans=defaultdict(list)
for r in rows:
    if 'wire_type' not in r: continue
    x,z = r['x']*.001, r['z']*.001
    l = r['length']-tail[r['wire_type']]
    q=r['orientation']
    ex=x+2*l*(q['x']*q['z']+q['y']*q['w'])
    ez=z+l*(1-2*(q['y']**2+q['x']**2))
    spans[voltage[feed[r['substation']]]].append(((x,z),(ex,ez)))
assert sum(map(len,spans.values()))==7063
# Letter, locator in game metres, marker offset in layout units, label and feed names
markers = [
 ('A',2300,10403,24,16,'Machine Factory approach','IMW1500 / MF750'),
 ('B',1793,9420,-20,-20,'Coal Power Plant, west throat','IMW1500 / CP750'),
 ('D',2116,6059,-24,-15,'City West from Coal Power Plant','IMW1500 / CW750'),
 ('E',2414,5774,18,22,'City West towards SM and OWC','CW750 / SM1500'),
 ('F',6359,7010,16,-23,'Farm, Forest Central junction','SM1500 / IMW1500'),
 ('G',6139,10701,-22,17,'Oil Refinery from Forest Central','IMW1500 / OR750'),
 ('H',9526,9642,-21,-19,'Steel Mill – Goods Factory','SM1500 / GF1500'),
 ('I',12604,11033,-19,-22,'Goods Factory, mine approach','HB1500 / CME/IME1500'),
 ('K',10148,5643,16,22,'Steel Mill – Harbor','SM1500 / HB1500'),
 ('L',7917,4222,-22,18,'Steel Mill – Coal Mine South','SM1500 / CMS1500'),
 ('M',11041,2069,20,19,'Harbor – City South','HB1500 / CMS1500'),
 ('N',13132,3643,-9,-26,'Harbor passenger approach','HB1500 / HB750'),
 ('O',5705,13723,17,-25,'Iron Mine West – Food Factory','IMW1500 / GF1500'),
]
covered=set()
for a,x,z,*_,codes in markers:
    assert set(codes.split(' / ')) <= feed.keys()
    close=[(math.dist((x,z),((i[0]+j[0])/2,(i[1]+j[1])/2)),k)
           for k,(i,j) in enumerate(spans[neutral])]
    assert min(close)[0]<30, (a,min(close))
    covered.update(k for d,k in close if d<180)
assert len(covered)==len(spans[neutral])
stations=[
 ('IMW','Iron Mine West',2092,13361,6,-70),('FF','Food Factory',9451,13456,-14,-16),
 ('MB','Military Base',12521,14750,-58,-13), ('IME','Iron Mine East',14966,15188,-9,-27),
 ('CME','Coal Mine East',15583,11410,41,46),
 ('MF','Machine Factory',2307,10792,16,-5),('OWN','Oil Well North',11541,11579,-49,41),
 ('GF','Goods Factory',12916,11025,6,38),('OR','Oil Refinery',6390,11377,-13,-20),
 ('CP','Coal Power Plant',2092,9063,26,-11),('FRC','Forest Central',5758,8848,14,-4),
 ('CW','City West',1748,5516,-9,29),('OWC','Oil Well Central',4851,6301,-16,-38),
 ('FM','Farm',6032,6731,-7,36),('SM','Steel Mill',7891,7212,17,-4),
 ('SW','Sawmill',1329,2228,11,29),('FRS','Forest South',5346,3771,16,2),
 ('CMS','Coal Mine South',8443,3481,18,-3),('CS','City South',10231,1488,-12,-32),
 ('HB','Harbor',13480,3553,29,4),('HMB','HB military yard',12386,2879,13,31),
 ('MFMB','MF military yard',2528,11130,17,-22)
]
for s,style in [('B','Bold'),('R','Regular'),('S','Semibold')]:
    pdfmetrics.registerFont(TTFont(s,'/usr/share/fonts/truetype/open-sans/OpenSans-'+style+'.ttf'))
pdfmetrics.registerFont(TTFont('M','/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'))
W,H=1600,1143
w,h=landscape(A3)
sf=h/H
c=Canvas(str(out/f'Catenary-DC-Network-Map-{version}-EN.pdf'),pagesize=(w,h),invariant=1,pageCompression=1)
c.setTitle(f'Catenary DC {version} | Derail Valley electrification')
c.setSubject('Standard network, 13 neutral sections and Oil Well Central track diagram'
             + (', with optional 1,100 V side conductor rails' if optional_rails else ''))
c.setAuthor('RomanButsiy · Derail Valley Catenary DC')
c.setCreator('Catenary DC · Network map')
c.setFillColor(HexColor(cream));c.rect(0,0,w,h,fill=1,stroke=0)
c.translate((w-W*sf)/2,0);c.scale(sf,sf)
def rect(x,y,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def dot(x,y,r,col,stroke=None,lw=1):
    c.setFillColor(HexColor(col));c.setLineWidth(lw)
    if stroke:c.setStrokeColor(HexColor(stroke))
    c.circle(x,H-y,r,fill=1,stroke=bool(stroke))
def pathlines(paths,col,lw):
    c.setStrokeColor(HexColor(col));c.setLineWidth(lw)
    p=c.beginPath()
    for path in paths:
        i=iter(path);x,y=next(i);p.moveTo(x,H-y)
        for x,y in i:p.lineTo(x,H-y)
    c.drawPath(p)
def rule(x,y,xx,yy,col=line,lw=1):
    pathlines([[(x,y),(xx,yy)]],col,lw)
def label(x,y,t,size,font='R',col=ink,align='left',halo=None):
    width=pdfmetrics.stringWidth(t,font,size)
    x-=width*{'left':0,'right':1,'mid':.5}[align]
    c.setFillColor(HexColor(col))
    if halo:
        c.saveState()
        c.setStrokeColor(HexColor(halo));c.setLineWidth(3.5);c.setLineJoin(1)
        obj=c.beginText(x,H-y);obj.setFont(font,size);obj.setTextRenderMode(1);obj.textOut(t);c.drawText(obj)
        c.restoreState()
    c.setFont(font,size);c.drawString(x,H-y,t)
    return width
def code(x,y,letter,fg,bg,r=9.8):
    dot(x,y,r,bg)
    label(x,y+4.25,letter,12.4,'B',fg,'mid')
def rail_check(x,y):
    rect(x-7.5,y-7.5,15,15,navy)
    rect(x-6.2,y-6.2,12.4,12.4,amber)
    pathlines([[(x-3.6,y),(x-1.1,y+2.6),(x+3.6,y-3.1)]],navy,2)
def loc(x,z):
    return 5.4+x/18,1019.75-z/18
c.setLineCap(1);c.setLineJoin(1)
label(36,39,'CATENARY DC',16,'B',teal)
label(34,91,'Derail Valley electrification',41,'B')
label(1564,50,f'NETWORK MAP   /   v{version}',18,'M',teal,'right')
label(1564,85,'Standard map  ·  DC traction power',17,'R',minor,'right')
rule(36,106,1564,106)
rect(36,121,895,870,navy)
for i in range(2000,17000,2000):
    x,y=loc(i,i)
    rule(x,121,x,991,'#29494e',.62)
    rule(36,y,931,y,'#29494e',.62)
pathlines([[loc(*q)for q in path]for path in tracks],gray,1.13)
for col,lw in [(water,2.9),(amber,3.35),(rose,3.35),(neutral,3.55)]:
    pathlines([[loc(*a),loc(*b)]for a,b in spans[col]],col,lw)
for a,x,z,dx,dy,*_ in markers:
    x,y=loc(x,z)
    rule(x,y,x+dx,y+dy,neutral,1.25)
    dot(x,y,2.7,neutral,navy,.8)
    code(x+dx,y+dy,a,navy,neutral)
for a,b,x,z,dx,dy in stations:
    x,y=loc(x,z)
    pale=a in ['FRS','SW','OWN']
    col='#bdd0cf' if pale else white
    align='left' if dx>0 and a!='CME' else 'right'
    if a in ['OWN','IMW','MB','CME']:
        tx=x+dx+(4 if align=="left" else -4)
        ty=y+dy+(21 if dy<0 else -15)
        if a=='CME': tx=x+3
        if a=='MB': ty=y-6
        rule(x,y,tx,ty,'#95afaf',.8)
    if a=='OWC':
        dot(x,y,8,navy,water,1.5)
    dot(x,y,3.4,navy,col,1.45)
    label_width=label(x+dx,y+dy,a,14.5,'B',col,align,navy)
    if a in rail_stations:
        rail_check(x+dx+(label_width+13)*(1 if align=='left' else -1),y+dy-5.4)
    label(x+dx,y+dy+15.5,b,12.1,'R','#b6caca' if pale else '#e0ede9',align,navy)
label(62,150,'N',12.2,'B',white,'mid')
rule(62,157,62,179,white,1.45);pathlines([[(58,165),(62,157),(66,165)]],white,1.35)
label(62,954,'0',11.4,'S',white)
label(62+2000/18,954,'2 km',11.4,'S',white,'right')
rule(62,964,62+2000/18,964,white,1.9)
for i in range(3):
    x=62+i*1000/18;rule(x,960,x,968,white,1.2)
label(36,1024,'Track power',19.5,'B')
label(931,1024,'Configured supply voltage at no load',13,'R',minor,'right')
for x,col,t in [(36,water,'1,500 / 1,650 V'),(279,amber,'1,100 V'),(467,rose,'750 / 825 V'),(697,gray,'Unpowered track')]:
    rect(x,1039,43,15,navy)
    rule(x+6,1046.5,x+37,1046.5,col,3.6 if col!=gray else 1.9)
    label(x+52,1052,t,15,'S')
label(36,1081,'Short gaps and individual sidings are simplified at this scale. Follow the signs on your track.',14,'R',minor)
# East and west approaches join both of the powered tracks in the schematic.
left=962;right=1564
label(left,146,'Oil Well Central',26,'B')
label(right,144,'OWC   /   1,500 V DC',14.5,'M',teal,'right')
label(left,172,'Two routes through the station',15.6,'R',minor)
rect(left,186,602,157,'#e5eee9')
center=1263
label(979,249,'CW',13.5,'B',teal)
label(1547,249,'FM',13.5,'B',teal,'right')
label(center,211,'A1L   ·   Platform 1',14.5,'B',ink,'mid')
label(center,253,'Water tower',12.7,'S',minor,'mid')
label(center,325,'Track 2   ·   Through line',14.5,'B',ink,'mid')
def branch(y,interrupted):
    c.setStrokeColor(HexColor(teal));c.setLineWidth(3.6)
    p=c.beginPath();p.moveTo(964,H-262);p.lineTo(1027,H-262)
    p.curveTo(1073,H-262,1085,H-y,1134,H-y)
    if interrupted:
        p.lineTo(1219,H-y);p.moveTo(1307,H-y)
    p.lineTo(1392,H-y);p.curveTo(1441,H-y,1453,H-262,1499,H-262);p.lineTo(1562,H-262)
    c.drawPath(p)
branch(226,True);branch(298,False)
rule(1219,226,1307,226,'#889c97',1.6)
for x in [1219,1307]:
    rule(x,219,x,233,teal,3.2)
label(center,230,'GAP',11.5,'B',ink,'mid','#e5eee9')
label(left,368,'A1L',15,'B',teal)
label(left+68,368,'Lower the pantograph at the first sign. Raise it at the next.',14.15,'S')
label(left,391,'Track 2',15,'B',teal)
label(left+68,391,'Continuous contact wire through both turnouts.',14.15,'S')
rule(left,407,right,407)
label(left,439,'Neutral sections',25.5,'B')
label(right,437,'13',18,'M',teal,'right')
label(left,465,'The wire continues without power between the two feeds.',14.6,'R',minor)
label(left+38,494,'LOCATION',12,'B',minor)
label(right,494,'ADJACENT FEEDS',12,'B',minor,'right')
rule(left,506,right,506)
for i,(letter,_,_,_,_,name,sources) in enumerate(markers):
    y=524+i*34.6
    code(left+13,y,letter,teal,'#d9e8df')
    w1=label(left+38,y+4.7,name,14.2,'S')
    w2=label(right,y+4.7,sources,13.1,'M',minor,'right')
    assert left+38+w1+15 < right-w2
    rule(left,y+17.5,right,y+17.5,line,.64)
if optional_rails:
    rail_check(left+8,985)
    label(left+29,991,'Optional side conductor rails',18.5,'B')
    label(right,990,'1,100 V DC',14.5,'M',teal,'right')
    notes = ['Side rails are on by default at SM, IME, MF and GF.',
             'Press Ctrl+F10 and open Derail Valley Catenary DC to switch them off by station',
             'or everywhere. Reload the world to apply changes. Overhead power is unchanged.']
else:
    label(left,990,'Changes since 0.3.1',17,'B')
    notes = ['O marks the restored Iron Mine West – Food Factory link.',
             'HB now feeds the line past former J to I and the GF yard gap.',
             'From City West, take the direct leg of the wye to Oil Well Central.']
for j,t in enumerate(notes):
    note_width = label(left,1017+26*j,t,14.2,'R',minor)
    assert note_width < right-left
rule(36,1100,right,1100)
label(36,1125,f'Catenary DC v{version}  ·  Release wire geometry and standard-map track survey',12.7,'R',minor)
label(right,1125,'Original electrification by Knsgf  ·  Network expansion by RomanButsiy',12.7,'R',minor,'right')
c.showPage()
c.save()
print('Map rendered:',len(rows),'objects,',len(markers),'neutral sections')
