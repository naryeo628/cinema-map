# 지번 주소라 실패한 지점: 읍·면·동 단위까지 줄여 근사 좌표를 잡는다(approx 표시)
import json, re, time, urllib.parse, urllib.request

UA = "cinema-map-builder/1.0 (static site build)"
cache = json.load(open("geo_cache.json", encoding="utf-8"))

def nom(q):
    key = "search:" + json.dumps({"addressdetails": 1, "limit": 3, "q": q}, sort_keys=True, ensure_ascii=False)
    if key in cache: return cache[key]
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": q, "limit": 3, "addressdetails": 1, "format": "jsonv2", "countrycodes": "kr"})
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: res = json.load(r)
    except Exception: res = []
    cache[key] = res
    json.dump(cache, open("geo_cache.json", "w"), ensure_ascii=False)
    time.sleep(1.1)
    return res

def ok(lat, lon): return 33.0 <= lat <= 38.7 and 125.0 <= lon <= 131.0

rows = {}
for line in open("cgv_raw_all.txt", encoding="utf-8"):
    if not line.strip(): continue
    _g, nm, _sp, ad, st = line.rstrip("\n").split("|")
    if st == "운영중": rows[nm] = ad

coords = json.load(open("cgv_coords.json", encoding="utf-8"))
for nm in [n for n in rows if n not in coords]:
    a = re.sub(r"\s*\(.*?\)", "", rows[nm]).strip()
    toks = a.split()
    for cut in (4, 3, 2):
        q = " ".join(toks[:cut])
        if not q: continue
        for r in nom(q):
            try: lat, lon = float(r["lat"]), float(r["lon"])
            except Exception: continue
            if ok(lat, lon):
                coords[nm] = {"lat": round(lat, 6), "lng": round(lon, 6), "approx": True}
                print(nm, "→", q, flush=True)
                break
        if nm in coords: break
    else:
        print(nm, "MISS", flush=True)

json.dump(coords, open("cgv_coords.json", "w"), ensure_ascii=False, indent=1)
left = [n for n in rows if n not in coords]
print("\nTOTAL", len(coords), "/", len(rows), " 남은 누락", left)
