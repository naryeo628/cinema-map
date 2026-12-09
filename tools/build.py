import json, re, time, os, urllib.parse, urllib.request

D = os.path.dirname(os.path.abspath(__file__))
UA = "cinema-map-builder/1.0 (static site build)"
CACHE_F = os.path.join(D, "geo_cache.json")
cache = json.load(open(CACHE_F)) if os.path.exists(CACHE_F) else {}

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

BOX = (36.7, 38.5, 126.2, 128.0)
def ok(lat, lon): return BOX[0] <= lat <= BOX[1] and BOX[2] <= lon <= BOX[3]

def geocode(addr):
    """Try progressively looser forms of a Korean address."""
    tries = [addr]
    a = re.sub(r"\s*\(.*?\)", "", addr).strip()
    if a != addr: tries.append(a)
    m = re.match(r"^(\S+시|\S+도|\S+특별시|\S+광역시)\s+(.*)$", a)
    # drop trailing building/floor noise after the road number
    m2 = re.match(r"^(.*?\d+(?:-\d+)?)(?:[,\s].*)?$", a)
    if m2 and m2.group(1) != a: tries.append(m2.group(1))
    for q in tries:
        res = nom({"q": q, "limit": 3, "addressdetails": 1})
        for r in res:
            try: lat, lon = float(r["lat"]), float(r["lon"])
            except: continue
            if ok(lat, lon): return round(lat, 6), round(lon, 6), q
    return None

# ---------------- CGV ----------------
CGV_LABEL = {"아이맥스": "IMAX", "DOLBY ATMOS": "Dolby Atmos", "자동차상영관": "자동차극장",
             "골드클래스": "GOLD CLASS", "씨네앤포레": "CINE & FORET",
             "프라이빗시네마": "PRIVATE CINEMA"}

def parse_blocks(path):
    sec, cur = {}, None
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line: continue
        m = re.match(r"^\[(.+?)(?:\(\d+\))?\]$", line)
        if m: cur = m.group(1); sec[cur] = []; continue
        sec[cur].extend(x.strip() for x in line.split(",") if x.strip())
    return sec

cgv_sp = parse_blocks(os.path.join(D, "cgv_raw.txt"))
cgv_sp_keys = [k for k in cgv_sp if k not in ("서울", "경기")]

MANUAL = json.load(open(os.path.join(D, "manual_coords.json"), encoding="utf-8"))
out, missing = [], []

for line in open(os.path.join(D, "cgv_find.txt"), encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.strip(): continue
    region, branch, sp, addr = line.split("|")
    specials = {CGV_LABEL.get(s.strip(), s.strip()) for s in sp.split(",") if s.strip()}
    for k in cgv_sp_keys:
        if branch in cgv_sp[k]: specials.add(CGV_LABEL.get(k, k))
    g = geocode(addr)
    rec = {"brand": "CGV", "name": f"CGV {branch}", "region": region,
           "addr": addr, "specials": sorted(specials)}
    if g: rec["lat"], rec["lng"] = g[0], g[1]
    else: missing.append(rec["name"])
    out.append(rec)
    print("CGV", branch, "ok" if g else "MISS", flush=True)

# ---------------- MEGABOX ----------------
MEGA_LABEL = {"DOLBY CINEMA": "Dolby Cinema", "DOLBY VISION+ATMOS": "Dolby Vision+Atmos",
              "MEGA MX4D": "MX4D", "MEGA LED": "MEGA LED", "MEGA DOLBY ATMOS": "Dolby Atmos",
              "COMFORT 120": "COMFORT 120°"}
mega_sp = parse_blocks(os.path.join(D, "mega_raw.txt"))
mega_sp_keys = [k for k in mega_sp if k not in ("서울", "경기")]

for r in json.load(open(os.path.join(D, "mega_detail.json"), encoding="utf-8")):
    specials = sorted({MEGA_LABEL.get(k, k) for k in mega_sp_keys if r["name"] in mega_sp[k]})
    rec = {"brand": "메가박스", "name": f"메가박스 {r['name']}", "region": r["region"],
           "addr": r["addr"], "specials": specials}
    if "lat" in r: rec["lat"], rec["lng"] = round(r["lat"], 6), round(r["lng"], 6)
    else: missing.append(rec["name"])
    out.append(rec)

# ---------------- LOTTE ----------------
LOTTE_F = os.path.join(D, "lotte.json")
if not os.path.exists(LOTTE_F):
    import subprocess
    params = ('{"MethodName":"GetTicketingPage","channelType":"HO","osType":"Windows",'
              '"osVersion":"Chrome","division":1,"memberOnNo":"0"}')
    subprocess.run(["curl", "-s", "-m", "30", "-X", "POST",
                    "https://www.lottecinema.co.kr/LCWS/Ticketing/TicketingData.aspx",
                    "--form-string", "paramList=" + params, "-o", LOTTE_F], check=True)
lot = json.load(open(LOTTE_F, encoding="utf-8"))
items = lot["Cinemas"]["Cinemas"]["Items"]
sp_div = {d["DetailDivisionCode"]: d["GroupNameKR"]
          for d in lot["CinemaDivison"]["SpecialTypeDivisions"]["Items"]}
by_cid = {}
for it in items:
    if it["DivisionCode"] == 2:
        nm = sp_div.get(it["DetailDivisionCode"])
        if nm: by_cid.setdefault(it["CinemaID"], set()).add(nm)

for it in items:
    if it["DivisionCode"] != 1 or it["DetailDivisionCode"] not in ("0001", "0002"): continue
    try: lat, lon = float(it["Latitude"]), float(it["Longitude"])
    except: continue
    rev = nom({"lat": lat, "lon": lon, "addressdetails": 1}, kind="reverse")
    ad = rev.get("address", {}) if isinstance(rev, dict) else {}
    prov = ad.get("province") or ad.get("state") or ad.get("city") or ""
    if "서울" in prov: region = "서울"
    elif "경기" in prov: region = "경기"
    else:
        print("LOTTE skip", it["CinemaNameKR"], prov, flush=True); continue
    sido = ad.get("province") or ad.get("state") or ad.get("city") or ""
    sigungu = ad.get("city") if ad.get("province") or ad.get("state") else ad.get("borough") or ""
    gu = ad.get("borough") or ad.get("city_district") or ad.get("county") or ""
    head = " ".join(x for x in dict.fromkeys([sido, sigungu, gu]) if x)
    addr = (head + " " + it.get("CinemaAddrSummary", "")).strip()
    out.append({"brand": "롯데시네마", "name": f"롯데시네마 {it['CinemaNameKR']}",
                "region": region, "addr": addr or it.get("CinemaAddrSummary", ""),
                "lat": round(lat, 6), "lng": round(lon, 6),
                "specials": sorted(by_cid.get(it["CinemaID"], []))})
    print("LOTTE", it["CinemaNameKR"], region, flush=True)

for r in out:
    if "lat" not in r and r["name"] in MANUAL:
        m = MANUAL[r["name"]]
        r["lat"], r["lng"] = m["lat"], m["lng"]
        if m.get("approx"): r["approx"] = True
missing = [r["name"] for r in out if "lat" not in r]
out = [r for r in out if "lat" in r]
out.sort(key=lambda r: (r["brand"], r["name"]))
json.dump(cache, open(CACHE_F, "w"), ensure_ascii=False)
OUT = os.path.join(D, "..", "data", "theaters.json")
json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
print("\nTOTAL", len(out), "DROPPED(no coords)", len(missing), missing)
