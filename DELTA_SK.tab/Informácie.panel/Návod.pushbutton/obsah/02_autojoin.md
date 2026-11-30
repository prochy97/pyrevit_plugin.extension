# AutoJoin

Automaticky spojí (Join Geometry) konštrukcie, ktoré sa **prekrývajú alebo dotýkajú plochou** (napr. stena položená na doske), a nastaví, čo čím reže. Nemusíš spájať prvok po prvku.

## Postup

1. Nič neoznač = spracuje sa **celý aktívny pohľad**. Ak označíš prvky, spracujú sa **len tie**.
2. Spusti **AutoJoin**. V okne:
   - **Konštrukcie** – odškrtni typy, ktoré sa nemajú spájať (napr. skladby podláh). Kategóriu rozbalíš šípkou. Plugin si odškrtnuté typy zapamätá.
   - **Priorita rezania** – kategória vyššie reže kategóriu nižšie. Poradie zmeníš tlačidlami ▲▼, **Predvolené** vráti pôvodné.
3. Klikni na **Štart**.
4. V súhrne vyber **Vykonať**, **Len report** (model sa nezmení) alebo **Zrušiť**.
5. Pozri report v okne pyRevit.

Celú operáciu vrátiš jedným **Ctrl+Z**.

## Priorita rezania

- Predvolené poradie: **základy > nosné stĺpy > trámy > stropy > steny > strechy > schodiská > stĺpy > podhľady**.
- V rámci tej istej kategórie reže **konštrukčný prvok nekonštrukčný** (napr. nosná stena predstenu). Konštrukčný = stena alebo strop so zaškrtnutým Structural.
- Existujúce joiny sa vždy skontrolujú a poradie sa opraví podľa priority.

## Pravidlá

- Spájajú sa prvky, ktoré sa **prekrývajú alebo dotýkajú** (tolerancia 1 mm).
- **Steny so stenami sa spájajú**, okrem stien spojených na koncoch (rohy, T-spoje rieši Revit sám).
- Vždy sa vynechajú: **závesové steny, zbúrané prvky, prvky v skupinách, prvky v design options** a prvky obsadené iným používateľom.
- Neúspešný pár beh nezastaví, v reporte je aj s dôvodom.
- Prvky, ktoré sa takmer dotýkajú, ale Revit ich nespojí, sú v reporte na kontrolu medzery.

## Podporované kategórie

Steny, stropy a podlahy, podhľady, schodiská, stĺpy, nosné stĺpy, základy, nosná kostra, strechy.

## Obmedzenia

- **Skupiny:** prvok v skupine sa nedá spojiť s prvkom mimo skupiny. Prvky v rovnakej skupine spoj ručne cez **Edit Group** (prenesie sa do všetkých inštancií).
- **Schodiská** Join Geometry väčšinou nepodporujú, v reporte sa zobrazia ako neúspešné.
- Vo veľkom 3D pohľade môže analýza trvať dlhšie. Rozsah obmedz section boxom alebo výberom.
