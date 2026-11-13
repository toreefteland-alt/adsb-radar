"""Radar screen for dump1090 / readsb / tar1090-style receivers: fetches aircraft data, enriches it,
keeps statistics and raises alerts. Run `python setup.py` once, then `python server.py`.
Open http://localhost:8090.   (Radarskjerm for dump1090/readsb. Kjør setup.py én gang, deretter server.py.)"""
import csv
import json
import math
import os
import re
import sqlite3
import sys
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)

CONFIG = {"language": "en", "receiver_url": "http://localhost:8080", "home": None, "port": 8090,
          "bind": "127.0.0.1", "airport": None, "avinor": False, "military_feed": True, "atc_links": []}
if (HERE / "config.json").exists():
    CONFIG.update(json.loads((HERE / "config.json").read_text(encoding="utf-8")))
LANG = "no" if str(CONFIG["language"]).lower().startswith(("no", "nb", "nn")) else "en"
DUMP1090 = os.environ.get("DUMP1090_URL", CONFIG["receiver_url"]).rstrip("/")
LOOKUP_DB = DATA / "aircraft.db"
STATS_DB = DATA / "radar.db"
PORT = int(CONFIG["port"])

# Server-side texts (alerts are stored with the text of the language active when they were raised)
TEXTS = {
    "hijack": ("Kapring (7500)", "Hijacking (7500)"), "radiofail": ("Radiosvikt (7600)", "Radio failure (7600)"),
    "mayday": ("Nødsignal (7700)", "Emergency (7700)"), "mil": ("Militært fly", "Military aircraft"),
    "ambulance": ("Ambulanse eller redning", "Ambulance or rescue"), "heli": ("Helikopter", "Helicopter"),
    "rare": ("Sjelden flytype: ", "Rare aircraft type: "), "milnet": ("Militært fly (nettdata)", "Military aircraft (web data)"),
    "record": ("Ny rekkeviddrekord", "New range record"), "kmaway": (" km unna", " km away"),
    "closest": ("nærmest om ", "closest in "), "min": (" min", " min"),
}


def tx(key):
    return TEXTS[key][0 if LANG == "no" else 1]
POLAR_BINS = 72            # 5 grader per sektor
MAX_PLAUSIBLE_KM = 600     # ADS-B rekker ikke lenger, alt over er dekodingsfeil
ALERT_REPEAT_S = 6 * 3600  # the same aircraft/alert is not repeated before this has passed

EMERGENCY = {"7500": "hijack", "7600": "radiofail", "7700": "mayday"}
MIL_TEXT = re.compile(r"air force|\bnavy\b|\barmy\b|marine corps|luftwaffe|luftforsvar|forsvaret|military|\bnato\b", re.I)
MIL_CALLSIGN = re.compile(r"^(RCH|RRR|NATO|GAF|BAF|NAF|NOW|CTM|IAM|SVF|DAF|PLF)\d")
MIL_HEX = [(0xADF7C8, 0xAFFFFF), (0x43C000, 0x43CFFF), (0x478100, 0x4781FF),
           (0x3EA000, 0x3EBFFF), (0x3F4000, 0x3FBFFF)]
AMBULANCE = re.compile(r"ambulanse|ambulance|lifeflight|air rescue|redningshelikopter", re.I)
# Rare or special aircraft types worth watching for (ICAO type codes)
RARE_TYPES = {
    "A388": "Airbus A380", "A124": "Antonov An-124", "A225": "Antonov An-225", "B748": "Boeing 747-8",
    "B744": "Boeing 747-400", "B742": "Boeing 747-200", "B741": "Boeing 747-100", "B74S": "Boeing 747SP",
    "BLCF": "Airbus Beluga", "A3ST": "Airbus Beluga XL", "B703": "Boeing 707", "CONC": "Concorde",
    "C5M": "C-5 Galaxy", "C17": "C-17 Globemaster", "K35R": "KC-135 tankfly", "KC10": "KC-10 tankfly",
    "A400": "Airbus A400M", "E3TF": "AWACS", "E3CF": "AWACS", "P8": "P-8 Poseidon", "B52": "B-52",
    "B1": "B-1 Lancer", "B2": "B-2 Spirit", "U2": "U-2", "DC3": "Douglas DC-3", "DC6": "Douglas DC-6",
    "DC10": "DC-10", "MD11": "MD-11", "AN12": "Antonov An-12", "AN26": "Antonov An-26",
    "IL76": "Ilyushin Il-76", "T154": "Tupolev Tu-154", "V22": "V-22 Osprey",
}
# Alerts for aircraft heading towards you: closest pass within this distance and time
INBOUND_MAX_CPA_KM = 60
INBOUND_MAX_MIN = 30
NEAR_KM = 25               # special aircraft closer than this are alerted regardless of heading
# Military aircraft from an open web service fed by many antennas. Many military aircraft do not send ADS-B
# or are too far away for your antenna. The whole world list is downloaded without sending your position
# anywhere, and filtered locally. Turn off with "military_feed": false in config.json.
EXT_URL = "https://api.adsb.lol/v2/mil"
EXT_EVERY_S = 30
EXT_MAX_KM = float(CONFIG.get("external_max_km", 450))  # raise (e.g. 20000) to see military aircraft worldwide
KNOT_KMH = 1.852


def fetch_json(path):
    with urllib.request.urlopen(DUMP1090 + path, timeout=3) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def distance_bearing(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    km = 6371.0 * 2 * math.asin(math.sqrt(h))
    brg = math.degrees(math.atan2(math.sin(dl) * math.cos(p2),
                                  math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)))
    return km, brg % 360


def classify(a, info):
    """Returns (kind, level, text) for everything worth alerting about."""
    found = []
    squawk = a.get("squawk")
    flight = (a.get("flight") or "").strip()
    text = f"{info.get('operator', '')} {info.get('owner', '')}"
    if squawk in EMERGENCY:
        found.append(("emergency", "red", tx(EMERGENCY[squawk])))
    try:
        code = int(a["hex"], 16)
    except ValueError:
        code = -1
    if info.get("mil") or MIL_TEXT.search(text) or MIL_CALLSIGN.match(flight) or any(lo <= code <= hi for lo, hi in MIL_HEX):
        found.append(("military", "amber", tx("mil")))
    heli = a.get("category", "").lower() == "a7" or (info.get("cls") or "").startswith("H")
    if AMBULANCE.search(text):
        found.append(("ambulance", "amber", tx("ambulance")))
    elif heli:
        found.append(("heli", "info", tx("heli")))
    rare = RARE_TYPES.get(info.get("typecode", ""))
    if rare and not any(f[0] == "military" for f in found):
        found.append(("rare", "amber", f"{tx('rare')}{rare}"))
    return found


def inbound(home, lat, lon, track, speed_kt):
    """Works out whether the aircraft is approaching you. Returns (minutes to closest pass, distance at closest pass)
    or None. A flat earth is accurate enough at these distances."""
    if track is None or not speed_kt or speed_kt < 30:
        return None
    x = (lon - home[1]) * math.cos(math.radians(home[0])) * 111.32
    y = (lat - home[0]) * 110.57
    v = speed_kt * KNOT_KMH
    vx, vy = v * math.sin(math.radians(track)), v * math.cos(math.radians(track))
    hours = -(x * vx + y * vy) / (v * v)
    if hours <= 0:
        return None
    cpa = math.hypot(x + vx * hours, y + vy * hours)
    minutes = hours * 60
    if cpa > INBOUND_MAX_CPA_KM or minutes > INBOUND_MAX_MIN:
        return None
    return round(minutes, 1), round(cpa)


class Radar:
    def __init__(self):
        self.lock = threading.Lock()
        self.interval = 1.0  # seconds between polls of the receiver; adjustable from the page (Speed button)
        self.home = None
        self.tracks = {}
        self.payload = {"ok": False, "aircraft": []}
        self.last_messages = None
        self.last_poll = None
        self.msg_rate = 0.0
        self.info_cache = {}
        self.summary = {}
        self.summary_at = 0
        self.record_alert_at = 0
        self.ext = []
        self.ext_ok = None

    def run_external(self):
        """Fetches military aircraft from the web in the background. Fails silently; the radar works without it."""
        while True:
            try:
                req = urllib.request.Request(EXT_URL, headers={"User-Agent": "dump1090-radar-share/1.0 (personal use)"})
                with urllib.request.urlopen(req, timeout=15) as r:
                    data = json.loads(r.read().decode("utf-8", "replace"))
                self.ext = [a for a in data.get("ac", []) if a.get("lat") is not None and a.get("lon") is not None]
                self.ext_ok = time.time()
            except Exception:
                pass
            time.sleep(EXT_EVERY_S)

    def external_aircraft(self, stats, local_hex, now):
        out = []
        if self.home is None or not self.ext_ok or now - self.ext_ok > 180:
            return out
        for e in self.ext:
            hexcode = str(e.get("hex", "")).upper().lstrip("~")
            if not hexcode or hexcode in local_hex:
                continue
            try:
                lat, lon = float(e["lat"]), float(e["lon"])
            except (TypeError, ValueError):
                continue
            km, brg = distance_bearing(self.home[0], self.home[1], lat, lon)
            if km > EXT_MAX_KM:
                continue
            # The position is almost 30 seconds old on average, so it is moved forward along the track.
            age = now - self.ext_ok + float(e.get("seen_pos") or 0)
            track, gs = e.get("track"), e.get("gs")
            if isinstance(track, (int, float)) and isinstance(gs, (int, float)) and 0 < age < 120:
                d = gs * KNOT_KMH * age / 3600
                lat += d * math.cos(math.radians(track)) / 110.57
                lon += d * math.sin(math.radians(track)) / (111.32 * math.cos(math.radians(lat)))
                km, brg = distance_bearing(self.home[0], self.home[1], lat, lon)
            else:
                track = gs = None
            flight = (e.get("flight") or "").strip()
            alt = e.get("alt_baro")
            inb = inbound(self.home, lat, lon, track, gs)
            if inb or km <= NEAR_KM:
                info = {"typecode": e.get("t") or "", "operator": ""}
                self.raise_alert(stats, now, hexcode, flight, "military_net", "amber",
                                 tx("milnet"), info, km, inb)
            out.append({
                "hex": hexcode, "flight": flight, "lat": lat, "lon": lon, "km": km, "brg": brg,
                "alt": alt if isinstance(alt, (int, float)) else None, "ground": alt == "ground",
                "track": track, "speed": gs, "typecode": e.get("t") or "", "reg": e.get("r") or "",
                "squawk": e.get("squawk"), "inbound": {"min": inb[0], "cpa": inb[1]} if inb else None,
            })
        return out

    def lookup(self, db, hexcode):
        if hexcode not in self.info_cache:
            row = db.execute("SELECT reg,maker,model,typecode,cls,operator,owner,mil FROM ac WHERE hex=?",
                             (hexcode,)).fetchone()
            keys = ("reg", "maker", "model", "typecode", "cls", "operator", "owner", "mil")
            self.info_cache[hexcode] = dict(zip(keys, row)) if row else {}
        return self.info_cache[hexcode]

    def run(self):
        lookup = sqlite3.connect(f"file:{LOOKUP_DB.as_posix()}?mode=ro", uri=True)
        stats = sqlite3.connect(STATS_DB)
        stats.executescript("""
            CREATE TABLE IF NOT EXISTS sightings(day TEXT, hex TEXT, flight TEXT, typecode TEXT, first REAL, last REAL,
                max_km REAL DEFAULT 0, PRIMARY KEY(day, hex));
            CREATE TABLE IF NOT EXISTS polar(bin INTEGER PRIMARY KEY, km REAL);
            CREATE TABLE IF NOT EXISTS alerts(t REAL, hex TEXT, flight TEXT, kind TEXT, level TEXT, text TEXT, detail TEXT);
            CREATE INDEX IF NOT EXISTS alerts_t ON alerts(t);
        """)
        while True:
            started = time.time()
            try:
                self.poll(lookup, stats)
            except Exception as e:  # receiver may be stopped; try again next second
                with self.lock:
                    self.payload = {**self.payload, "ok": False, "error": str(e), "aircraft": []}
            time.sleep(max(0.05, self.interval - (time.time() - started)))

    def poll(self, lookup, stats):
        if self.home is None:
            if CONFIG.get("home"):
                self.home = (float(CONFIG["home"][0]), float(CONFIG["home"][1]))
            else:
                r = fetch_json("/data/receiver.json")
                self.home = (r["lat"], r["lon"])
        data = fetch_json("/data/aircraft.json")
        now = time.time()
        day = datetime.now().strftime("%Y-%m-%d")
        if self.last_messages is not None and now > self.last_poll and data["messages"] >= self.last_messages:
            rate = (data["messages"] - self.last_messages) / (now - self.last_poll)
            self.msg_rate = 0.7 * self.msg_rate + 0.3 * rate
        self.last_messages, self.last_poll = data["messages"], now

        out = []
        for a in data["aircraft"]:
            hexcode = a["hex"].upper().lstrip("~")
            a = {**a, "hex": hexcode}
            info = self.lookup(lookup, hexcode)
            flight = (a.get("flight") or "").strip()
            track = self.tracks.setdefault(hexcode, {"trail": deque(maxlen=180), "pos": None})
            track["seen"] = now
            stats.execute(
                """INSERT INTO sightings(day,hex,flight,typecode,first,last,max_km) VALUES(?,?,?,?,?,?,0)
                   ON CONFLICT(day,hex) DO UPDATE SET last=excluded.last,
                   flight=CASE WHEN excluded.flight<>'' THEN excluded.flight ELSE flight END""",
                (day, hexcode, flight, info.get("typecode", ""), now, now))
            km = brg = None
            lat, lon = a.get("lat"), a.get("lon")
            if lat is not None and lon is not None and a.get("seen_pos", 99) < 30:
                km, brg = distance_bearing(self.home[0], self.home[1], lat, lon)
                if km > MAX_PLAUSIBLE_KM:
                    km = brg = None
                else:
                    self.update_position(stats, a, track, flight, km, brg, now, day)
            tags = classify(a, info)
            inb = inbound(self.home, lat, lon, a.get("track"), a.get("speed")) if km is not None else None
            for kind, level, text in tags:
                # Emergency codes always alert. Other special aircraft alert when heading towards you or close.
                if kind == "emergency" or inb or (km is not None and km <= NEAR_KM):
                    self.raise_alert(stats, now, hexcode, flight, kind, level, text, info, km, inb)
            alt = a.get("altitude")
            out.append({
                "hex": hexcode, "flight": flight, "lat": lat if km is not None else None,
                "lon": lon if km is not None else None, "km": km, "brg": brg,
                "alt": alt if isinstance(alt, (int, float)) else None, "ground": alt == "ground",
                "vr": a.get("vert_rate"), "track": a.get("track"), "speed": a.get("speed"),
                "squawk": a.get("squawk"), "rssi": a.get("rssi"), "seen": a.get("seen"),
                "reg": info.get("reg", ""), "typecode": info.get("typecode", ""),
                "model": " ".join(x for x in (info.get("maker", ""), info.get("model", "")) if x),
                "operator": info.get("operator") or info.get("owner", ""),
                "tags": [t[0] for t in tags], "level": self.top_level(tags),
                "inbound": {"min": inb[0], "cpa": inb[1]} if inb else None,
                "trail": list(track["trail"]),
            })
        external = self.external_aircraft(stats, {a["hex"] for a in out}, now)
        stats.commit()
        self.tracks = {k: v for k, v in self.tracks.items() if now - v["seen"] < 300}
        if now - self.summary_at > 5:
            self.summary = self.build_summary(stats, day)
            self.summary_at = now
        with self.lock:
            self.payload = {"ok": True, "now": now, "home": self.home, "aircraft": out, "external": external,
                            "extOk": bool(self.ext_ok and now - self.ext_ok < 180),
                            "msgRate": round(self.msg_rate, 1), **self.summary}

    @staticmethod
    def top_level(tags):
        levels = [t[1] for t in tags]
        return next((x for x in ("red", "amber", "info") if x in levels), None)

    def update_position(self, stats, a, track, flight, km, brg, now, day):
        lat, lon = a["lat"], a["lon"]
        prev = track["pos"]
        # Et hopp flyet ikke kan ha gjort er en dekodingsfeil og skal ikke telle som rekord.
        trusted = False
        if prev:
            jump, _ = distance_bearing(prev[0], prev[1], lat, lon)
            trusted = jump < 2 + (now - prev[2]) * 0.5
        if prev is None or trusted:
            track["pos"] = (lat, lon, now)
            if not track["trail"] or track["trail"][-1] != [lat, lon]:
                track["trail"].append([lat, lon])
        if not trusted:
            return
        best = stats.execute("SELECT max(max_km) FROM sightings").fetchone()[0] or 0
        stats.execute("UPDATE sightings SET max_km=max(max_km,?) WHERE day=? AND hex=?", (km, day, a["hex"]))
        stats.execute("INSERT INTO polar VALUES(?,?) ON CONFLICT(bin) DO UPDATE SET km=max(km,excluded.km)",
                      (int(brg / (360 / POLAR_BINS)) % POLAR_BINS, km))
        if km > best + 5 and best > 0 and now - self.record_alert_at > 300:
            self.record_alert_at = now
            stats.execute("INSERT INTO alerts VALUES(?,?,?,?,?,?,?)",
                          (now, a["hex"], flight, "record", "info", tx("record"), f"{km:.0f} km"))

    def raise_alert(self, stats, now, hexcode, flight, kind, level, text, info, km=None, inb=None):
        seen = stats.execute("SELECT 1 FROM alerts WHERE hex=? AND kind=? AND t>?",
                             (hexcode, kind, now - ALERT_REPEAT_S)).fetchone()
        if not seen:
            parts = [info.get("typecode", ""), info.get("operator", "")]
            if km is not None:
                parts.append(f"{km:.0f}{tx('kmaway')}")
            if inb:
                parts.append(f"{tx('closest')}{inb[0]:.0f}{tx('min')} ({inb[1]} km)")
            detail = ", ".join(x for x in parts if x)
            stats.execute("INSERT INTO alerts VALUES(?,?,?,?,?,?,?)", (now, hexcode, flight, kind, level, text, detail))

    def build_summary(self, stats, day):
        def one(sql, *p):
            return stats.execute(sql, p).fetchone()
        best = one("SELECT max_km, flight, hex, day FROM sightings ORDER BY max_km DESC LIMIT 1")
        return {
            "uniqueToday": one("SELECT count(*) FROM sightings WHERE day=?", day)[0],
            "uniqueAll": one("SELECT count(DISTINCT hex) FROM sightings")[0],
            "maxToday": one("SELECT max(max_km) FROM sightings WHERE day=?", day)[0] or 0,
            "record": {"km": best[0], "flight": best[1] or best[2], "day": best[3]} if best else None,
            "types": [{"type": r[0], "n": r[1]} for r in stats.execute(
                """SELECT typecode, count(*) n FROM sightings WHERE day=? AND typecode<>''
                   GROUP BY typecode ORDER BY n DESC LIMIT 8""", (day,))],
            "polar": {str(b): km for b, km in stats.execute("SELECT bin, km FROM polar")},
            "alerts": [dict(zip(("t", "hex", "flight", "kind", "level", "text", "detail"), r)) for r in stats.execute(
                "SELECT t,hex,flight,kind,level,text,detail FROM alerts ORDER BY t DESC LIMIT 30")],
        }


radar = Radar()
TYPES = {".html": "text/html; charset=utf-8", ".json": "application/json"}


AVINOR_CACHE = {}  # flyplass -> (tid, liste)


def avinor_flights(airport):
    """Avinor open flight data for a Norwegian airport (IATA code). Cached for 60 s to spare the service."""
    hit = AVINOR_CACHE.get(airport)
    if hit and time.time() - hit[0] < 60:
        return hit[1]
    url = f"https://asrv.avinor.no/XmlFeed/v1.0?airport={airport}&TimeFrom=6&TimeTo=24"
    with urllib.request.urlopen(url, timeout=8) as r:
        root = ET.fromstring(r.read())
    out = []
    for f in root.iter("flight"):
        st = f.find("status")
        out.append({
            "id": (f.findtext("flight_id") or "").strip(), "dir": f.findtext("arr_dep"),
            "sched": f.findtext("schedule_time"), "other": f.findtext("airport"),
            "gate": f.findtext("gate"), "belt": f.findtext("belt"), "delayed": f.findtext("delayed") == "Y",
            "status": st.get("code") if st is not None else None, "statusTime": st.get("time") if st is not None else None,
        })
    AVINOR_CACHE[airport] = (time.time(), out)
    return out


def client_config():
    airport = None
    if (DATA / "airport.json").exists():
        airport = json.loads((DATA / "airport.json").read_text(encoding="utf-8"))
    return {"language": LANG, "airport": airport, "avinor": bool(CONFIG["avinor"]),
            "militaryFeed": bool(CONFIG["military_feed"]), "atcLinks": CONFIG["atc_links"]}


class Handler(BaseHTTPRequestHandler):
    def send(self, body, ctype):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/state":
            with radar.lock:
                body = json.dumps(radar.payload, separators=(",", ":")).encode()
            self.send(body, "application/json")
        elif path == "/api/rate":
            # Poll interval in ms, clamped to 250-3000. Only changes how often this server asks the receiver.
            try:
                ms = int(self.path.split("ms=")[-1])
            except ValueError:
                ms = 1000
            radar.interval = min(3000, max(250, ms)) / 1000
            self.send(json.dumps({"interval": radar.interval}).encode(), "application/json")
        elif path == "/api/raw":
            # The receiver's own raw data, unchanged. For local use (the server binds to 127.0.0.1 by default).
            try:
                with urllib.request.urlopen(DUMP1090 + "/data/aircraft.json", timeout=3) as r:
                    body = r.read()
            except Exception as e:
                body = json.dumps({"error": str(e), "aircraft": []}).encode()
            self.send(body, "application/json")
        elif path == "/api/avinor":
            code = self.path.split("airport=")[-1][:3].upper() if "airport=" in self.path else ""
            try:
                if not CONFIG["avinor"]:
                    raise RuntimeError("disabled")
                body = json.dumps(avinor_flights(code) if re.fullmatch(r"[A-Z]{3}", code) else []).encode()
            except Exception as e:
                body = json.dumps([]).encode()
            self.send(body, "application/json")
        elif path == "/api/config":
            self.send(json.dumps(client_config()).encode(), "application/json")
        elif path in ("/", "/map.json"):
            f = HERE / "index.html" if path == "/" else DATA / "map.json"
            if not f.exists():
                self.send_error(404, "map.json missing - run: python setup.py")
                return
            body = f.read_bytes()
            if path == "/":
                body = body.replace(b"__CONFIG__", json.dumps(client_config()).encode())
            self.send(body, TYPES[f.suffix])
        else:
            self.send_error(404)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    if not LOOKUP_DB.exists() or not (DATA / "map.json").exists():
        sys.exit("Missing data files. Run once:  python setup.py   (Mangler datafiler. Kjør: python setup.py)")
    ThreadingHTTPServer.allow_reuse_address = False  # on Windows two servers could otherwise share the port
    threading.Thread(target=radar.run, daemon=True).start()
    if CONFIG["military_feed"]:
        threading.Thread(target=radar.run_external, daemon=True).start()
    bind = str(CONFIG["bind"])
    print(f"Radar running on http://localhost:{PORT}  (bound to {bind}, receiver {DUMP1090})", flush=True)
    ThreadingHTTPServer((bind, PORT), Handler).serve_forever()
