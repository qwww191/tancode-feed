#!/usr/bin/env python3
"""รวมข้อมูลจากฐานข้อมูลของทันโค้ดเป็น feed.json ให้แอปมือถือดึง
ใช้: python3 build.py codes=ไฟล์ events=ไฟล์ deals=ไฟล์ meta=ไฟล์   (ไฟล์จาก db_list แบบ as_file)
ที่เก็บนี้เป็นสาธารณะ จึงใส่เฉพาะโค้ดและราคา ไม่ใส่รายการที่เล็งไว้หรือสิ่งที่มาจากบัญชีผู้ใช้"""
import json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "feed.json")
CODE = "title type value min cap code start end dow daily card cat link how note trust src srcName checked full".split()
EVENT = "title at kind status note src cards repeat until".split()
DEAL = "title price was pct lo hi days rating url srcName checked shop cat promo tip asof img pic".split()
now = time.time(); day = lambda d: time.strftime("%Y-%m-%d", time.gmtime(now + 7 * 3600 + d * 86400))
D = re.compile(r"^20\d\d-[01]\d-[0-3]\d"); H = re.compile(r"^https://[^\s\"'<>]+$")

def load(p):
    o = {}
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if line.startswith("{"):
            x = json.loads(line)
            if "id" in x and isinstance(x.get("data"), dict): o[x["id"]] = x["data"]
    return o
def pick(d, keys): return {k: d[k] for k in keys if d.get(k) not in (None, "", [])}
def die(m): print("หยุด ไม่ได้เขียน feed.json:", m); sys.exit(1)

a = dict(x.split("=", 1) for x in sys.argv[1:]); need = {"codes", "events", "deals", "meta"}
if set(a) != need: die("ต้องส่งครบ codes= events= deals= meta=")
raw = {k: load(v) for k, v in a.items()}; skip = []
codes = {}
for i, c in raw["codes"].items():
    if c.get("trust") == "app": continue
    if not c.get("title") or c.get("type") not in ("percent", "baht", "ship") or not D.match(str(c.get("end", ""))): skip.append(i); continue
    if str(c["end"])[:10] >= day(0): codes[i] = pick(c, CODE)
events = {}
for i, e in raw["events"].items():
    if e.get("status") == "app": continue
    if not e.get("title") or not D.match(str(e.get("at", ""))): skip.append(i); continue
    if str(e.get("until") or e["at"])[:10] >= day(0): events[i] = pick(e, EVENT)
deals = {}
for i, d in raw["deals"].items():
    if not d.get("title") or not isinstance(d.get("price"), (int, float)) or d["price"] <= 0 or not H.match(str(d.get("url", ""))) or not D.match(str(d.get("checked", ""))): skip.append(i); continue
    x = pick(d, DEAL)
    if not H.match(str(x.get("img", "https://x"))): x.pop("img")
    deals[re.sub(r"^w-", "x-", i)] = x
up = (raw["meta"].get("feed") or {}).get("updatedAt", "")
if not D.match(up): die("meta/feed ไม่มี updatedAt")
if len(codes) < 3 or len(deals) < 10: die(f"ข้อมูลน้อยผิดปกติ โค้ด {len(codes)} สินค้า {len(deals)}")
if os.path.exists(OUT) and json.load(open(OUT, encoding="utf-8"))["updatedAt"] > up: die("ข้อมูลเก่ากว่าที่มีอยู่")
feed = {"v": 1, "updatedAt": up, "drops": raw["meta"]["feed"].get("drops") or ["00:00", "12:00", "18:00", "20:00"], "codes": codes, "events": events, "deals": deals}
s = json.dumps(feed, ensure_ascii=False, sort_keys=True, indent=0, separators=(",", ":"))
if len(s) > 1_500_000: die("ไฟล์ใหญ่เกิน")
tmp = OUT + ".tmp"; open(tmp, "w", encoding="utf-8").write(s); os.replace(tmp, OUT)
json.dump({"ranAt": time.strftime("%Y-%m-%dT%H:%M", time.gmtime(now + 7 * 3600)), "updatedAt": up}, open(os.path.join(HERE, "status.json"), "w"))
print(f"เขียน feed.json แล้ว ข้อมูล {up} โค้ด {len(codes)} รอบ {len(events)} สินค้า {len(deals)} ข้าม {skip or 'ไม่มี'} ขนาด {len(s.encode())//1024} KB")
