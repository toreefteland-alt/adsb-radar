# Changelog / Endringslogg

## 2026-12-30: Antenna upgrade / Antenneoppgradering (no code changes / ingen kodeendringer)
- **EN:** The test receiver moved from a small magnet-mount helical antenna (about 160 km range) to an external 55 cm 1090 MHz roof antenna (GIZONT, N connector) with an N-male to SMA-male pigtail, optionally a FlightAware 1090 MHz filter. The RTL2832U stick now sits in a Raspberry Pi 4 (DietPi + readsb) in the attic, and the radar page on the PC reads from the Pi. Measured over 24 h: max 449 km (west), average 205 km all around (was about 160 km); about 39 messages/s instead of 2-12. The antenna still hangs in a west-facing attic window, so the east side is weak (about 90 km) until it goes on the roof. See "Antenna and hardware" in the README.
- **NO:** Testmottakeren er flyttet fra en liten magnetfot-helixantenne (ca. 160 km rekkevidde) til en ekstern 55 cm 1090 MHz takantenne (GIZONT, N-kontakt) med N hann til SMA hann pigtail, eventuelt et FlightAware 1090 MHz-filter. RTL2832U-pinnen sitter nå i en Raspberry Pi 4 (DietPi + readsb) på loftet, og radarsiden på PC-en leser fra Pi-en. Målt over 24 t: maks 449 km (vest), snitt 205 km hele sirkelen rundt (før ca. 160 km); ca. 39 meldinger/s mot 2-12 før. Antennen henger fortsatt i et vestvendt loftsvindu, så østsiden er svak (ca. 90 km) til den kommer på taket. Se «Antenne og maskinvare» i README.

## 2026-11-14
- Adjustable sweep speed and update rate / Justerbar sveipfart og oppdateringsfrekvens.

## 2026-11-13
- Pan with drag, zoom with scroll wheel, home button / Dra for å panorere, rullehjul for zoom, hjem-knapp.
- World map: whole-world coastline, azimuthal projection, zoom up to 10,000 km / Verdenskart, zoom til 10 000 km.
- Windows guide and one-click installer helper / Windows-guide og installasjonshjelp.
- Screenshot; fix web-service tag in aircraft list / Skjermbilde; rettet merke for nettjeneste i flylisten.
- Initial release / Første versjon.
