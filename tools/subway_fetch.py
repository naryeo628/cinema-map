import json, os, time, urllib.parse, urllib.request, collections

D = os.path.dirname(os.path.abspath(__file__))
MIRROR = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"
BBOX = (37.05, 126.45, 38.10, 127.65)  # s,w,n,e  서울·경기 + 여유

def overpass(q, tries=4):
    data = urllib.parse.urlencode({"data": q}).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(MIRROR, data=data,
                                         headers={"User-Agent": "cinema-map/1.0"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except Exception as e:
            print("   retry", i + 1, type(e).__name__, flush=True)
            time.sleep(6)
    return {"elements": []}

# 1) 타일별로 노선 relation 태그 수집 → ref/colour 목록
s, w, n, e = BBOX
refs = {}
STEP = 0.35
lat = s
while lat < n:
    lon = w
    while lon < e:
        bb = f"{lat:.2f},{lon:.2f},{min(lat+STEP,n):.2f},{min(lon+STEP,e):.2f}"
        q = f'[out:json][timeout:60];relation["route"~"^(subway|light_rail|train)$"]({bb});out tags;'
        d = overpass(q)
        for el in d.get("elements", []):
            t = el.get("tags", {})
            ref = (t.get("ref") or "").strip()
            if not ref:
                continue
            name = t.get("name", "")
            info = refs.setdefault(ref, {"colour": None, "names": collections.Counter(),
                                         "routes": collections.Counter()})
            if t.get("colour"):
                info["colour"] = t["colour"]
            info["names"][name.split(":")[0].strip()] += 1
            info["routes"][t.get("route")] += 1
        print("tile", bb, "refs so far", len(refs), flush=True)
        lon += STEP
        time.sleep(1)
    lat += STEP

out = {r: {"colour": v["colour"], "name": v["names"].most_common(1)[0][0],
           "route": v["routes"].most_common(1)[0][0]} for r, v in refs.items()}
json.dump(out, open(os.path.join(D, "subway_refs.json"), "w"), ensure_ascii=False, indent=1)
print("\nREFS", len(out))
for r, v in sorted(out.items()):
    print(" ", r, "|", v["colour"], "|", v["route"], "|", v["name"])
