# TALO kódy (YIT)

Premenuje typy prvkov podľa EIR YIT (kap. 6.4, Príloha A – TALO 2000). Parametre LOIN (1_Kategoria, IFC, Type Mark a ďalšie) rieši samostatné tlačidlo **LOIN**.

## Postup

1. **Výber konštrukcie** – zvoľ kategóriu a vyber jeden alebo viac typov (Ctrl / Shift). Prvky môžeš vybrať aj priamo v modeli tlačidlom **Vybrať prvky v modeli…**.
2. **TALO kód** – vyber kód. Pri voľbe „(všetky kategórie)“ sa zobrazia všetky kódy.
3. **Kontrola premenovania** – klikni na **Pripraviť náhľad**, skontroluj nové názvy (dvojklikom ich upravíš, klávesom Delete riadok zmažeš).
4. Klikni na **Zapísať do modelu**.

Zápis je jedna transakcia, vrátiš ho jedným **Ctrl+Z**.

## Čo sa zapíše do typu

- Názov typu v tvare `{kód}_{popis}`.
- Parametre `1_Kod_prvku` a Assembly Code (a `1_TALO_kod`, ak v projekte existuje).

## Premenúva sa vždy celý typ

- Ak vyberieš v modeli len časť prvkov typu, riadok v náhľade je **oranžový** – premenuje sa celý typ, aj prvky, ktoré si nevybral.
- Ak majú mať niektoré prvky iný kód, najprv im v Revite duplikuj typ a až potom ho pomenuj.

## Tabuľka pravidiel

Pravidlá sa čítajú z tabuľky `data/YIT_EIR_TALO_mapovanie_AA.xlsx` (hárok Mapovanie). Pri zmene pravidiel sa upravuje tabuľka, nie kód.
