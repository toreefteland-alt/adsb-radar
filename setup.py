#!/usr/bin/env python3
"""One-time setup / Førstegangsoppsett.

Downloads public data and builds the files the radar needs in ./data:
  - map.json       coastline + airports around your receiver (Natural Earth, OurAirports; public domain)
  - aircraft.db    aircraft registry (tar1090-db) so aircraft show type and registration
  - airport.json   runways of the airport in config.json ("airport"), for the runway/approach view

Run:  python setup.py
Needs only Python 3.8+ (no extra packages) and an internet connection. Re-run any time to refresh.
"""
import csv
import gzip
import io
import json
import sqlite3
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)
UA = {"User-Agent": "dump1090-radar-share/1.0 (setup script)"}

COAST_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_coastline.geojson"
WORLD_COAST_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_coastline.geojson"
AIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
RUNWAYS_URL = "https://davidmegginson.github.io/ourairports-data/runways.csv"
AIRCRAFT_URL = "https://github.com/wiedehopf/tar1090-db/raw/csv/aircraft.csv.gz"
DLAT, DLON = 6.5, 12.5  # map extent around the receiver (degrees)


def get(url, what):
    print(f"Downloading {what} ...", flush=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def load_config():
    cfg = {"receiver_url": "http://localhost:8080", "home": None, "airport": None}
    p = HERE / "config.json"
    if p.exists():
        cfg.update(json.loads(p.read_text(encoding="utf-8")))
    return cfg


def find_home(cfg):
    if cfg.get("home"):
        return float(cfg["home"][0]), float(cfg["home"][1])
    try:
        with urllib.request.urlopen(cfg["receiver_url"].rstrip("/") + "/data/receiver.json", timeout=5) as r:
            d = json.loads(r.read())
        return float(d["lat"]), float(d["lon"])
    except Exception:
        pass
    print("\nCould not read your position from the receiver.")
    print("Enter your receiver position (decimal degrees), or put it in config.json as \"home\": [lat, lon].")
    try:
        lat = float(input("Latitude  (e.g. 58.97): ").replace(",", "."))
        lon = float(input("Longitude (e.g. 5.73):  ").replace(",", "."))
    except (ValueError, EOFError):
        sys.exit("No valid position. Edit config.json and run setup.py again.")
    return lat, lon


def build_map(lat0, lon0):
    inside = lambda lon, lat: abs(lat - lat0) <= DLAT and abs(lon - lon0) <= DLON
    lines = []
    for feature in json.loads(get(COAST_URL, "coastline (Natural Earth, ~10 MB)"))["features"]:
        geom = feature["geometry"]
        parts = geom["coordinates"] if geom["type"] == "MultiLineString" else [geom["coordinates"]]
        for part in parts:
            run = []
            for lon, lat in part:
                if inside(lon, lat):
                    run.append([round(lon, 3), round(lat, 3)])
                else:
                    if len(run) > 1:
                        lines.append(run)
                    run = []
            if len(run) > 1:
                lines.append(run)
    # Whole world, less detailed (50 m scale): shown when you zoom out to 1000 km or more
    world = []
    for feature in json.loads(get(WORLD_COAST_URL, "world coastline (Natural Earth 50m, ~2 MB)"))["features"]:
        geom = feature["geometry"]
        parts = geom["coordinates"] if geom["type"] == "MultiLineString" else [geom["coordinates"]]
        for part in parts:
            if len(part) > 1:
                world.append([[round(lon, 2), round(lat, 2)] for lon, lat in part])
    airports, world_airports = [], []
    text = get(AIRPORTS_URL, "airports (OurAirports)").decode("utf-8", "replace")
    for row in csv.DictReader(io.StringIO(text)):
        if row["type"] not in ("large_airport", "medium_airport") or not row["iata_code"]:
            continue
        lat, lon = float(row["latitude_deg"]), float(row["longitude_deg"])
        ap = {"icao": row["ident"], "iata": row["iata_code"], "name": row["name"],
              "lat": round(lat, 4), "lon": round(lon, 4)}
        if inside(lon, lat):
            airports.append(ap)
        if row["type"] == "large_airport":
            world_airports.append(ap)
    out = DATA / "map.json"
    out.write_text(json.dumps({"coast": lines, "airports": airports, "world": world, "worldAirports": world_airports},
                              separators=(",", ":")), encoding="utf-8")
    print(f"map.json: {len(lines)} local coast lines, {len(airports)} local airports, "
          f"{len(world)} world coast lines, {len(world_airports)} world airports, {out.stat().st_size // 1024} KB")


def build_airport(icao):
    if not icao:
        (DATA / "airport.json").unlink(missing_ok=True)
        return
    icao = icao.upper()
    apt = None
    for row in csv.DictReader(io.StringIO(get(AIRPORTS_URL, "airports").decode("utf-8", "replace"))):
        if row["ident"] == icao or row["icao_code"] == icao or row["gps_code"] == icao:
            apt = row
            break
    if not apt:
        print(f"Airport {icao} not found in OurAirports; skipping runways.")
        return
    runways = []
    for r in csv.DictReader(io.StringIO(get(RUNWAYS_URL, "runways").decode("utf-8", "replace"))):
        if r["airport_ident"] != apt["ident"] or r["closed"] == "1":
            continue
        try:
            runways.append({"a": [float(r["le_latitude_deg"]), float(r["le_longitude_deg"])], "na": r["le_ident"],
                            "b": [float(r["he_latitude_deg"]), float(r["he_longitude_deg"])], "nb": r["he_ident"],
                            "hdg": float(r["le_heading_degT"])})
        except ValueError:
            continue  # runways without coordinates (e.g. helipads, unpaved strips)
    out = {"icao": apt["ident"], "iata": apt["iata_code"], "name": apt["name"],
           "lat": float(apt["latitude_deg"]), "lon": float(apt["longitude_deg"]), "runways": runways}
    (DATA / "airport.json").write_text(json.dumps(out), encoding="utf-8")
    print(f"airport.json: {apt['name']} with {len(runways)} runways")


def build_aircraft_db():
    raw = gzip.decompress(get(AIRCRAFT_URL, "aircraft registry (tar1090-db, ~9 MB)")).decode("utf-8", "replace")
    tmp = DATA / "aircraft.tmp"
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    db.execute("CREATE TABLE ac(hex TEXT PRIMARY KEY, reg, maker, model, typecode, cls, operator, owner, mil)")
    rows = []
    for line in raw.splitlines():
        f = line.split(";")
        if len(f) < 5 or not (f[1] or f[2] or f[4]):
            continue
        rows.append((f[0].upper(), f[1], "", f[4], f[2], "H" if "HELICOPTER" in f[4].upper() else "", "", "",
                     1 if f[3][:1] == "1" else 0))
    db.executemany("INSERT OR REPLACE INTO ac VALUES(?,?,?,?,?,?,?,?,?)", rows)
    db.commit()
    db.close()
    tmp.replace(DATA / "aircraft.db")
    print(f"aircraft.db: {len(rows)} aircraft")


if __name__ == "__main__":
    cfg = load_config()
    lat, lon = find_home(cfg)
    print(f"Using position {lat:.4f}, {lon:.4f}")
    build_map(lat, lon)
    build_airport(cfg.get("airport"))
    build_aircraft_db()
    print("\nDone. Start the radar with:  python server.py   (then open http://localhost:8090)")
