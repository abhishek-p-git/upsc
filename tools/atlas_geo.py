#!/usr/bin/env python3
"""Makes data/atlas/geo.json, the outlines behind atlas.html. Run it again only to change the outlines.

  python3 tools/atlas_geo.py <folder with the downloads>      needs: pip install shapely pyshp

Downloads (all free to reuse, credited on the page):
  Admin2.shp/.shx/.dbf  states of India, official boundary   github.com/datameet/maps  States/          CC BY 4.0
  ind10.json            countries as India draws them        github.com/nvkelso/natural-earth-vector  geojson/ne_10m_admin_0_countries_ind.geojson   public domain
  rivers.json lakes.json marine.json                         same place: ne_10m_rivers_lake_centerlines, ne_10m_lakes, ne_10m_geography_marine_polys
  ov_riv.jsonl          six rivers Natural Earth lacks (and data/atlas/ov_wriv.json, the Paraguay River, for atlas_wroutes.py)       Overture Maps, base/water (from OpenStreetMap, ODbL): one JSON list a line [river, name, English name, WKT]
"""
import json, math, sys
import shapefile, shapely
from shapely import wkt
from shapely.geometry import shape, box, MultiPolygon, LineString
from shapely.ops import unary_union, linemerge

SRC = sys.argv[1].rstrip('/') + '/'
OUT = 'data/atlas/geo.json'
load = lambda n: json.load(open(SRC + n))['features']
ok = lambda g: g if g.is_valid else g.buffer(0)


def big(g, area):
    parts = list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
    parts = [p for p in parts if p.geom_type == 'Polygon']
    return MultiPolygon([p for p in parts if p.area > area] or [max(parts, key=lambda p: p.area)])


def rings(g, nd):
    """[[lon, lat, lon, lat ...] ...] rounded"""
    out = []
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        for r in [p.exterior] + [i for i in p.interiors if shapely.Polygon(i).area > .02]:
            out.append([round(v, nd) for xy in list(r.coords)[:-1] for v in xy])
    return out


def lines(g, tol, nd, least=.12):
    g = linemerge(g) if g.geom_type == 'MultiLineString' else g
    ps = list(g.geoms) if hasattr(g, 'geoms') else [g]
    return [[round(v, nd) for xy in p.simplify(tol).coords for v in xy] for p in ps if p.length > least]


# ---- India -------------------------------------------------------------------------------------
rd = shapefile.Reader(SRC + 'Admin2.shp')
names, geo = [], []
KEEP = {'Andaman & Nicobar': .0015, 'Lakshadweep': .00002, 'Puducherry': .00005, 'Dadra and Nagar Haveli and Daman and Diu': .0005}
for s in rd.iterShapeRecords():
    names.append(s.record[0])
    geo.append(big(ok(shape(s.shape.__geo_interface__)), KEEP.get(s.record[0], .004)))
geo = [shapely.set_precision(g, .001) for g in geo]
# snap neighbours together so that shared borders stay shared after simplifying
simple = shapely.coverage_simplify(geo, .04)
# who touches whom, and which lines cross which state (used for the facts on the page)
lite = [g.simplify(.008) for g in geo]
wide = [g.buffer(.025, quad_segs=1) for g in lite]
LINE = {'cancer': LineString([(60, 23.4366), (100, 23.4366)]), 'ist': LineString([(82.5, 5), (82.5, 40)])}
SF = []
W = load('ind10.json')
LAND = [(f['properties']['NAME_EN'], ok(ok(shape(f['geometry'])).intersection(box(60, 0, 105, 42)).simplify(.02))) for f in W]
LAND = [(n, g) for n, g in LAND if not g.is_empty and n not in ('India', 'Sri Lanka', 'Indonesia')]
for i, g in enumerate(lite):
    nb = {names[j]: round(wide[i].intersection(h.boundary).length, 2) for j, h in enumerate(lite) if j != i and wide[i].intersects(h)}
    out = wide[i].buffer(.05, quad_segs=1)
    ct = {n: round(out.intersection(c.boundary).length, 2) for n, c in LAND if out.intersects(c)}
    SF.append(dict(nb=nb, ct=ct, on=[k for k, l in LINE.items() if l.intersection(g).length > .05]))
B = box(48, -3, 117, 47)
near = []
for f in W:
    g = ok(shape(f['geometry']))
    if f['properties']['NAME_EN'] != 'India' and g.intersects(B):
        near.append([f['properties']['NAME_EN'], rings(big(ok(g.intersection(B)), .02).simplify(.05), 2)])

ALL = {}
for f in load('rivers.json'):
    p = f['properties']
    if f['geometry']:
        ALL.setdefault(p.get('name_en') or p.get('name'), []).append((p.get('scalerank', 9), shape(f['geometry'])))
riv = {}
for l in open('data/atlas/india.txt', encoding='utf-8'):
    c = [x.strip() for x in l.split('|')]
    if len(c) == 5 and c[2][:3] in ('NE:', 'OV:'):
        kind, want = c[2][:2], c[2][3:].split(',')
        if kind == 'NE':
            gs = [ok(g).intersection(B) for w in want for _, g in ALL[w]]
        else:
            rows = [json.loads(x) for x in open(SRC + 'ov_riv.jsonl')]
            gs = [wkt.loads(r[3]) for r in rows if r[0] == want[0] and (r[2] or r[1]).replace('ā', 'a').replace(' River', '').replace(' river', '').strip() == want[0]]
            gs = [g for g in gs if g.geom_type in ('LineString', 'MultiLineString')]
        riv[c[0]] = lines(unary_union(gs), .02, 3, .03)
lk = []
for f in load('lakes.json'):
    g = f['geometry'] and ok(shape(f['geometry']))
    if g and g.intersects(B) and g.area > .012:
        lk += rings(big(g, .01).simplify(.02), 3)

# ---- World -------------------------------------------------------------------------------------
wc = []
seas = [(f['properties'].get('name_en') or f['properties'].get('name'), ok(shape(f['geometry']))) for f in load('marine.json') if f['geometry']]
C = [(f['properties'], ok(shape(f['geometry']))) for f in W]
SEA = ['Mediterranean Sea', 'Black Sea', 'Sea of Azov', 'Caspian Sea', 'Baltic Sea', 'North Sea', 'Red Sea', 'Persian Gulf', 'Gulf of Oman', 'Gulf of Aden',
       'Arabian Sea', 'Bay of Bengal', 'Andaman Sea', 'South China Sea', 'East China Sea', 'Yellow Sea', 'Sea of Japan', 'Caribbean Sea', 'Gulf of Mexico',
       'Atlantic Ocean', 'Pacific Ocean', 'Indian Ocean', 'Arctic Ocean', 'Adriatic Sea', 'Aegean Sea', 'Alboran Sea', 'Tyrrhenian Sea', 'Ionian Sea', 'Ligurian Sea',
       'Balearic Sea', 'Gulf of Sidra', 'Gulf of Suez', 'Gulf of Thailand', 'Gulf of Guinea', 'Bight of Benin', 'Bight of Biafra', 'Tasman Sea', 'Coral Sea', 'Timor Sea',
       'Arafura Sea', 'Norwegian Sea', 'Barents Sea', 'Gulf of Bothnia', 'Gulf of Finland', 'Gulf of Riga', 'Philippine Sea', 'English Channel', 'Irish Sea', 'Bay of Biscay',
       'Gulf of Honduras', 'Gulf of Martaban', 'Strait of Malacca', 'Mozambique Channel', 'Bering Sea', 'Sea of Okhotsk', 'Hudson Bay', 'Kattegat', 'Skagerrak']
light = [g.simplify(.01) for _, g in C]          # enough detail to see who touches whom
fat = [g.buffer(.03, quad_segs=1) for g in light]
seas = [(n, s.simplify(.03).buffer(.1, quad_segs=1)) for n, s in seas if n in SEA]
tree = shapely.STRtree(light)
for i, (p, g) in enumerate(C):
    nb = {}
    for j in tree.query(fat[i], predicate='intersects'):
        if j != i: nb[C[j][0]['NAME_EN']] = round(fat[i].intersection(light[j].boundary).length, 2)
    touch = sorted({n for n, s in seas if s.intersects(light[i])}, key=SEA.index)
    s = big(g, .15).simplify(.12)
    pt = max(s.geoms if hasattr(s, 'geoms') else [s], key=lambda q: q.area).representative_point()
    wc.append(dict(n=p['NAME_EN'], c=p['CONTINENT'], nb=nb, sea=touch, area=round(g.area, 2),
                   at=[round(p.get('LABEL_X') or pt.x, 1), round(p.get('LABEL_Y') or pt.y, 1)], g=rings(s, 2)))
wr = {}
for f in load('rivers.json'):
    p = f['properties']
    if f['geometry'] and p.get('scalerank', 9) <= 4 and p.get('featurecla') != 'Lake Centerline':
        wr.setdefault(p.get('name_en') or p.get('name') or '?', []).append(shape(f['geometry']))
wr = {k: lines(unary_union(v), .12, 2, 1) for k, v in wr.items()}
wl = []
for f in load('lakes.json'):
    g = f['geometry'] and ok(shape(f['geometry']))
    if g and g.area > .5: wl += rings(big(g, .3).simplify(.08), 2)

json.dump(dict(states=[[n, rings(g, 3), f] for n, g, f in zip(names, simple, SF)], near=near, rivers=riv, lakes=lk,
               countries=wc, wrivers=wr, wlakes=wl), open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
n = lambda x: sum(len(r) // 2 for r in x)
print('states', sum(n(g) for g in [rings(g, 3) for g in simple]), 'near', sum(n(r) for _, r in near), 'rivers', {k: n(v) for k, v in riv.items()},
      'countries', sum(n(c['g']) for c in wc), 'world rivers', sum(n(v) for v in wr.values()))
