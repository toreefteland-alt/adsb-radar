# ADS-B Radar screen / Radarskjerm for ADS-B

**English** first, **norsk** lenger ned.

---

## English

![Screenshot of the radar screen](docs/screenshot.jpg)

A small, self-hosted radar screen for your own ADS-B receiver (RTL-SDR + dump1090 / readsb / dump1090-fa / tar1090).
It runs on your own PC, reads the aircraft list from your receiver and shows it on a classic radar scope.

### Features
- Radar scope with coastline, airports, sweep, trails and range rings, zoom from 25 km to the **whole world** (10,000 km, true distances); **drag to pan, scroll wheel to zoom** towards the pointer, and the ⌂ button to return to your antenna, plus a coverage polygon that grows as you collect data.
- Aircraft list with callsign, type, altitude, speed and distance; click an aircraft for details.
- **Photo, route (from/to) and details card** for the selected aircraft (photos: planespotters.net, routes: adsb.lol).
- Alerts (browser popup + sound) for emergency squawks, military aircraft, helicopters/ambulance, rare types and aircraft heading towards you.
- Statistics: aircraft today, record range, aircraft types, messages per second.
- **Speed button**: adjust the sweep rotation (3-40 rpm, default 12) and how often the page asks for data (0.5-4 per second, default 1) while it runs.
- Optional **airport view**: runways and 20 km extended approach lines for one airport of your choice, with a zoom button.
- Optional **military aircraft from the web** (adsb.lol) that your antenna cannot hear.
- Optional **Norwegian airport flight status** (Avinor: scheduled/new time, gate, belt).
- Optional buttons that open radio links (e.g. LiveATC) in a small window.
- English or Norwegian user interface.

### What you need
- An ADS-B receiver that exposes `aircraft.json` over HTTP, e.g. dump1090-fa, readsb or tar1090 (`http://<receiver>/data/aircraft.json`).
  If your receiver does not serve it, see "Serving the data from a Raspberry Pi" below.
- Python 3.8 or newer on the PC that runs the radar. No extra Python packages are needed.
- Internet access for the one-time setup (about 20 MB) and for photos, routes and the optional web services.

### Antenna and hardware (example setup)
The antenna matters far more than the software. This is the setup the radar is developed and tested with:

| Part | Before | Now (upgraded) |
|---|---|---|
| Receiver stick | FlightAware RTL2832U USB stick (SMA female) | same stick |
| Antenna | small magnet-mount helical kit antenna, outdoors | **external 1090 MHz roof antenna, 55 cm** (GIZONT, N female connector) |
| Cable / adapter | directly on the stick | **N male to SMA male pigtail** to the stick |
| Filter | none | optional FlightAware 1090 MHz filter (helps if strong mobile or TV signals are nearby) |
| Computer | Windows PC with dump1090 | **Raspberry Pi 4 (DietPi + readsb) in the attic**, close to the antenna; the radar page runs on a PC and reads from the Pi over the network |
| Range (last 24 h) | about 160 km | **max 449 km** (west, 260°); west/northwest 400-450 km, south 300-350 km, east about 90 km, northeast 55-75 km; **average 205 km** all around |
| Traffic | 2-12 messages/s, 1-4 aircraft | about 39 messages/s, 25 aircraft in 15 minutes |

Measured 2026-12-30 from the receiver's range outline. The new antenna currently hangs in a west-facing attic window, which explains the weak east side; mounting it on the roof should even this out.

Tips:
- Mount the antenna as high and free as possible, vertical, with a clear view to the horizon. Height beats almost everything else.
- Keep the coax cable short (put the Pi and stick near the antenna, as above) and use a proper 50 ohm cable; at 1090 MHz a long thin cable loses much of the signal.
- Check the connector types before you order: most outdoor antennas have an **N** connector, most RTL-SDR sticks **SMA**.
- After changing the antenna, try the receiver gain again (e.g. readsb `--gain`), and watch *record range* and the coverage polygon in the radar to compare.
- See [CHANGELOG.md](CHANGELOG.md) for when the setup changed.

### Quick start
**On Windows? See the step-by-step [Windows guide](WINDOWS.md)** (USB driver, receiver program, one-click installer `install-windows.bat`).

1. Copy `config.example.json` to `config.json` and edit it (see the table below). At minimum set `receiver_url`.
2. Run the one-time setup, which downloads the map, an aircraft registry and (optionally) your airport's runways:
   ```
   python setup.py
   ```
3. Start the radar and open <http://localhost:8090>:
   ```
   python server.py        (or double-click start.bat on Windows, ./start.sh on Linux/macOS)
   ```

### config.json
| Key | Meaning | Default |
|---|---|---|
| `language` | `"en"` or `"no"` | `"en"` |
| `receiver_url` | Base URL of your receiver, without a trailing slash. The radar reads `<url>/data/aircraft.json` and `<url>/data/receiver.json`. | `http://localhost:8080` |
| `home` | `[lat, lon]` of your antenna. `null` = use the position the receiver reports. | `null` |
| `port` | Port of the radar page | `8090` |
| `bind` | Address to listen on. `127.0.0.1` = only this PC. Use `0.0.0.0` to open it to your whole network (no login!). | `127.0.0.1` |
| `airport` | ICAO code (e.g. `"ENZV"`) for the runway/approach view and zoom button, or `null` | `null` |
| `avinor` | `true` shows Avinor flight status for Norwegian airports | `false` |
| `military_feed` | `true` shows military aircraft from adsb.lol | `true` |
| `external_max_km` | How far away military aircraft from the web feed are shown. Use e.g. `20000` for the whole world (zoom out to 10000 km). | `450` |
| `atc_links` | List of `{"label": "...", "url": "..."}` buttons that open a link in a small window | `[]` |

You can also set the receiver with the environment variable `DUMP1090_URL`. After changing `airport` or `home`, run `python setup.py` again.

### Serving the data from a Raspberry Pi
If your receiver software has no web server, this serves the JSON files read-only on port 8080 (anyone on your network can read them):
```
sudo mkdir -p /srv/adsb && sudo ln -sfn /run/readsb /srv/adsb/data      # use /run/dump1090-fa for dump1090-fa
python3 -m http.server 8080 --directory /srv/adsb --bind 0.0.0.0        # or make it a systemd service
```
Then set `"receiver_url": "http://<pi-address>:8080"`.

### Privacy and safety
- Your antenna position is only used on your PC. Nothing is uploaded. The photo and route lookups send only the aircraft's ICAO code or callsign; the military feed downloads the whole world list and filters it locally.
- Do not expose the radar to the internet: it shows roughly where you live. `bind` defaults to this PC only.
- This is a hobby tool. **Never use it for navigation or anything safety-critical.** Routes are airline schedules and may not match the actual flight.
- Listening to aircraft radio may be regulated where you live. The radio buttons only open links to third-party sites.

### Data sources (downloaded or queried at run time, not included)
- [Natural Earth](https://www.naturalearthdata.com/) coastline (public domain), [OurAirports](https://ourairports.com/data/) airports and runways (public domain).
- [tar1090-db](https://github.com/wiedehopf/tar1090-db) aircraft registry.
- [adsb.lol](https://adsb.lol/) routes and military feed, [planespotters.net](https://www.planespotters.net/) photos (photos belong to their photographers and are linked back), [Avinor](https://avinor.no/) flight data.
Please check the terms of each service before sharing or using the tool commercially. Be kind to these free services (the tool caches and rate-limits its requests).

### Troubleshooting
- **Black screen / "No contact with the receiver":** check `receiver_url` in a browser: `<url>/data/aircraft.json` must show JSON. Check the radar server is running.
- **"Missing data files":** run `python setup.py`.
- **Photos/routes missing:** needs internet; not all aircraft have a photo or route.

### License
MIT (see `LICENSE`). Data and services above have their own licenses.

---

## Norsk

En liten radarskjerm du kjører selv, for din egen ADS-B-mottaker (RTL-SDR + dump1090 / readsb / dump1090-fa / tar1090).
Den kjører på din egen PC, henter flylisten fra mottakeren og viser den på en klassisk radarskjerm.

### Funksjoner
- Radar med kystlinje, flyplasser, sveip, spor og avstandsringer, zoom fra 25 km til **hele verden** (10 000 km, riktige avstander); **dra for å panorere, rullehjul for å zoome** mot musepekeren, og ⌂-knappen for å gå tilbake til antennen, pluss en dekningsflate som vokser etter hvert som du samler data.
- Flyliste med kallesignal, type, høyde, fart og avstand. Klikk på et fly for detaljer.
- **Kort med bilde, rute (fra/til) og detaljer** for valgt fly (bilder fra planespotters.net, ruter fra adsb.lol).
- Varsler (popup og lyd) for nødkoder, militærfly, helikopter/ambulanse, sjeldne typer og fly som er på vei mot deg.
- Statistikk: fly i dag, rekordrekkevidde, flytyper og meldinger per sekund.
- **Fart-knapp**: juster sveipets hastighet (3-40 omdr./min, standard 12) og hvor ofte siden henter data (0,5-4 ganger i sekundet, standard 1) mens den kjører.
- Valgfritt **flyplassvisning**: rullebaner og 20 km forlengede innflygingslinjer for en flyplass du velger, med zoomknapp.
- Valgfritt **militærfly fra nettet** (adsb.lol) som antennen din ikke hører.
- Valgfritt **flystatus for norske flyplasser** (Avinor: planlagt/ny tid, gate, bagasjebånd).
- Valgfrie knapper som åpner radiolenker (for eksempel LiveATC) i et lite vindu.
- Brukergrensesnitt på norsk eller engelsk.

### Dette trenger du
- En ADS-B-mottaker som deler `aircraft.json` over HTTP, for eksempel dump1090-fa, readsb eller tar1090 (`http://<mottaker>/data/aircraft.json`).
  Deler ikke mottakeren den, se «Dele data fra en Raspberry Pi» under.
- Python 3.8 eller nyere på PC-en som kjører radaren. Ingen ekstra Python-pakker trengs.
- Internett til engangsoppsettet (ca. 20 MB) og til bilder, ruter og de valgfrie nettjenestene.

### Antenne og maskinvare (eksempeloppsett)
Antennen betyr mye mer enn programvaren. Dette er oppsettet radaren utvikles og testes med:

| Del | Før | Nå (oppgradert) |
|---|---|---|
| Mottakerpinne | FlightAware RTL2832U USB-pinne (SMA hunn) | samme pinne |
| Antenne | liten magnetfot-helixantenne fra sett, utendørs | **ekstern 1090 MHz takantenne, 55 cm** (GIZONT, N hunn-kontakt) |
| Kabel / overgang | rett på pinnen | **N hann til SMA hann pigtail** til pinnen |
| Filter | ingen | valgfritt FlightAware 1090 MHz-filter (hjelper hvis sterke mobil- eller TV-signaler er i nærheten) |
| Datamaskin | Windows-PC med dump1090 | **Raspberry Pi 4 (DietPi + readsb) på loftet**, nær antennen; radarsiden kjører på en PC og leser fra Pi-en over nettverket |
| Rekkevidde (siste 24 t) | ca. 160 km | **maks 449 km** (vest, 260°); vest/nordvest 400-450 km, sør 300-350 km, øst ca. 90 km, nordøst 55-75 km; **snitt 205 km** hele sirkelen rundt |
| Trafikk | 2-12 meldinger/s, 1-4 fly | ca. 39 meldinger/s, 25 fly på 15 minutter |

Målt 2026-12-30 fra mottakerens rekkeviddeomriss. Den nye antennen henger foreløpig i et vestvendt loftsvindu, og det forklarer den svake østsiden; takmontering bør jevne dette ut.

Tips:
- Monter antennen så høyt og fritt som mulig, loddrett, med fri sikt mot horisonten. Høyde slår nesten alt annet.
- Hold koaksialkabelen kort (sett Pi og pinne nær antennen, som over) og bruk ordentlig 50 ohm-kabel; ved 1090 MHz mister en lang, tynn kabel mye av signalet.
- Sjekk kontakttypene før du bestiller: de fleste utendørsantenner har **N**-kontakt, de fleste RTL-SDR-pinner **SMA**.
- Prøv forsterkningen (gain) på nytt etter antennebytte (f.eks. readsb `--gain`), og følg med på *rekordrekkevidde* og dekningsflaten i radaren for å sammenligne.
- Se [CHANGELOG.md](CHANGELOG.md) for når oppsettet ble endret.

### Kom i gang
**Bruker du Windows? Se [Windows-guiden](WINDOWS.md)** (USB-driver, mottakerprogram og installasjonshjelpen `install-windows.bat`).

1. Kopier `config.example.json` til `config.json` og rediger den (se tabellen under). Sett som et minimum `receiver_url`, og `"language": "no"` for norsk.
2. Kjør engangsoppsettet. Det laster ned kart, flyregister og (valgfritt) rullebanene til flyplassen din:
   ```
   python setup.py
   ```
3. Start radaren og åpne <http://localhost:8090>:
   ```
   python server.py        (eller dobbeltklikk start.bat på Windows, ./start.sh på Linux/macOS)
   ```

### config.json
| Nøkkel | Betydning | Standard |
|---|---|---|
| `language` | `"no"` eller `"en"` | `"en"` |
| `receiver_url` | Grunnadresse til mottakeren, uten skråstrek på slutten. Radaren leser `<url>/data/aircraft.json` og `<url>/data/receiver.json`. | `http://localhost:8080` |
| `home` | `[breddegrad, lengdegrad]` for antennen. `null` = bruk posisjonen mottakeren oppgir. | `null` |
| `port` | Port for radarsiden | `8090` |
| `bind` | Adressen den lytter på. `127.0.0.1` = bare denne PC-en. `0.0.0.0` åpner for hele nettverket (uten innlogging!). | `127.0.0.1` |
| `airport` | ICAO-kode (f.eks. `"ENZV"`) for rullebane- og innflygingsvisning og zoomknapp, eller `null` | `null` |
| `avinor` | `true` viser Avinors flystatus for norske flyplasser | `false` |
| `military_feed` | `true` viser militærfly fra adsb.lol | `true` |
| `external_max_km` | Hvor langt unna militærfly fra nettlisten vises. Bruk f.eks. `20000` for hele verden (zoom ut til 10000 km). | `450` |
| `atc_links` | Liste med knapper `{"label": "...", "url": "..."}` som åpner en lenke i et lite vindu | `[]` |

Du kan også sette mottakeren med miljøvariabelen `DUMP1090_URL`. Kjør `python setup.py` på nytt etter at du har endret `airport` eller `home`.

### Dele data fra en Raspberry Pi
Har ikke mottakerprogrammet din en webserver, deler dette JSON-filene skrivebeskyttet på port 8080 (alle på nettverket ditt kan lese dem):
```
sudo mkdir -p /srv/adsb && sudo ln -sfn /run/readsb /srv/adsb/data      # bruk /run/dump1090-fa for dump1090-fa
python3 -m http.server 8080 --directory /srv/adsb --bind 0.0.0.0        # eller gjør det om til en systemd-tjeneste
```
Sett deretter `"receiver_url": "http://<pi-adresse>:8080"`.

### Personvern og sikkerhet
- Antenneposisjonen brukes bare på din PC. Ingenting lastes opp. Bilde- og ruteoppslag sender bare flyets ICAO-kode eller kallesignal. Militærlisten lastes ned for hele verden og filtreres lokalt.
- Ikke åpne radaren mot internett: den viser omtrent hvor du bor. `bind` er som standard bare denne PC-en.
- Dette er et hobbyverktøy. **Bruk det aldri til navigasjon eller noe sikkerhetskritisk.** Rutene er flyselskapenes rutetabeller og stemmer ikke alltid med flyet du ser.
- Det kan finnes regler for å lytte til flyradio der du bor. Radioknappene åpner bare lenker til tredjepartssider.

### Datakilder (lastes ned eller spørres underveis, ikke med i pakken)
- [Natural Earth](https://www.naturalearthdata.com/) kystlinje (offentlig eiendom), [OurAirports](https://ourairports.com/data/) flyplasser og rullebaner (offentlig eiendom).
- [tar1090-db](https://github.com/wiedehopf/tar1090-db) flyregister.
- [adsb.lol](https://adsb.lol/) ruter og militærliste, [planespotters.net](https://www.planespotters.net/) bilder (bildene tilhører fotografene og lenkes tilbake), [Avinor](https://avinor.no/) flydata.
Sjekk vilkårene til hver tjeneste før du deler eller bruker verktøyet kommersielt. Vær snill mot disse gratistjenestene (verktøyet bruker mellomlager og sparer på forespørslene).

### Feilsøking
- **Svart skjerm / «Ingen kontakt med mottakeren»:** sjekk `receiver_url` i en nettleser: `<url>/data/aircraft.json` må vise JSON. Sjekk at radarserveren kjører.
- **«Missing data files»:** kjør `python setup.py`.
- **Bilder/ruter mangler:** krever internett, og ikke alle fly har bilde eller rute.

### Lisens
MIT (se `LICENSE`). Dataene og tjenestene over har egne lisenser.
