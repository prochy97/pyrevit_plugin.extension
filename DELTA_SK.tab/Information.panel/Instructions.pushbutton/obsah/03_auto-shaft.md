# Auto-shaft

Osadí obdĺžnikové a kruhové otvory do stien v miestach, kde nimi prechádzajú potrubia, VZT, káblové žľaby a chráničky z linkov profesií, a udržiava ich aktuálne pri zmenách linkov. Pracuje **len v aktívnom pohľade**.

## Postup

1. Otvor 3D pohľad, **section boxom** vymedz riešenú oblasť a zapni linky profesií.
2. Spusti **Auto-shaft** a nastav okno:
  - **1. Tvar a rodina otvoru** – *Obdĺžnikové* (všetky otvory obdĺžnikové) alebo *Podľa tvaru prvku* (kruhové prvky dostanú kruhový otvor). Predvolené rodiny `DGSK_otvor_stena_obdlznik` a `DGSK_otvor_stena_kruh`.
  - **2. Výber konštrukcií** – typy stien, do ktorých sa majú robiť otvory. Typy s „RCO“ v názve sú predoznačené, výber sa dá upraviť.
  - **3. Linky profesií** – kategórie Pipes, Ducts, Cable Trays a Conduits vrátane tvaroviek, armatúr a príslušenstva (napr. požiarne klapky). Po rozbalení môžeš vypnúť jednotlivé linky (napr. Pipes zo SHZ).
  - **4. Odsadenie otvoru** – jednotné alebo podľa kategórie a od akého DN sa majú robiť otvory pre potrubia.
  - **5. Dodatočné informácie** – medzera, pri ktorej sa otvory spoja, a rozmer, od ktorého sa otvor označí na posúdenie statikom.
  - **6. Typ akcie** – osadiť nové otvory, skontrolovať existujúce, upraviť ich a zmazať nepotrebné.
3. Klikni na **Štart**. Plugin všetko vypočíta a zobrazí súhrn, do modelu zatiaľ nič nezapíše.
4. Vyber **Vykonať**, **Len report** (model sa nezmení) alebo **Zrušiť**.
5. Pozri report v okne pyRevit.

Okno si pamätá posledné nastavenia. Celú operáciu vrátiš jedným **Ctrl+Z**.

## Ako sa počíta otvor

- Odsadenie sa meria od **vonkajšieho povrchu prvku vrátane izolácie**.
- Rozmer otvoru = vonkajší rozmer prvku v stene + 2 × odsadenie, **zaokrúhlené nahor na 10 mm**.
- Zarátajú sa aj kolená, odbočky a izolácia.
- Potrubia a chráničky menšie ako nastavené DN sa neosádzajú. Rozhoduje svetlosť potrubia bez izolácie.
- **Kruhový otvor** (režim *Podľa tvaru prvku*) dostane samostatné potrubie, chránička alebo kruhové VZT, ak prechádza stenou kolmo (odklon do 5°). Priemer = vonkajší priemer vrátane izolácie + 2 × odsadenie, zaokrúhlený nahor na 10 mm.
- **Vždy obdĺžnikové** sú spojené otvory (aj z viacerých kruhových potrubí), tvarovky, armatúry a príslušenstvo (napr. požiarne klapky), káblové žľaby, hranaté a oválne VZT a šikmé prechody.
- **Šikmý prechod** dostane väčší otvor, ktorý pokryje celý pretiahnutý prienik. Prechody s odklonom nad 5° sú v reporte označené na kontrolu.
- Prvky vedené **pozdĺž v stene** sa neosádzajú, v reporte sú na ručné riešenie.

## Spájanie a veľké otvory

- Otvory, medzi ktorými by ostalo menej steny ako nastavená medzera (predvolene 100 mm), sa spoja do jedného.
- Otvory väčšie ako nastavený rozmer (predvolene 500 mm na šírku alebo výšku) sa osadia, ale v súhrne a reporte sú označené **⚠ posúdiť** pre statika.

## Kontrola existujúcich otvorov

Pri zapnutej kontrole plugin porovná otvory na stenách v aktívnom pohľade s aktuálnym stavom linkov. Pred kontrolou **načítaj všetky linky profesií**.

- **V poriadku** – nič sa nemení.
- **Posunutý alebo zmenený rozmer** – otvor sa upraví (aj po zmene odsadenia). Platí to aj pre otvor, ktorý si ručne posunul alebo zmenil – ak ho chceš zachovať, **zamkni ho** (pozri nižšie).
- **Zmena tvaru** – otvor sa prehodí na tvar podľa zvoleného režimu (v režime *Obdĺžnikové* sa kruhové otvory zmenia na obdĺžnikové). Pôvodný otvor sa zmaže a osadí sa nový.
- **Spojenie** – blízke otvory sa zlúčia: jeden sa zväčší, ostatné sa zmažú.
- **Rozdelenie** – ak sa potrubia spojeného otvoru od seba vzdialia, pôvodný otvor sa upraví a pre ostatné pribudne nový.
- **Bez kolízie alebo prvok zmazaný** – otvor sa zmaže, ak je zapnuté mazanie. Rovnako sa zmaže otvor, ktorého prvky už prechádzajú zamknutým otvorom.
- **Neoverený** – link nie je načítaný. Otvor si zachová rozmer a nikdy sa nezmaže.

## Zamknuté otvory (úpravy podľa statika)

Otvor, ktorý má ostať presne tak, ako je (napr. posunutý alebo zmenšený podľa statika), **zamkni**: v Properties zaškrtni `Zamknuty_otvor`.

- Zamknutý otvor plugin **neposunie, nezmení rozmer ani tvar, nezmaže a nič doň nezapíše**.
- Prvok, ktorý prechádza celý zamknutým otvorom (vrátane odsadenia), sa považuje za vyriešený – nový otvor sa preň neosadí.
- Prvok, ktorý do zamknutého otvoru zasahuje, ale trčí z neho, sa **neosadí** a je v reporte s presahom v mm na ručné riešenie.
- Zamknutý otvor sa **nespája** s inými otvormi. Otvor bližšie ako nastavená medzera je v reporte na posúdenie.
- Ak zamknutým otvorom neprechádza žiadny prvok, ostane a je v reporte.
- **Ručne osadený otvor** (rodina otvoru vložená ručne, prázdne `ID_otvor`) plugin pri ďalšom behu **automaticky zamkne**.
- Otvory zo staršej verzie so značkou `RUCNY:` v `ID_otvor` sa automaticky zamknú a značka sa odstráni.
- **Odomknutie** (odškrtnutie `Zamknuty_otvor`) vráti otvor pod správu pluginu – pri ďalšom behu ho posunie a upraví podľa prvkov, ktoré ním prechádzajú.

Postup pri úprave podľa statika: uprav otvor (posuň, zmeň rozmer alebo osaď nový a pôvodný zmaž) → zaškrtni `Zamknuty_otvor` → pri ďalšom behu najprv **Len report** a skontroluj sekciu *Zamknuté otvory*. Ak potrubie v linku ešte nie je prerobené podľa statika, plugin ho bude hlásiť ako presahujúce.

## Zdieľaný model

Otvory a steny obsadené iným používateľom sa vynechajú, ostatné sa zapíšu. Vynechané sú v reporte.

## Rodiny otvorov

Obe rodiny: Generic Model, **wall based**, void zamknutý na obe líca steny, inštančné parametre `ID_otvor` (text) a `Zamknuty_otvor` (Yes/No).

- **`DGSK_otvor_stena_obdlznik`** – otvor vycentrovaný na stred, **spodná hrana na Ref. Level**, inštančné parametre `Sirka_otvoru` a `Vyska_otvoru` (dĺžka).
- **`DGSK_otvor_stena_kruh`** – stred kružnice zamknutý na os a **Ref. Level** (Elevation = os otvoru), inštančný parameter `2_Priemer` (dĺžka).
- Parameter `ID_otvor` **ručne neprepisuj** – plugin si v ňom pamätá, ku ktorým prvkom otvor patrí.
- Ak rodina nemá `Zamknuty_otvor`, plugin pracuje ďalej, ale otvory nezamkne a upozorní na to v reporte.

## Obmedzenia

- Len rovné steny. Oblúkové steny sa preskočia.
- Do stien v nalinkovaných modeloch sa otvory osadiť nedajú.
- Ak otvory zmažeš, plugin ich pri ďalšom behu osadí nanovo podľa pravidiel. Ručné úpravy sa tým stratia – otvor, ktorý chceš zachovať, zamkni.

## Log používania

Každé spustenie sa zapíše do logu (dátum, projekt, verzia Revitu, trvanie, výsledok, počty otvorov, prípadná chyba). Meno používateľa ani počítača sa nezapisuje. Log slúži na údržbu a vylepšovanie pluginu.
