"""One-off script: map PhonePe district names -> GeoJSON district names.
Run:  python prep_geo.py   (creates data/district_geo_map.csv)
"""
import json, difflib
import pandas as pd

OVERRIDES = {  # (state, phonepe_name) -> geojson name
    ("andhra-pradesh", "spsr nellore"): "s.p.s. nellore",
    ("chhattisgarh", "kabirdham"): "kabeerdham",
    ("gujarat", "chhotaudepur"): "chhota udaipur",
    ("gujarat", "mahesana"): "mehsana",
    ("jammu-&-kashmir", "poonch"): "punch",
    ("tamil-nadu", "the nilgiris"): "nilgiris",
    ("west-bengal", "koch bihar"): "koch bihar",
    ("west-bengal", "darjiling"): "darjeeling",
    ("telangana", "kumuram bheem asifabad"): "komaram bheem",
    ("andhra-pradesh", "ysr"): "y.s.r. kadapa",
    ("arunachal-pradesh", "dibang valley"): "lower dibang valley",
    ("bihar", "kaimur bhabua"): "kaimur",
    ("bihar", "purbi champaran"): "east champaran",
    ("bihar", "pashchim champaran"): "west champaran",
    ("chhattisgarh", "dantewada"): "dakshin bastar dantewada",
    ("chhattisgarh", "kanker"): "uttar bastar kanker",
    ("chhattisgarh", "korea"): "koriya",
    ("gujarat", "the dangs"): "dang",
    ("gujarat", "dohad"): "dahod",
    ("gujarat", "kachchh"): "kutch",
    ("haryana", "mewat"): "nuh",
    ("ladakh", "leh ladakh"): "leh",
    ("madhya-pradesh", "east nimar"): "khandwa",
    ("maharashtra", "mumbai suburban"): "mumbai",
    ("odisha", "baleshwar"): "balasore",
    ("odisha", "sonepur"): "subarnapur",
    ("uttar-pradesh", "kheri"): "lakhimpur kheri",
    ("west-bengal", "south twenty four parganas"): "south 24 parganas",
    ("west-bengal", "north twenty four parganas"): "north 24 parganas",
    ("sikkim", "east"): "east sikkim", ("sikkim", "west"): "west sikkim",
    ("sikkim", "north"): "north sikkim", ("sikkim", "south"): "south sikkim",
}
feats = json.load(open("data/india_districts.geojson"))["features"]
by = {}
for f in feats:
    by.setdefault(f["properties"]["state"], []).append(f["properties"]["district"])

m = pd.read_csv("data/map_transaction.csv", index_col=0)
m["d"] = m.district.str.replace(" district", "", regex=False)
rows = []
for s, d in m[["states", "d"]].drop_duplicates().values:
    cands = by.get(s, [])
    if s == "delhi": g = "delhi"  # PhonePe has 11 Delhi districts, boundary file has 1
    elif (s, d) in OVERRIDES: g = OVERRIDES[(s, d)]
    elif d in cands: g = d
    else:
        h = difflib.get_close_matches(d, cands, 1, 0.85)
        g = h[0] if h else None
    rows.append((s, d, g if g in cands else None))
out = pd.DataFrame(rows, columns=["states", "district_clean", "geo_district"])
out.to_csv("data/district_geo_map.csv", index=False)
print(f"mapped {out.geo_district.notna().sum()}/{len(out)}")
print(out[out.geo_district.isna()].to_string())
