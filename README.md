# Desk Companion

A full-screen desk display for an old Huawei P20 Lite (landscape, notch on the left), shown in Fully Kiosk Browser.

- Screen 1: digital clock with current Zaandam weather; on the right, one weather widget at a time, the next HVC trash pickup, and a rotating message. Tap the clock for a focus timer.
- Screen 2 (swipe): month calendar with HVC pickup days, plus the weather widgets one at a time.
- Trash pickups come from the CalendarioHVC repo's bins.ics feed.
- Rain for the next 2 hours: Buienradar (falls back to Open-Meteo 15-minute data). Forecasts: Open-Meteo.
- The page checks `version.json` every 10 minutes and reloads itself when a new version is published.

Live at https://the-tiagomapereira.github.io/desk-companion/

## Character screens (5 and 6)
Screen 5 shows one card per character (level, XP with rested XP, location, gold, mail), screen 6 an overview of all
characters. They read `data/chars.json`, built from the addon Marisco's Character Snapshot
(`MariscosCharSnapshot.lua`) plus the item value scanner's auction list:

    python3 tools/export_chars.py <MariscosCharSnapshot.lua> data/chars.json [MariscosItemValueScanner.lua]

## Auction House screens (3 and 4)
Screens 3 (Auction House) and 4 (Your gold) read `data/ah.json`, built from the World of Warcraft addon
Marisco's Item Value Scanner (its SavedVariables file `MariscosItemValueScanner.lua`, written when you log out or `/reload`):

    python3 tools/export_ah.py <path to MariscosItemValueScanner.lua> data/ah.json

No character names are exported, only item names, prices and totals. The sync is done on request.
