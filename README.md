# DELTA_SK – pyRevit Extension 🛠️

Custom **pyRevit** extension with automation tools for Autodesk Revit. Tools appear in Revit under the **DELTA_SK** tab.

*Slovenská verzia nižšie.*

## Contents

| Panel | Tool | Purpose |
|---|---|---|
| Architecture | **AutoJoin** | Automatic Join Geometry of overlapping and touching structures in the active view or selection, with cut priority by category |
| Architecture | **Auto-shaft** | Automatic rectangular and round openings in selected wall types at clashes with linked MEP models, merging of nearby openings, check and update of existing ones |
| YIT | **TALO kódy** | Naming of element types per YIT EIR (TALO 2000 codes) |
| Information | **Návod** | User guide for all tools, one tab per tool (in Slovak) |

---

## AutoJoin

Automatically joins (Join Geometry) structures that **overlap or touch by a face** (e.g. a wall standing on a slab) and sets the cut order by category priority. Works in the **active view**, or only with **selected elements**. Never the whole model at once.

### How to use
1. Nothing selected = the whole active view is processed. Selected elements = only these are processed (joined only with each other).
2. Run **AutoJoin**. One window opens:
   1. **Structures** – a tree of categories with element types and counts. Everything is checked by default; uncheck the types that should not be joined (e.g. floor finishes). Unchecked types are remembered for the next run.
   2. **Cut priority** – list of categories, a category higher in the list cuts the one below. Change the order with ▲▼, **Default** restores the original order.
3. Click **Start**. Everything is computed first, nothing is written yet.
4. A summary appears (new joins, order fixes, skipped elements). Choose **Execute**, **Report only** (model is not changed, the report lists planned joins and which element cuts) or **Cancel**.
5. Check the report in the pyRevit output window. Clicking an element ID zooms to it in the model.

The window remembers the last settings. The whole operation is undone with a single **Ctrl+Z**.

### Join priority
* Default order: **Structural Foundation > Structural Columns > Structural Framing > Floors > Walls > Roofs > Stairs > Columns > Ceilings > Toposolid**. Terrain is last, so everything cuts it.
* The category order applies to all elements, structural or not.
* **Within the same category** a structural element cuts a non-structural one (e.g. a load-bearing wall cuts a lining wall). Structural = Walls/Floors with the *Structural* checkbox enabled. Otherwise the order is left to Revit.
* **Existing joins** are always checked and their order is fixed according to the priority.

### Rules
* Joined are elements whose volumes overlap **or touch by a face** (tolerance 1 mm, in any direction, including skewed walls). If Revit reports that a pair does not intersect, its join is rolled back and the pair is listed in the report for checking.
* **Wall–wall pairs are joined** (e.g. a lining wall on a load-bearing wall), except walls already connected at their ends by a Revit wall join.
* Always skipped: curtain walls, demolished elements, elements in groups, elements in design options, elements owned by another user (workshared).
* **Toposolid–toposolid pairs are not joined** (e.g. subdivisions of the terrain).
* A failed pair does not stop the run. It is skipped and listed in the report with the reason.
* Revit warnings raised during the run are suppressed but listed in the report.

### Supported categories
Walls, Floors, Ceilings, Stairs, Columns, Structural Columns, Structural Foundation, Structural Framing, Roofs, Toposolid (Revit 2024+ only).

### Limitations
* **Groups:** Revit does not allow joining a group member with an element outside the group. Joins between members of the same group must be done manually in **Edit Group** (applies to all instances).
* **Stairs** usually do not support Join Geometry and will appear in the report as failed.
* Touch detection makes the analysis slower than overlap only. In large 3D views with thousands of elements, limit the extent with a section box or a selection. This applies especially to views with terrain (a toposolid covers the whole site).
* Requires **Revit 2023 or newer**. Revit 2023 has no toposolid, and the old Topography surface cannot be joined.

## Auto-shaft

Finds clashes between **selected wall types** in the host model and elements in **linked MEP models**, and places rectangular or round openings around them with a defined clearance. Works in the **active view only**. The easiest way to limit the area is a 3D view with a section box.
Status: **v4 (round openings), in testing**.

### How to use
1. Open a 3D view (or plan / section), set the section box and switch on the MEP links.
2. Run **Auto-shaft**. One window opens with all settings:
   1. **Opening shape and family** – *Rectangular* (all openings rectangular) or *By element shape* (round elements get a round opening). Default families `DGSK_otvor_stena_obdlznik` and `DGSK_otvor_stena_kruh`; the round family can only be chosen in the second mode.
   2. **Wall types** – types in the active view that get openings. Types matching the name filter (default `RCO`) are pre-selected. More terms are separated by `;`.
   3. **MEP links** – a tree by Revit category (Pipes, Ducts, Cable Trays, Conduits), each including its fittings (elbows, tees), accessories and insulation. Expanding a category shows only the links that contain it in the active view. Each link can be switched on or off per category (e.g. Pipes from the sprinkler model off).
   4. **Clearance** – uniform, or per category. Pipes and conduits smaller than the set DN are skipped.
   5. **Additional settings** – openings that leave less wall between them than the set distance are merged (default 100 mm); openings larger than the set size (default 500 mm width or height) are marked for structural review. Both values can be changed.
   6. **Action** – place new openings, check existing openings, update moved/changed/merged ones, delete openings without a clash.
3. Click **Start**. Everything is computed first, nothing is written yet.
4. A summary appears (new / to update / to delete). Choose **Execute**, **Report only** (model is not changed) or **Cancel**.
5. Check the report in the pyRevit output window. Clicking an ID zooms to the element.

The window remembers the last settings for the next run.

The whole operation is undone with a single **Ctrl+Z**.

### Processed categories
* **Pipes:** Pipes, Pipe Fittings, Pipe Accessories, Pipe Insulations
* **Ducts:** Ducts, Duct Fittings, Duct Accessories (e.g. fire dampers), Duct Insulations
* **Cable Trays:** Cable Trays, Cable Tray Fittings
* **Conduits:** Conduits, Conduit Fittings

### Rules
* Only walls of the **selected types** in the host model are processed. Curved walls are skipped and listed in the report.
* Only links **visible in the active view** are used.
* Clashes are computed from the **actual geometry intersection**, so fittings and insulation are included. Insulation merges with its pipe or duct into one opening.
* The clearance is measured from the **outer surface of the element including insulation**, not from the pipe axis. Opening size = outer size of the element in the wall + 2 × clearance, **rounded up to 10 mm**.
* Openings that overlap or leave **less wall between them than the set distance** are merged into one. New and existing openings on the same wall are merged together (existing ones only with the check enabled): one existing opening is enlarged, the others are deleted.
* Openings larger than the **set size** (width or height) are placed normally but marked *⚠ check* in the summary and report for structural review.
* Pipes and conduits **smaller than the set DN** are ignored (default DN20, set in the window, 0 = no limit). The limit uses the nominal size without insulation; the opening size includes insulation.
* **Round opening** (mode *By element shape*) is placed for a single pipe, conduit or round duct (including its insulation) crossing the wall perpendicularly (up to 5°). Diameter = outer diameter including insulation + 2 × clearance, rounded up to 10 mm.
* **Always rectangular:** merged openings (also from several round pipes), fittings, accessories (e.g. fire dampers), cable trays, rectangular and oval ducts, skewed crossings.
* **Skewed crossings** get a larger opening that covers the whole elongated pass-through. Crossings more than 5° off perpendicular are marked in the report for checking.
* Elements **running inside the wall** (more than 75° off perpendicular) are not placed. They are listed in the report for manual solution.
* **Re-running** does not create duplicates: elements that already have an opening are skipped (and handled by the check instead).

### Checking existing openings
* Checked are openings of both selected families whose host wall is visible in the active view.
* Each opening stores the UniqueIds of its linked elements in `ID_otvor`. The tool finds them in the currently loaded links and recomputes the required size and position.
* Result per opening: **OK**, **moved / resized** (difference over 5 mm), **shape change**, **no clash** (element no longer passes through the wall) or **element deleted** in the link.
* **Shape change:** the opening is switched to the shape required by the selected mode (in *Rectangular* mode round openings become rectangular; in *By element shape* a lone round pipe gets a round opening and a round opening merged with a neighbour becomes rectangular). The family of an instance cannot be swapped, so the old opening is deleted and a new one is placed with the same `ID_otvor`. Executed only with update enabled.
* `ID_otvor` also stores the link file name, so an element missing from a loaded link is reported as deleted, while elements from an **unloaded link** are marked **not verified**: the opening keeps its size and is never deleted. Openings created by older versions get the link name added on the next update.
* If the MEP designer deletes and redraws an element, it gets a new UniqueId: the old opening is reported as *element deleted* and a new opening is proposed.
* Wall geometry is computed without our openings (they are temporarily removed in a rolled-back transaction), so an element passing through an existing opening is still detected.
* An opening is never deleted when it cannot be verified: unloaded link, wall geometry not available, or a failed geometry calculation.
* **Manually placed openings** (either selected family, empty `ID_otvor`) are adopted automatically when new openings and the check are both enabled: the tool writes the elements passing through them into `ID_otvor` together with a `RUCNY:` mark holding the manual size and position. From then on the manual size is a minimum: the opening can only grow (an element needs more space or a neighbour is merged into it), it is never made smaller, moved or deleted. If its elements disappear, it is kept and listed in the report.
* Manual openings with no element passing through (e.g. a reserve) stay without ID and are never changed.
* Manual openings always keep their shape, also in *Rectangular* mode.
* In a workshared model, openings and walls **owned by another user** are skipped and listed in the report.
* Revit warnings during writing do not interrupt the run; they are listed at the end of the report.

### Opening family requirements
Both families: Generic Model, **wall based**, void locked to **both wall faces** (cuts the full wall thickness), instance parameter `ID_otvor` (Text).
* **`DGSK_otvor_stena_obdlznik`** – opening **centered on *Center (Left/Right)***, **bottom edge on *Ref. Level*** (*Elevation from Level* = bottom edge). Instance parameters `Sirka_otvoru`, `Vyska_otvoru` (Length).
* **`DGSK_otvor_stena_kruh`** – circle center locked to *Center (Left/Right)* and **Ref. Level** (*Elevation from Level* = opening axis). Instance parameter `2_Priemer` (Length).
* Parameter names can be changed at the top of `script.py` (section NASTAVENIA), together with the rounding and skew tolerance.

### Limitations
* Straight walls only.
* If elements of one merged opening move apart by more than the set distance, the existing opening stays with the largest group and the other groups get new openings.
* Openings cannot be placed into walls in linked models.
* Requires **Revit 2024 or newer**.

## TALO kódy (YIT)

Renames element types according to the YIT EIR (chapter 6.4, Appendix A – TALO 2000). LOIN parameters (1_Kategoria, IFC, Type Mark and others) are handled by the separate **LOIN** tool.
Status: **v1, in testing** (block A of Viedenská cesta).

### How to use
1. **Výber konštrukcie** (Select structures) – choose a category and select one or more types (Ctrl / Shift). Elements can also be picked in the model with **Vybrať prvky v modeli…**.
2. **TALO kód** – select a code. "(všetky kategórie)" shows all codes.
3. **Kontrola premenovania** (Review) – click **Pripraviť náhľad** and check the new names (double-click to edit, Delete removes a row).
4. **Zapísať do modelu** – one transaction, undone with a single **Ctrl+Z**.

### What it writes (per type)
Type name `{code}_{description}`, `1_Kod_prvku` and Assembly Code (+ `1_TALO_kod` if present in the project).
The whole type is always renamed. If only some instances of a type are picked in the model, the preview row is orange ("Premenuje sa celý typ") and the confirmation repeats it. Elements that need a different code must get a duplicated type in Revit first.

### Rules table
The rules are read from `data/YIT_EIR_TALO_mapovanie_AA.xlsx` (sheet *Mapovanie*). Edit the table, not the code.
Parameter and column names are in `lib/yit_talo/config.py`.

### Not in v1
Automatic code suggestions, renaming families, cross-model numbering check for blocks A/B/C (v1 only exports used codes to CSV).

## Návod (user guide)

The **Návod** button opens a window with a tab for each tool. The text of each tab is a Markdown file in `DELTA_SK.tab/Information.panel/Instructions.pushbutton/obsah/` (one file = one tab, ordered by file name). To update the guide, edit these files; for a new tool, add a new file. Supported formatting: `#` tab title, `##` / `###` headings, `-` bullets, `1.` numbered steps, `**bold**` and `` `code` ``.

---

## Installation

1. Open the **pyRevit Extension Manager** in Revit.
2. Paste the repository URL into **Git URL**.
3. The repository is private: paste your *GitHub Personal Access Token* into **Token (optional)**.
4. Click **Add and install**, then **Reload** pyRevit (or restart Revit).

## Updating

After new changes are pushed to GitHub: **pyRevit → Update**, then **Reload**.

---
---

# DELTA_SK – rozšírenie pre pyRevit 🛠️

Vlastné rozšírenie pre **pyRevit** s automatizačnými nástrojmi pre Autodesk Revit. Nástroje sa v Revite zobrazia na karte **DELTA_SK**.

## Obsah

| Panel | Nástroj | Účel |
|---|---|---|
| Architecture | **AutoJoin** | Automatické Join Geometry prekrývajúcich sa a dotýkajúcich sa konštrukcií v aktívnom pohľade alebo vo výbere, s prioritou rezania podľa kategórií |
| Architecture | **Auto-shaft** | Automatické obdĺžnikové a kruhové otvory vo vybraných typoch stien v miestach kolízií s linkami profesií, spájanie blízkych otvorov, kontrola a aktualizácia existujúcich |
| YIT | **TALO kódy** | Pomenovanie typov podľa EIR YIT (kódy TALO 2000) |
| Information | **Návod** | Návod na používanie všetkých nástrojov, každý nástroj vo vlastnej záložke |

---

## AutoJoin

Automaticky spája geometriu (Join Geometry) konštrukcií, ktoré sa **prekrývajú alebo dotýkajú plochou** (napr. stena položená na doske), a nastaví poradie rezania podľa priority kategórií. Pracuje v **aktívnom pohľade**, alebo len s **označenými prvkami**. Nikdy nie v celom modeli naraz.

### Postup
1. Nič neoznačené = spracuje sa celý aktívny pohľad. Označené prvky = spracujú sa len tie (spájajú sa len medzi sebou).
2. Spusti **AutoJoin**. Otvorí sa jedno okno:
   1. **Konštrukcie** – strom kategórií s typmi a počtom prvkov. Predvolene je zaškrtnuté všetko; odškrtni typy, ktoré sa nemajú spájať (napr. skladby podláh). Odškrtnuté typy sa zapamätajú na ďalšie spustenie.
   2. **Priorita rezania** – zoznam kategórií, kategória vyššie v zozname reže kategóriu nižšie. Poradie zmeníš tlačidlami ▲▼, **Predvolené** vráti pôvodné poradie.
3. Klikni na **Štart**. Všetko sa najprv len vypočíta, do modelu sa nič nezapíše.
4. Zobrazí sa súhrn (nové joiny, opravy poradia, vynechané prvky). Vyber **Vykonať**, **Len report** (model sa nezmení, v reporte sú plánované joiny aj to, ktorý prvok reže) alebo **Zrušiť**.
5. Pozri report v okne pyRevit. Kliknutím na ID prvku ťa Revit naň presunie.

Okno si pamätá posledné nastavenia. Celú operáciu vrátiš jedným **Ctrl+Z**.

### Priorita joinu
* Predvolené poradie: **základy > nosné stĺpy > nosná kostra (trámy) > stropy > steny > strechy > schodiská > stĺpy > podhľady > toposolid**. Terén je na konci, takže ho všetko reže.
* Poradie kategórií platí pre všetky prvky, konštrukčné aj nekonštrukčné.
* **V rámci tej istej kategórie** reže konštrukčný prvok nekonštrukčný (napr. nosná stena predstenu). Konštrukčný = steny/stropy so zaškrtnutým *Structural*. Inak určí poradie Revit.
* **Existujúce joiny** sa vždy skontrolujú a ich poradie sa opraví podľa priority.

### Pravidlá
* Spájajú sa prvky, ktorých objemy sa prekrývajú **alebo sa dotýkajú plochou** (tolerancia 1 mm, v ľubovoľnom smere, aj pri šikmých stenách). Ak Revit pri páre hlási, že sa nepretínajú, join sa vráti späť a pár sa vypíše v reporte na kontrolu.
* **Dvojice stena–stena sa spájajú** (napr. predstena pri nosnej stene), okrem stien, ktoré sú už spojené na koncoch spojom stien Revitu (Wall Join).
* Vždy sa vynechajú: závesové steny, zbúrané prvky, prvky v skupinách, prvky v design options a prvky obsadené iným používateľom (workshared).
* **Dvojice toposolid–toposolid sa nespájajú** (napr. podoblasti terénu).
* Neúspešný pár nezastaví beh. Preskočí sa a v reporte sa zobrazí aj s dôvodom.
* Upozornenia Revitu počas behu sa potláčajú, ale vypíšu sa v reporte.

### Podporované kategórie
Steny, Stropy/Podlahy, Podhľady, Schodiská, Stĺpy, Nosné stĺpy, Základy, Nosná kostra, Strechy, Toposolid (len Revit 2024+).

### Obmedzenia
* **Skupiny:** Revit nedovolí spojiť prvok v skupine s prvkom mimo skupiny. Prvky v rovnakej skupine treba spojiť ručne cez **Edit Group** (prenesie sa do všetkých inštancií).
* **Schodiská** väčšinou Join Geometry nepodporujú a v reporte sa zobrazia ako neúspešné.
* Hľadanie dotykov je pomalšie ako len hľadanie prekrytí. Pri veľkých 3D pohľadoch s tisíckami prvkov obmedz rozsah section boxom alebo výberom. Platí to najmä pre pohľady s terénom (toposolid pokrýva celé územie).
* Vyžaduje **Revit 2023 alebo novší**. Revit 2023 toposolid nemá a starý Topography povrch sa joinovať nedá.

## Auto-shaft

Nájde kolízie **vybraných typov stien** v našom modeli s prvkami v **nalinkovaných modeloch profesií** a osadí okolo nich obdĺžnikové alebo kruhové otvory so zadaným odstupom. Pracuje **len v aktívnom pohľade**. Rozsah sa najjednoduchšie obmedzí 3D pohľadom so section boxom.
Stav: **v4 (kruhové otvory), testovanie**.

### Postup
1. Otvor 3D pohľad (alebo pôdorys / rez), nastav section box a zapni linky profesií.
2. Spusti **Auto-shaft**. Otvorí sa jedno okno so všetkými nastaveniami:
   1. **Tvar a rodina otvoru** – *Obdĺžnikové* (všetky otvory obdĺžnikové) alebo *Podľa tvaru prvku* (kruhové prvky dostanú kruhový otvor). Predvolené rodiny `DGSK_otvor_stena_obdlznik` a `DGSK_otvor_stena_kruh`; kruhová rodina sa vyberá len v druhom režime.
   2. **Výber konštrukcií** – typy z aktívneho view, do ktorých sa vytvorí otvor. Typy podľa filtra názvu (predvolene `RCO`) sú predoznačené. Viac výrazov sa oddeľuje `;`.
   3. **Linky profesií** – strom podľa kategórií Revitu (Pipes, Ducts, Cable Trays, Conduits), každá vrátane kolien, odbočiek, príslušenstva a izolácie. Po rozbalení sa zobrazia len linky, ktoré majú danú kategóriu viditeľnú v aktívnom view. Každý link sa dá pre danú kategóriu zapnúť alebo vypnúť (napr. Pipes zo SHZ vypnúť).
   4. **Odsadenie otvoru** – jednotné, alebo podľa kategórie. Potrubia a chráničky menšie ako nastavené DN sa neosádzajú.
   5. **Dodatočné informácie** – otvory, medzi ktorými ostane menej steny ako nastavená medzera, sa spoja (predvolene 100 mm); otvory väčšie ako nastavený rozmer (predvolene 500 mm na šírku alebo výšku) sa označia na posúdenie statikom. Obe hodnoty sa dajú zmeniť.
   6. **Typ akcie** – osadiť nové otvory, skontrolovať existujúce, upraviť posunuté/zmenené/spájané, zmazať otvory bez kolízie.
3. Klikni na **Štart**. Všetko sa najprv len vypočíta, do modelu sa nič nezapíše.
4. Zobrazí sa súhrn (nové / na úpravu / na zmazanie). Vyber **Vykonať**, **Len report** (model sa nezmení) alebo **Zrušiť**.
5. Pozri report v okne pyRevit. Kliknutím na ID ťa Revit presunie na prvok.

Okno si pamätá posledné nastavenia na ďalšie spustenie.

Celú operáciu vrátiš jedným **Ctrl+Z**.

### Spracované kategórie
* **Pipes:** Pipes, Pipe Fittings, Pipe Accessories (armatúry), Pipe Insulations
* **Ducts:** Ducts, Duct Fittings, Duct Accessories (napr. požiarne klapky), Duct Insulations
* **Cable Trays:** Cable Trays, Cable Tray Fittings
* **Conduits:** Conduits, Conduit Fittings

### Pravidlá
* Spracujú sa len steny **vybraných typov** v našom modeli. Oblúkové steny sa preskočia a vypíšu v reporte.
* Použijú sa len linky **viditeľné v aktívnom pohľade**.
* Kolízie sa počítajú zo **skutočného prieniku geometrie**, takže sa zarátajú aj tvarovky a izolácia. Izolácia sa zlúči s potrubím do jedného otvoru.
* Odsadenie sa meria od **vonkajšieho povrchu prvku vrátane izolácie**, nie od osi potrubia. Rozmer otvoru = vonkajší rozmer prvku v stene + 2 × odsadenie, **zaokrúhlené nahor na 10 mm**.
* Otvory, ktoré sa prekrývajú alebo medzi nimi ostane **menej steny ako nastavená medzera**, sa spoja do jedného. Spájajú sa nové aj existujúce otvory na tej istej stene (existujúce len pri zapnutej kontrole): jeden existujúci sa zväčší, ostatné sa zmažú.
* Otvory väčšie ako **nastavený rozmer** (šírka alebo výška) sa osadia normálne, ale v súhrne a reporte sú označené *⚠ posúdiť* na kontrolu statikom.
* Potrubia a chráničky **menšie ako nastavené DN** sa neosádzajú (predvolene DN20, nastavuje sa v okne, 0 = bez obmedzenia). Rozhoduje svetlosť potrubia bez izolácie, rozmer otvoru izoláciu zahŕňa.
* **Kruhový otvor** (režim *Podľa tvaru prvku*) dostane samostatné potrubie, chránička alebo kruhové VZT (aj s izoláciou), ak prechádza stenou kolmo (odklon do 5°). Priemer = vonkajší priemer vrátane izolácie + 2 × odsadenie, zaokrúhlený nahor na 10 mm.
* **Vždy obdĺžnikové** sú spojené otvory (aj z viacerých kruhových potrubí), tvarovky, príslušenstvo (napr. požiarne klapky), káblové žľaby, hranaté a oválne VZT a šikmé prechody.
* **Šikmé prechody** dostanú väčší otvor, ktorý pokryje celý pretiahnutý prienik. Prechody s odklonom od kolmice nad 5° sú v reporte označené na kontrolu.
* Prvky **vedené v stene** (odklon od kolmice nad 75°) sa neosádzajú. Vypíšu sa v reporte na ručné riešenie.
* **Opakované spustenie** nevytvára duplicity: prvky, ktoré už majú otvor, sa preskočia (rieši ich kontrola existujúcich).

### Kontrola existujúcich otvorov
* Kontrolujú sa otvory oboch vybraných rodín, ktorých hostiteľská stena je viditeľná v aktívnom pohľade.
* Každý otvor má v `ID_otvor` UniqueId prvkov z linku. Plugin ich vyhľadá v aktuálne načítaných linkoch a znova vypočíta potrebný rozmer a polohu.
* Výsledok pre každý otvor: **v poriadku**, **posunutý / zmenený rozmer** (rozdiel nad 5 mm), **zmena tvaru**, **bez kolízie** (prvok už stenou neprechádza) alebo **prvok zmazaný** v linku.
* **Zmena tvaru:** otvor sa prehodí na tvar podľa zvoleného režimu (v režime *Obdĺžnikové* sa kruhové otvory zmenia na obdĺžnikové; v režime *Podľa tvaru prvku* dostane osamotená kruhová rúra kruh a kruh spojený so susedom sa zmení na obdĺžnik). Rodina inštancie sa nedá vymeniť, preto sa pôvodný otvor zmaže a osadí sa nový s rovnakým `ID_otvor`. Vykoná sa len pri zapnutej úprave.
* `ID_otvor` obsahuje aj názov súboru linku. Prvok, ktorý chýba v načítanom linku, je *zmazaný*; prvky z **nenačítaného linku** sú **neoverené**: otvor si zachová rozmer a nikdy sa nezmaže. Otvory zo starších verzií dostanú názov linku pri najbližšej úprave.
* Ak projektant TZB prvok zmaže a nakreslí nanovo, dostane nové UniqueId: starý otvor sa vyhodnotí ako *prvok zmazaný* a navrhne sa nový otvor.
* Geometria stien sa počíta bez našich otvorov (dočasne sa odstránia v transakcii, ktorá sa vráti), takže sa správne vyhodnotí aj prvok, ktorý prechádza existujúcim otvorom.
* Otvor sa nikdy nezmaže, ak sa nedá overiť: nenačítaný link, nedostupná geometria steny alebo zlyhaný výpočet prieniku.
* **Ručne osadené otvory** (niektorá z vybraných rodín, prázdne `ID_otvor`) sa automaticky prevezmú, keď je zapnuté osadenie nových aj kontrola: plugin do `ID_otvor` zapíše prvky, ktoré nimi prechádzajú, a značku `RUCNY:` s ručným rozmerom a polohou. Odvtedy je ručný rozmer minimum: otvor sa môže len zväčšiť (prvok potrebuje viac miesta alebo sa k nemu pripojí susedný), nikdy sa nezmenší, neposunie ani nezmaže. Ak z neho prvky zmiznú, ostane a vypíše sa v reporte.
* Ručné otvory, ktorými neprechádza žiadny prvok (napr. rezerva), ostanú bez ID a nikdy sa nemenia.
* Ručné otvory si vždy zachovajú svoj tvar, aj v režime *Obdĺžnikové*.
* V zdieľanom modeli sa otvory a steny **obsadené iným používateľom** vynechajú a vypíšu v reporte.
* Varovania Revitu počas zápisu neprerušia beh, vypíšu sa na konci reportu.

### Požiadavky na rodiny otvorov
Obe rodiny: Generic Model, **wall based**, void zamknutý na **obe líca steny** (prereže celú hrúbku), inštančný parameter `ID_otvor` (Text).
* **`DGSK_otvor_stena_obdlznik`** – otvor **vycentrovaný na *Center (Left/Right)***, **spodná hrana na *Ref. Level*** (*Elevation from Level* = spodná hrana). Inštančné parametre `Sirka_otvoru`, `Vyska_otvoru` (Length).
* **`DGSK_otvor_stena_kruh`** – stred kružnice zamknutý na *Center (Left/Right)* a **Ref. Level** (*Elevation from Level* = os otvoru). Inštančný parameter `2_Priemer` (Length).
* Názvy parametrov sa dajú zmeniť na začiatku `script.py` (sekcia NASTAVENIA), spolu so zaokrúhlením a toleranciou šikmých prechodov.

### Obmedzenia
* Len rovné steny.
* Ak sa prvky spojeného otvoru od seba vzdialia viac ako o nastavenú medzeru, existujúci otvor ostane najväčšej skupine a ostatné skupiny dostanú nové otvory.
* Do stien v nalinkovaných modeloch sa otvory osadiť nedajú.
* Vyžaduje **Revit 2024 alebo novší**.

## TALO kódy (YIT)

Premenuje typy prvkov podľa EIR YIT (kap. 6.4, Príloha A – TALO 2000). Parametre LOIN (1_Kategoria, IFC, Type Mark a ďalšie) rieši samostatné tlačidlo **LOIN**.
Stav: **v1, testovanie** (blok A Viedenskej cesty).

### Postup
1. **Výber konštrukcie** – zvoľ kategóriu a vyber jeden alebo viac typov (Ctrl / Shift). Prvky sa dajú vybrať aj v modeli tlačidlom **Vybrať prvky v modeli…**.
2. **TALO kód** – vyber kód. Voľba „(všetky kategórie)“ zobrazí všetky kódy.
3. **Kontrola premenovania** – klikni na **Pripraviť náhľad** a skontroluj nové názvy (dvojklik = úprava, Delete = zmazanie riadku).
4. **Zapísať do modelu** – jedna transakcia, vrátiš ju jedným **Ctrl+Z**.

### Čo zapisuje (na typ)
Názov typu `{kód}_{popis}`, `1_Kod_prvku` a Assembly Code (+ `1_TALO_kod`, ak v projekte existuje).
Premenúva sa vždy celý typ. Ak je v modeli vybraná len časť inštancií typu, riadok v náhľade je oranžový („Premenuje sa celý typ“) a zopakuje sa to aj v potvrdení. Prvkom, ktoré majú mať iný kód, treba najprv v Revite duplikovať typ.

### Tabuľka pravidiel
Pravidlá sa čítajú z `data/YIT_EIR_TALO_mapovanie_AA.xlsx` (hárok *Mapovanie*). Upravuje sa tabuľka, nie kód.
Mená parametrov a stĺpcov sú v `lib/yit_talo/config.py`.

### Mimo v1
Automatické návrhy kódov, premenovanie rodín, medzimodelová kontrola číslovania blokov A/B/C (v1 vie len export použitých kódov do CSV).

## Návod

Tlačidlo **Návod** otvorí okno so záložkou pre každý nástroj. Text záložiek je v Markdown súboroch v priečinku `DELTA_SK.tab/Information.panel/Instructions.pushbutton/obsah/` (jeden súbor = jedna záložka, poradie podľa názvu súboru). Návod sa upravuje v týchto súboroch; pre nový nástroj stačí pridať nový súbor. Podporované formátovanie: `#` názov záložky, `##` / `###` nadpisy, `-` odrážky, `1.` číslované kroky, `**tučné**` a `` `kód` ``.

---

## Inštalácia

1. Otvor v Revite **pyRevit Extension Manager**.
2. Do poľa **Git URL** vlož adresu repozitára.
3. Repozitár je súkromný: do poľa **Token (optional)** vlož svoj *GitHub Personal Access Token*.
4. Klikni na **Add and install** a potom na **Reload** v pyRevite (alebo reštartuj Revit).

## Aktualizácia

Po nahratí nových zmien na GitHub: **pyRevit → Update**, potom **Reload**.
