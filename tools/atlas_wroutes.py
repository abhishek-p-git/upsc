#!/usr/bin/env python3
"""Makes data/atlas/wroutes.json, the courses of the world rivers named in data/atlas/world.txt. Run it again after adding a river.

  python3 tools/atlas_wroutes.py <rivers.json>

rivers.json is Natural Earth's ne_10m_rivers_lake_centerlines as GeoJSON (public domain):
github.com/nvkelso/natural-earth-vector  geojson/ne_10m_rivers_lake_centerlines.geojson
In world.txt a river names its lines as NE:name,name or NE:name@west,south,east,north when the name is used elsewhere too;
!west,south,east,north after that drops the points inside a box.
Plain Python, no extra packages: each piece is joined to the next where their ends meet, then thinned (Douglas-Peucker)."""
import json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOL = .06            # degrees kept as detail


def thin(pts, tol):
    if len(pts) < 3:
        return pts
    keep, stack = [0, len(pts) - 1], [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        L = math.hypot(x2 - x1, y2 - y1) or 1e-9
        best, at = 0, None
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / L
            if d > best:
                best, at = d, i
        if at is not None and best > tol:
            keep.append(at); stack += [(a, at), (at, b)]
    return [pts[i] for i in sorted(set(keep))]


def chain(parts):
    """join pieces whose ends meet (within a few km) into longer lines"""
    parts = [p[:] for p in parts if len(p) > 1]
    close = lambda p, q: abs(p[0] - q[0]) + abs(p[1] - q[1]) < .02
    joined = True
    while joined:
        joined = False
        for i in range(len(parts)):
            for j in range(len(parts)):
                if i == j or not parts[i] or not parts[j]:
                    continue
                a, b = parts[i], parts[j]
                if close(a[-1], b[0]): parts[i] = a + b[1:]
                elif close(a[-1], b[-1]): parts[i] = a + b[::-1][1:]
                elif close(a[0], b[-1]): parts[i] = b + a[1:]
                elif close(a[0], b[0]): parts[i] = b[::-1] + a[1:]
                else: continue
                parts[j] = None; joined = True
        parts = [p for p in parts if p]
    return parts


def main(src):
    feats = json.load(open(src, encoding='utf-8'))['features']
    # rivers that Natural Earth lacks, from Overture Maps (OpenStreetMap, ODbL), kept in the repo
    feats += json.loads((ROOT / 'data/atlas/ov_wriv.json').read_text(encoding='utf-8'))['features']
    want = []
    for ln in (ROOT / 'data/atlas/world.txt').read_text(encoding='utf-8').splitlines():
        c = [x.strip() for x in ln.split('|')]
        if len(c) == 5 and c[2].startswith('NE:'):
            want.append((c[0], c[2][3:]))
    out = {}
    for river, spec in want:
        names, bb, cut = spec, None, None
        if '!' in spec:     # !west,south,east,north: drop the points in this box, as where Natural Earth joins another river's course to this one
            spec, c = spec.split('!'); cut = list(map(float, c.split(','))); names = spec
        if '@' in spec:
            names, b = spec.split('@'); bb = list(map(float, b.split(',')))
        names = [n.strip() for n in names.split(',')]
        parts = []
        for f in feats:
            p, g = f['properties'], f['geometry']
            if not g or (p.get('name_en') or p.get('name')) not in names and p.get('name') not in names:
                continue
            ls = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
            for l in ls:
                if bb and not any(bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3] for x, y in l):
                    continue
                if cut:
                    piece = []
                    for x, y in l:
                        if cut[0] <= x <= cut[2] and cut[1] <= y <= cut[3]:
                            if len(piece) > 1: parts.append(piece)
                            piece = []
                        else: piece.append((x, y))
                    if len(piece) > 1: parts.append(piece)
                    continue
                parts.append([(x, y) for x, y in l])
        if not parts:
            raise SystemExit(f'wroutes: nothing found for {river} ({spec})')
        lines = [thin(p, TOL) for p in chain(parts)]
        lines = [l for l in lines if sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(l, l[1:])) > .3] or lines
        out[river] = [[round(v, 2) for xy in l for v in xy] for l in lines]
    (ROOT / 'data/atlas/wroutes.json').write_text(json.dumps(out, separators=(',', ':')), encoding='utf-8')
    print(len(out), 'rivers', sum(len(r) // 2 for v in out.values() for r in v), 'points')


if __name__ == '__main__':
    main(sys.argv[1])
