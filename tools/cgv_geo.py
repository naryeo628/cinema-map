# CGV 전국 지점 주소 → 좌표. build.py 의 지오코딩을 전국 bbox 로 넓힌 것.
import json, re, os, time, urllib.parse, urllib.request

D = os.path.dirname(os.path.abspath(__file__))
UA = "cinema-map-builder/1.0 (static site build)"
CACHE_F = os.path.join(D, "geo_cache.json")
cache = json.load(open(CACHE_F, encoding="utf-8")) if os.path.exists(CACHE_F) else {}

def nom(params, kind="search"):
    key = kind + ":" + json.dumps(params, sort_keys=True, ensure_ascii=False)
    if key in cache: return cache[key]
    p = dict(params, format="jsonv2", countrycodes="kr")
    url = f"https://nominatim.openstreetmap.org/{kind}?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            res = json.load(r)
    except Exception:
        res = []
    cache[key] = res
    json.dump(cache, open(CACHE_F, "w"), ensure_ascii=False)
    time.sleep(1.1)
    return res

KR = (33.0, 38.7, 125.0, 131.0)
def ok(lat, lon): return KR[0] <= lat <= KR[1] and KR[2] <= lon <= KR[3]

def geocode(addr):
    tries = [addr]
    a = re.sub(r"\s*\(.*?\)", "", addr).strip()
    if a != addr: tries.append(a)
    m2 = re.match(r"^(.*?\d+(?:-\d+)?)(?:[,\s].*)?$", a)
    if m2 and m2.group(1) != a: tries.append(m2.group(1))
    for q in tries:
        for r in nom({"q": q, "limit": 3, "addressdetails": 1}):
            try: lat, lon = float(r["lat"]), float(r["lon"])
            except Exception: continue
            if ok(lat, lon): return round(lat, 6), round(lon, 6), q
    return None

out, miss = {}, []
for line in open(os.path.join(D, "cgv_raw_all.txt"), encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.strip(): continue
    region, name, sp, addr, status = line.split("|")
    if status != "운영중": continue
    g = geocode(addr)
    if g: out[name] = {"lat": g[0], "lng": g[1]}
    else: miss.append(name)
    print(name, "ok" if g else "MISS", flush=True)

json.dump(out, open(os.path.join(D, "cgv_coords.json"), "w"), ensure_ascii=False, indent=1)
print("\nGEOCODED", len(out), "MISS", len(miss), miss)
