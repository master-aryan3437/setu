"""Convert public TopoJSON once to shared simplified SVG arcs and interior anchors."""
from pathlib import Path
import json,math
from shapely.geometry import Polygon,LineString
from shapely.ops import polylabel
P=Path(__file__).parent
t=json.loads((P/'mh-topo.json').read_text())
arc=[]
for a in t['arcs']:
    x=y=0;points=[]
    for dx,dy in a:
        x+=dx;y+=dy
        lon,lat=[v*k+b for v,k,b in zip([x,y],t['transform']['scale'],t['transform']['translate'])]
        points.append((round(45+(lon-72.65)*83,1),round(42+(22.15-lat)*88,1)))
    if len(points)>1:points=list(LineString(points).simplify(.62,preserve_topology=True).coords)
    arc.append(points)
names={'Bid':'Beed','Raigarh':'Raigad','Ahmadnagar':'Ahilyanagar','Osmanabad':'Dharashiv','Aurangabad':'Chhatrapati Sambhajinagar','Mumbai':'Mumbai City','Gondiya':'Gondia','Buldana':'Buldhana'}
result={}
for g in t['objects']['maharashtra']['geometries']:
    old=g['properties']['district'];name=names.get(old,old)
    parts=g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]
    path='';shapes=[]
    for rings in parts:
        for i,ring in enumerate(rings):
            ps=[]
            for n in ring:
                line=arc[n] if n>=0 else arc[~n][::-1]
                ps.extend(line[1:] if ps else line)
            if len(ps)<4:continue
            path+='M'+' '.join('%g,%g'%p for p in ps)+'Z'
            if i==0:shapes.append(Polygon(ps).buffer(0))
    poly=max(shapes,key=lambda p:p.area)
    if poly.geom_type=='MultiPolygon':poly=max(poly.geoms,key=lambda p:p.area)
    c=polylabel(poly,tolerance=.7)
    assert poly.contains(c)
    result[name]=[round(c.x,1),round(c.y,1),path]
seed=json.loads((P/'seed.json').read_text(encoding='utf8'))
assert len(result)==36 and set(seed['districts'])<=set(result)
print({n:v[:2] for n,v in result.items() if n in seed['districts']})
(P/'map.json').write_text(json.dumps(result,separators=(',',':')))
