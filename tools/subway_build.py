import json, os, time, urllib.parse, urllib.request

D = os.path.dirname(os.path.abspath(__file__))
MIRROR = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"
S, W, N, E = 37.05, 126.45, 38.10, 127.65
TOL = 0.00018            # ≈ 20 m, RDP 단순화 허용 오차
ROUND = 5                # ≈ 1 m

def overpass(q, tries=6):
    data = urllib.parse.urlencode({"data": q}).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(MIRROR, data=data, headers={"User-Agent": "cinema-map/1.0"})
            with urllib.request.urlopen(req, timeout=240) as r:
                return json.load(r)
        except Exception as e:
            print("   retry", i + 1, type(e).__name__, flush=True)
            time.sleep(30)
    return {"elements": []}

def rdp(pts, tol):
    if len(pts) < 3: return pts
    def d(p, a, b):
        (x, y), (x1, y1), (x2, y2) = p, a, b
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0: return ((x - x1) ** 2 + (y - y1) ** 2) ** .5
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
        px, py = x1 + t * dx, y1 + t * dy
        return ((x - px) ** 2 + (y - py) ** 2) ** .5
    dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        dd = d(pts[i], pts[0], pts[-1])
        if dd > dmax: dmax, idx = dd, i
    if dmax > tol:
        return rdp(pts[:idx + 1], tol)[:-1] + rdp(pts[idx:], tol)
    return [pts[0], pts[-1]]

def clip(coords):
    """bbox 밖 구간은 잘라내고 안쪽 조각들만 돌려준다."""
    segs, cur = [], []
    for lon, lat in coords:
        if W <= lon <= E and S <= lat <= N:
            cur.append((lon, lat))
        else:
            if len(cur) > 1: segs.append(cur)
            cur = []
    if len(cur) > 1: segs.append(cur)
    return segs

refs = json.load(open(os.path.join(D, "subway_refs.json"), encoding="utf-8"))
skip = set(json.load(open(os.path.join(D, "subway_skip.json"), encoding="utf-8"))) \
    if os.path.exists(os.path.join(D, "subway_skip.json")) else set()

feats = []
for ref, info in sorted(refs.items()):
    if ref in skip:
        print("skip", ref, flush=True); continue
    q = (f'[out:json][timeout:180];'
         f'rel["route"~"^(subway|light_rail|train)$"]["ref"="{ref}"]'
         f'({S},{W},{N},{E});way(r);out geom;')
    d = overpass(q)
    seen, lines = set(), []
    for el in d.get("elements", []):
        g = el.get("geometry")
        if not g: continue
        if el["id"] in seen: continue
        seen.add(el["id"])
        pts = [(round(p["lon"], ROUND), round(p["lat"], ROUND)) for p in g]
        for seg in clip(pts):
            simp = rdp(seg, TOL)
            if len(simp) > 1: lines.append([list(p) for p in simp])
    if not lines:
        print("EMPTY", ref, flush=True); continue
    feats.append({
        "type": "Feature",
        "properties": {"ref": ref, "name": info["name"] or ref,
                       "color": info["colour"] or "#777"},
        "geometry": {"type": "MultiLineString", "coordinates": lines},
    })
    print(f"{ref:>12s} ways={len(seen):4d} segs={len(lines):4d} {info['colour']} {info['name']}", flush=True)
    time.sleep(12)

gj = {"type": "FeatureCollection", "features": feats}
out = os.path.join(D, "..", "data", "subway.geojson")
json.dump(gj, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
print("\nFEATURES", len(feats), "SIZE", os.path.getsize(out) // 1024, "KB")
