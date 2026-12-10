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

BOX = (33.0, 38.7, 125.0, 131.0)
def ok(lat, lon): return BOX[0] <= lat <= BOX[1] and BOX[2] <= lon <= BOX[3]

# 주소·행정구역명 앞머리를 17개 시·도 라벨로
SIDO = [
    ("서울", "서울"), ("부산", "부산"), ("대구", "대구"), ("인천", "인천"),
    ("광주", "광주"), ("대전", "대전"), ("울산", "울산"), ("세종", "세종"),
    ("경기", "경기"), ("강원", "강원"), ("충청북도", "충북"), ("충북", "충북"),
    ("충청남도", "충남"), ("충남", "충남"), ("전라북도", "전북"), ("전북", "전북"),
    ("전라남도", "전남"), ("전남", "전남"), ("경상북도", "경북"), ("경북", "경북"),
    ("경상남도", "경남"), ("경남", "경남"), ("제주", "제주"),
]

def sido(text):
    t = (text or "").strip()
    # '전남광주통합특별시' 처럼 두 지역명이 붙은 경우 뒤쪽(실제 소속)을 쓴다
    if t.startswith("전남광주"): return "광주"
    for pre, label in SIDO:
        if t.startswith(pre): return label
    return ""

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

CGV_COORD_F = os.path.join(D, "cgv_coords.json")
cgv_coord = json.load(open(CGV_COORD_F, encoding="utf-8")) if os.path.exists(CGV_COORD_F) else {}

for line in open(os.path.join(D, "cgv_raw_all.txt"), encoding="utf-8"):
    line = line.rstrip("\n")
    if not line.strip(): continue
    _grp, branch, sp, addr, status = line.split("|")
    if status != "운영중": continue          # 폐점·휴관 지점 제외
    specials = {CGV_LABEL.get(s.strip(), s.strip()) for s in sp.split(",") if s.strip()}
    for k in cgv_sp_keys:
        if branch in cgv_sp[k]: specials.add(CGV_LABEL.get(k, k))
    rec = {"brand": "CGV", "name": f"CGV {branch}", "region": sido(addr),
           "addr": addr, "specials": sorted(specials)}
    c = cgv_coord.get(branch)
    if not c:                                  # 미리 받아둔 좌표가 없으면 그 자리에서 지오코딩
        g = geocode(addr)
        if g: c = {"lat": g[0], "lng": g[1]}
    if c:
        rec["lat"], rec["lng"] = c["lat"], c["lng"]
        if c.get("approx"): rec["approx"] = True
    else: missing.append(rec["name"])
    out.append(rec)

# ---------------- MEGABOX ----------------
MEGA_LABEL = {"DOLBY CINEMA": "Dolby Cinema", "DOLBY VISION+ATMOS": "Dolby Vision+Atmos",
              "MEGA MX4D": "MX4D", "MEGA LED": "MEGA LED", "MEGA DOLBY ATMOS": "Dolby Atmos",
              "COMFORT 120": "COMFORT 120°"}
mega_sp = parse_blocks(os.path.join(D, "mega_raw.txt"))
mega_sp_keys = [k for k in mega_sp if k not in ("서울", "경기")]

for r in json.load(open(os.path.join(D, "mega_detail.json"), encoding="utf-8")):
    specials = sorted({MEGA_LABEL.get(k, k) for k in mega_sp_keys if r["name"] in mega_sp[k]})
    reg = sido(r["addr"])
    if not reg and "lat" in r:               # 주소를 못 받은 지점은 좌표로 시·도를 되짚는다
        rv = nom({"lat": r["lat"], "lon": r["lng"], "addressdetails": 1}, kind="reverse")
        a2 = rv.get("address", {}) if isinstance(rv, dict) else {}
        reg = sido(a2.get("province") or a2.get("state") or a2.get("city") or "")
    rec = {"brand": "메가박스", "name": f"메가박스 {r['name']}", "region": reg,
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
    if it["DivisionCode"] != 1: continue      # DetailDivisionCode 는 지역코드라 전국이면 거르지 않는다
    try: lat, lon = float(it["Latitude"]), float(it["Longitude"])
    except: continue
    rev = nom({"lat": lat, "lon": lon, "addressdetails": 1}, kind="reverse")
    ad = rev.get("address", {}) if isinstance(rev, dict) else {}
    prov = ad.get("province") or ad.get("state") or ad.get("city") or ""
    region = sido(prov)
    if not region:
        print("LOTTE skip", it["CinemaNameKR"], prov, flush=True); continue
    sido_nm = ad.get("province") or ad.get("state") or ad.get("city") or ""
    sigungu = ad.get("city") if ad.get("province") or ad.get("state") else ad.get("borough") or ""
    gu = ad.get("borough") or ad.get("city_district") or ad.get("county") or ""
    head = " ".join(x for x in dict.fromkeys([sido_nm, sigungu, gu]) if x)
    addr = (head + " " + it.get("CinemaAddrSummary", "")).strip()
    out.append({"brand": "롯데시네마", "name": f"롯데시네마 {it['CinemaNameKR']}",
                "region": region, "addr": addr or it.get("CinemaAddrSummary", ""),
                "lat": round(lat, 6), "lng": round(lon, 6),
                "specials": sorted(by_cid.get(it["CinemaID"], []))})
    print("LOTTE", it["CinemaNameKR"], region, flush=True)

for r in out:
    # 수동 좌표는 자동으로 얻은 좌표보다 우선한다. 읍·면·동 단위 근사값을
    # 건물 좌표로 덮어쓰기 위해서다.
    if r["name"] in MANUAL and ("lat" not in r or r.get("approx")):
        m = MANUAL[r["name"]]
        r["lat"], r["lng"] = m["lat"], m["lng"]
        if m.get("approx"): r["approx"] = True
        else: r.pop("approx", None)
missing = [r["name"] for r in out if "lat" not in r]
out = [r for r in out if "lat" in r]
out.sort(key=lambda r: (r["brand"], r["name"]))
json.dump(cache, open(CACHE_F, "w"), ensure_ascii=False)
OUT = os.path.join(D, "..", "data", "theaters.json")
json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
print("\nTOTAL", len(out), "DROPPED(no coords)", len(missing), missing)
