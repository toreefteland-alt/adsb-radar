# Windows guide / Windows-guide

**English** first, **norsk** below.

---

## English

This guide takes you from nothing to a working radar on one Windows PC: RTL-SDR stick + receiver program + this radar screen.
Time: about 20 minutes. You need an RTL-SDR USB stick (e.g. RTL-SDR Blog V3/V4 or a FlightAware Pro Stick) and an ADS-B antenna (1090 MHz).

### Step 1: Install the USB driver (Zadig)
Windows will not let programs talk to the stick until it uses the WinUSB driver.
1. Plug in the stick.
2. Download [Zadig](https://zadig.akeo.ie/) and run it.
3. Menu **Options → List All Devices**.
4. Pick **Bulk-In, Interface (Interface 0)** (the name may also be "RTL2838UHIDIR"). If there are two entries, use the one with *Interface 0*.
5. Make sure the driver box shows **WinUSB**, then click **Replace Driver**. Wait until it says it succeeded.

### Step 2: Install a receiver program (Dump1090 for Windows)
1. Download the latest **Dump1090-for-Windows-…-x64.zip** from the [releases page](https://github.com/gvanem/Dump1090/releases) and unzip it, for example to `C:\adsb\dump1090`.
2. Open a command prompt in that folder and run:
   ```
   dump1090.exe --net --interactive
   ```
   You should see a table of aircraft after a minute (if your antenna has a view of the sky). Leave this window open: it is your receiver.
3. Check in a browser: <http://localhost:8080/data/aircraft.json> should show text starting with `{ "now": ...`.
   If your build of the receiver has no `/data/aircraft.json`, look in its `dump1090.cfg` for the web-server settings, or use readsb/tar1090 on a Raspberry Pi instead.

### Step 3: Install the radar
1. Install **Python 3.8 or newer** from [python.org](https://www.python.org/downloads/) and tick **Add Python to PATH**. (Or run `winget install Python.Python.3.12` in a command prompt.)
2. On the GitHub page of this project click **Code → Download ZIP**, and unzip it, for example to `C:\adsb\radar`.
3. Double-click **`install-windows.bat`** in that folder. It asks for language and receiver address (press Enter for `http://localhost:8080`), downloads the map and aircraft data (about 20 MB, once), and puts an **ADS-B Radar** shortcut on your desktop.
4. Double-click the **ADS-B Radar** shortcut. The radar opens at <http://localhost:8090>.

Every time you want to use it: start `dump1090.exe --net --interactive` first, then the radar shortcut.

### Change settings
Edit `config.json` in the radar folder with Notepad (see README.md for all options), e.g. `"airport": "ENZV"` for runways at your local airport. After changing `airport` or `home`, run `python setup.py` again. Restart the radar to apply changes.

### If something does not work
| Problem | Try |
|---|---|
| Receiver shows no aircraft | Antenna connected and placed high, ideally in a window or outdoors. Wait a few minutes. Run `rtl_test` if available to check the stick. |
| "usb_claim_interface error" / no device | Step 1 again (Zadig, WinUSB). Don't leave another SDR program running. |
| Radar page is black / "No contact with the receiver" | Is `dump1090.exe` running? Does <http://localhost:8080/data/aircraft.json> work? Is `receiver_url` in `config.json` right? |
| `install-windows.bat` says Python not found | Reinstall Python and tick **Add Python to PATH**, then open a new window. |
| Windows SmartScreen warns about a program | You run programs from the internet at your own risk; download only from the official pages linked here. |

---

## Norsk

Denne guiden tar deg fra ingenting til en fungerende radar på én Windows-PC: RTL-SDR-pinne + mottakerprogram + denne radarskjermen.
Tid: omtrent 20 minutter. Du trenger en RTL-SDR USB-pinne (f.eks. RTL-SDR Blog V3/V4 eller en FlightAware Pro Stick) og en ADS-B-antenne (1090 MHz).

### Steg 1: Installer USB-driveren (Zadig)
Windows lar ikke programmer snakke med pinnen før den bruker WinUSB-driveren.
1. Sett i pinnen.
2. Last ned [Zadig](https://zadig.akeo.ie/) og kjør den.
3. Meny **Options → List All Devices**.
4. Velg **Bulk-In, Interface (Interface 0)** (navnet kan også være «RTL2838UHIDIR»). Er det to oppføringer, bruk den med *Interface 0*.
5. Sjekk at driverfeltet viser **WinUSB**, og trykk **Replace Driver**. Vent til den sier at det gikk bra.

### Steg 2: Installer et mottakerprogram (Dump1090 for Windows)
1. Last ned nyeste **Dump1090-for-Windows-…-x64.zip** fra [utgivelsessiden](https://github.com/gvanem/Dump1090/releases) og pakk den ut, for eksempel til `C:\adsb\dump1090`.
2. Åpne en ledetekst i mappen og kjør:
   ```
   dump1090.exe --net --interactive
   ```
   Etter et minutt bør du se en tabell med fly (hvis antennen ser himmelen). La vinduet stå åpent: det er mottakeren din.
3. Sjekk i en nettleser: <http://localhost:8080/data/aircraft.json> skal vise tekst som begynner med `{ "now": ...`.
   Har din versjon ikke `/data/aircraft.json`, se webserver-innstillingene i `dump1090.cfg`, eller bruk readsb/tar1090 på en Raspberry Pi i stedet.

### Steg 3: Installer radaren
1. Installer **Python 3.8 eller nyere** fra [python.org](https://www.python.org/downloads/) og kryss av for **Add Python to PATH**. (Eller kjør `winget install Python.Python.3.12` i en ledetekst.)
2. Klikk **Code → Download ZIP** på GitHub-siden til dette prosjektet, og pakk ut, for eksempel til `C:\adsb\radar`.
3. Dobbeltklikk **`install-windows.bat`** i mappen. Den spør om språk og mottakeradresse (trykk Enter for `http://localhost:8080`), laster ned kart og flydata (ca. 20 MB, én gang) og legger en **ADS-B Radar**-snarvei på skrivebordet.
4. Dobbeltklikk snarveien **ADS-B Radar**. Radaren åpner på <http://localhost:8090>.

Hver gang du vil bruke den: start `dump1090.exe --net --interactive` først, deretter radarsnarveien.

### Endre innstillinger
Rediger `config.json` i radarmappen med Notisblokk (alle valg står i README.md), for eksempel `"airport": "ENZV"` for rullebaner på din lokale flyplass. Kjør `python setup.py` på nytt etter at du har endret `airport` eller `home`. Start radaren på nytt for at endringene skal virke.

### Hvis noe ikke virker
| Problem | Prøv |
|---|---|
| Mottakeren viser ingen fly | Antennen er tilkoblet og står høyt, helst i vindu eller utendørs. Vent noen minutter. Kjør `rtl_test` hvis du har den, for å sjekke pinnen. |
| «usb_claim_interface error» / ingen enhet | Gjør steg 1 på nytt (Zadig, WinUSB). La ikke et annet SDR-program stå åpent. |
| Radarsiden er svart / «Ingen kontakt med mottakeren» | Kjører `dump1090.exe`? Virker <http://localhost:8080/data/aircraft.json>? Er `receiver_url` i `config.json` riktig? |
| `install-windows.bat` sier at Python ikke finnes | Installer Python på nytt og kryss av for **Add Python to PATH**, åpne så et nytt vindu. |
| Windows SmartScreen advarer mot et program | Du kjører programmer fra internett på eget ansvar. Last bare ned fra de offisielle sidene det er lenket til her. |
