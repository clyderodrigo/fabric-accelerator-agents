"""Example M3 data generator. Copy to build-output/m3replica/generate.py and fill in TABLES.
Writes one INSERT file per table to build-output/m3replica/data/. Run: python build-output/m3replica/generate.py
Rules: use the exact column names from references/m3-reference/tables/<table>.md; dates are INT yyyymmdd;
child rows reuse keys from their parents; row counts come from sampleSource.volume (see agent file).
Values come from build-output/m3replica/industry-profile.json (written first by the agent), never generic "Item N" names. Profile shape:
  {"items": [{"itno": "TSH-1024-BLK-M", "description": "Crew tee black M", "group": "TSH", "type": "FG"}, ...]   # or "styles"/"colours"/"sizes" to expand
   "pools": {"warehouses": [...], "locations": [...], "seasons": [...], "itemGroups": [...]},                  # any pool the tables need
   "seasonalByMonth": [12 demand weights, Jan..Dec]}"""
import json, random, datetime, pathlib

CFG = json.loads(pathlib.Path("BUILD-CONFIG/CONFIG.json").read_text(encoding="utf-8"))
YEARS = CFG["sampleSource"]["years"]
SCALE = {"small": 1, "medium": 10, "large": 100}[CFG["sampleSource"]["volume"]]
SCHEMA = CFG["sampleSource"].get("source", "m3") + "_" + "_".join(__import__("re").findall(r"[a-z0-9]+", CFG["process"].lower()))
OUT = pathlib.Path("build-output/m3replica/data"); OUT.mkdir(parents=True, exist_ok=True)
random.seed()  # data does not need to be repeatable
TODAY = datetime.date.today()
CONO = 100


def d(days_ago):                       # date as M3 INT yyyymmdd
    return int((TODAY - datetime.timedelta(days=days_ago)).strftime("%Y%m%d"))


PROFILE = json.loads(pathlib.Path("build-output/m3replica/industry-profile.json").read_text(encoding="utf-8"))


def pool(name):                        # a value pool from the industry profile (warehouses, locations, seasons, ...)
    return PROFILE["pools"][name]


def rand_date():                       # seasonal: months are drawn in proportion to the profile's demand weights
    w = PROFILE.get("seasonalByMonth") or [1] * 12
    while True:
        days = random.randint(0, YEARS * 365)
        dt = TODAY - datetime.timedelta(days=days)
        if random.random() * max(w) <= w[dt.month - 1]:
            return int(dt.strftime("%Y%m%d"))


def q(v):                              # SQL literal
    return "NULL" if v is None else (f"'{v}'" if isinstance(v, str) else str(v))


def write(table, columns, rows):
    lines = []
    for i in range(0, len(rows), 500):
        batch = ",\n".join("(" + ", ".join(q(v) for v in r) + ")" for r in rows[i:i + 500])
        lines.append(f"INSERT INTO {SCHEMA}.{table} ({', '.join(columns)}) VALUES\n{batch};\n")
    (OUT / f"{table}.sql").write_text("\n".join(lines), encoding="utf-8")
    print(table, len(rows), "rows")


# --- master table: items (50 * SCALE rows), industry specific values from the profile ---
want = 50 * SCALE
if PROFILE.get("items"):
    base = PROFILE["items"]
else:                                   # expand style x colour x size when the profile lists those instead
    base = [{"itno": f"{s['code']}-{c['code']}-{z}", "description": f"{s['name']} {c['name']} {z}", "group": s["group"], "type": "FG"}
            for s in PROFILE["styles"] for c in PROFILE["colours"] for z in PROFILE["sizes"]]
random.shuffle(base)
itm = base[:want]                       # item numbers must stay unique: never repeat, extend the profile instead
if len(itm) < want:
    print(f"WARNING: profile gives {len(itm)} unique items, wanted {want}. Add styles/colours/sizes to industry-profile.json.")
items = [x["itno"] for x in itm]
write("MITMAS", ["MMCONO", "MMITNO", "MMITDS", "MMITGR", "MMSTAT", "MMRGDT", "MMLMDT", "MMCHNO"],
      [(CONO, x["itno"], x["description"], x["group"], "20", d(900), rand_date(), 1) for x in itm])

# --- header + lines pattern: parent keys first, children pick from parents ---
# headers = [...]; write("HEADER", cols, rows)
# lines   = [(CONO, random.choice(header_keys), line_no, random.choice(items), ...)]; write("LINE", cols, lines)
