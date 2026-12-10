# 지방 광역시 전철 노선을 이름으로 받아 기존 subway.geojson 에 합치고,
# 모든 노선에 regions(지나는 시·도)를 붙인다. ref 가 겹쳐서(부산1호선=서울1호선='1')
# 수도권 수집 방식(ref 기준)으로는 지방 노선을 구분할 수 없다.
import json, os, time, urllib.parse, urllib.request

D = os.path.dirname(os.path.abspath(__file__))
MIRROR = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"
TOL, ROUND = 0.00018, 5

# 기존 수도권 노선이 지나는 시·도
SEOUL_REGIONS = {
    "1": ["서울", "경기", "인천", "충남"], "2": ["서울"], "3": ["서울", "경기"],
    "4": ["서울", "경기"], "5": ["서울", "경기"], "6": ["서울"],
    "7": ["서울", "경기", "인천"], "8": ["서울", "경기"], "9": ["서울"],
    "AREX": ["서울", "경기", "인천"], "GTX-A": ["서울", "경기"], "I2": ["인천"],
    "Silim": ["서울"], "U": ["경기"], "W": ["서울"], "경강": ["경기"],
    "경의·중앙": ["서울", "경기"], "경춘": ["서울", "경기", "강원"],
    "공항철도": ["서울", "경기", "인천"], "김포 골드라인": ["경기"], "서해": ["경기"],
    "수인·분당": ["서울", "경기", "인천"], "신분당": ["서울", "경기"],
    "용인": ["경기"], "인천1": ["인천"],
    "BGL": ["부산", "경남"], "동해": ["부산", "울산"], "대경": ["대구", "경북"],
}

# 지방 노선: 표시ref, OSM 이름 앞머리, 색, bbox, 지나는 시·도
LINES = [
    ("부산1", "부산 도시철도 1호선", "#F06A00", (34.95,128.80,35.40,129.30), ["부산"]),
    ("부산2", "부산 도시철도 2호선", "#81BF48", (35.00,128.75,35.40,129.30), ["부산", "경남"]),
    ("부산3", "부산 도시철도 3호선", "#BB8C00", (35.10,128.90,35.30,129.20), ["부산"]),
    ("부산4", "부산 도시철도 4호선", "#217DCB", (35.15,129.05,35.35,129.25), ["부산"]),
    ("대구1", "대구 도시철도 1호선", "#D93F5C", (35.75,128.40,35.95,128.80), ["대구", "경북"]),
    ("대구2", "대구 도시철도 2호선", "#00AA80", (35.75,128.40,35.95,128.90), ["대구", "경북"]),
    ("대구3", "대구 도시철도 3호선", "#FFB100", (35.75,128.50,35.95,128.70), ["대구"]),
    ("광주1", "광주 도시철도 1호선", "#009088", (35.08,126.70,35.25,126.95), ["광주"]),
    ("대전1", "대전 도시철도 1호선", "#007448", (36.25,127.25,36.45,127.50), ["대전"]),
    ("BGL", "부산김해경전철", "#8652A1", (35.10,128.75,35.30,129.05), ["부산", "경남"]),
    ("동해", "동해선 광역전철", "#0054A6", (35.10,128.95,35.65,129.45), ["부산", "울산"]),
    ("대경", "대경선", "#0054A6", (35.70,128.20,36.25,128.85), ["대구", "경북"]),
]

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
    if dmax <= tol: return [pts[0], pts[-1]]
    return rdp(pts[:idx + 1], tol)[:-1] + rdp(pts[idx:], tol)

feats = []
for ref, name, colour, (s, w, n, e) in [(l[0], l[1], l[2], l[3]) for l in LINES]:
    regions = next(l[4] for l in LINES if l[0] == ref)
    q = (f'[out:json][timeout:120];'
         f'relation["name"~"^{name}"]["route"~"^(subway|light_rail|monorail|train)$"]({s},{w},{n},{e});'
         f'way(r);out geom;')
    els = overpass(q).get("elements", [])
    lines = []
    for el in els:
        pts = [(round(g["lon"], ROUND), round(g["lat"], ROUND)) for g in el.get("geometry", [])]
        if len(pts) >= 2:
            lines.append([list(p) for p in rdp(pts, TOL)])
    print(ref, name, "ways", len(els), "lines", len(lines), flush=True)
    if lines:
        feats.append({"type": "Feature",
                      "properties": {"ref": ref, "name": name, "color": colour, "regions": regions},
                      "geometry": {"type": "MultiLineString", "coordinates": lines}})
    time.sleep(10)

OUT = os.path.join(D, "..", "data", "subway.geojson")
gj = json.load(open(OUT, encoding="utf-8"))
gj["features"] = [f for f in gj["features"] if f["properties"]["ref"] not in {x["properties"]["ref"] for x in feats}]
for f in gj["features"]:
    f["properties"]["regions"] = SEOUL_REGIONS.get(f["properties"]["ref"], [])
gj["features"].extend(feats)
json.dump(gj, open(OUT, "w"), ensure_ascii=False)
print("\nTOTAL LINES", len(gj["features"]))
for f in gj["features"]:
    print(" ", f["properties"]["ref"], f["properties"]["regions"])
