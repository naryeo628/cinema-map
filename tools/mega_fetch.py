import re, json, html, subprocess, os, time
D = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

LIST = os.path.join(D, "mlist.html")
if not os.path.exists(LIST):
    subprocess.run(["curl", "-sL", "-m", "30", "-A", UA,
                    "https://www.megabox.co.kr/theater/list", "-o", LIST], check=True)
h = open(LIST, encoding="utf-8", errors="ignore").read()
pairs = re.findall(r'href="/theater\?brchNo=(\d+)"[^>]*>([^<]*)', h)
seen, branches = set(), []
for no, nm in pairs:
    nm = html.unescape(nm).strip()
    if nm and no not in seen:
        seen.add(no); branches.append((no, nm))

raw = open(os.path.join(D, "mega_raw.txt"), encoding="utf-8").read()
def sect(name):
    m = re.search(r"\[" + re.escape(name) + r"(?:\(\d+\))?\]\n(.+)", raw)
    return [x.strip() for x in m.group(1).split(",")] if m else []
want = {n: "서울" for n in sect("서울")}
want.update({n: "경기" for n in sect("경기")})

out = []
for no, nm in branches:
    if nm not in want: continue
    if "휴관" in nm: continue
    p = subprocess.run(["curl", "-s", "-m", "25", "-A", UA,
        "-H", "Content-Type: application/json;charset=UTF-8",
        "-H", "Referer: https://www.megabox.co.kr/theater?brchNo=" + no,
        "-H", "X-Requested-With: XMLHttpRequest",
        "-X", "POST", "https://www.megabox.co.kr/on/oh/ohc/Brch/infoPage.do",
        "-d", json.dumps({"brchNo": no})], capture_output=True, text=True)
    body = p.stdout
    addr = re.findall(r"(?:서울특별시|경기도|인천광역시)[^<\"']{5,80}", body)
    addr = html.unescape(addr[0]).strip() if addr else ""
    if "테헤란로 87길 22 도심공항터미널" in addr: addr = ""
    coords = re.findall(r"(3[5-8]\.\d{4,})\s*,\s*(12[6-9]\.\d{4,})", body)
    if not coords:
        la = re.findall(r"[\"']?(?:lat|latitude|brchLat)[\"']?\s*[:=]\s*[\"']?(3[5-8]\.\d{4,})", body)
        lo = re.findall(r"[\"']?(?:lon|lng|longitude|brchLon)[\"']?\s*[:=]\s*[\"']?(12[6-9]\.\d{4,})", body)
        coords = [(la[0], lo[0])] if la and lo else []
    fac = re.findall(r'<i class="iconset [^"]*"></i>([^<]+)', body)
    fac = [html.unescape(f).strip() for f in fac]
    rec = {"brchNo": no, "name": nm, "region": want[nm], "addr": addr, "facilities": fac}
    if coords:
        rec["lat"] = float(coords[0][0]); rec["lng"] = float(coords[0][1])
    out.append(rec)
    print(no, nm, "coord" if coords else "NOCOORD", "addr" if addr else "NOADDR", len(fac), flush=True)
    time.sleep(0.3)

json.dump(out, open(os.path.join(D, "mega_detail.json"), "w"), ensure_ascii=False, indent=1)
print("TOTAL", len(out))
