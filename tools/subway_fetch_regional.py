# 수도권 외 광역시 전철 노선 ref 수집 → subway_refs.json 에 병합
import json, os, time, urllib.parse, urllib.request, collections

D = os.path.dirname(os.path.abspath(__file__))
MIRROR = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"
BOXES = {
    "부산·울산·김해": (34.95, 128.70, 35.65, 129.50),
    "대구":          (35.70, 128.30, 36.00, 128.80),
    "광주":          (35.05, 126.60, 35.30, 127.00),
    "대전·세종":     (36.20, 127.20, 36.55, 127.60),
}
STEP = 0.35

def overpass(q, tries=5):
    data = urllib.parse.urlencode({"data": q}).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(MIRROR, data=data,
                                         headers={"User-Agent": "cinema-map/1.0"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except Exception as e:
            print("   retry", i + 1, type(e).__name__, flush=True)
            time.sleep(15)
    return {"elements": []}

refs = {}
for label, (s, w, n, e) in BOXES.items():
    lat = s
    while lat < n:
        lon = w
        while lon < e:
            bb = f"{lat:.2f},{lon:.2f},{min(lat+STEP,n):.2f},{min(lon+STEP,e):.2f}"
            q = f'[out:json][timeout:60];relation["route"~"^(subway|light_rail|train)$"]({bb});out tags;'
            for el in overpass(q).get("elements", []):
                t = el.get("tags", {})
                ref = (t.get("ref") or "").strip()
                if not ref: continue
                info = refs.setdefault(ref, {"colour": None, "names": collections.Counter(),
                                             "routes": collections.Counter()})
                if t.get("colour"): info["colour"] = t["colour"]
                info["names"][t.get("name", "").split(":")[0].strip()] += 1
                info["routes"][t.get("route")] += 1
            print(label, bb, "refs", len(refs), flush=True)
            lon += STEP
            time.sleep(2)
        lat += STEP

new = {r: {"colour": v["colour"], "name": v["names"].most_common(1)[0][0],
           "route": v["routes"].most_common(1)[0][0]} for r, v in refs.items()}
F = os.path.join(D, "subway_refs.json")
cur = json.load(open(F, encoding="utf-8"))
added = [r for r in new if r not in cur]
cur.update({r: v for r, v in new.items() if r not in cur})
json.dump(cur, open(F, "w"), ensure_ascii=False, indent=1)
print("\nADDED", len(added))
for r in sorted(added):
    print(" ", r, "|", new[r]["colour"], "|", new[r]["route"], "|", new[r]["name"])
