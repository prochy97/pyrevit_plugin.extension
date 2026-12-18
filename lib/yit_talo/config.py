# -*- coding: utf-8 -*-
"""Nastavenia pluginu. Mená parametrov a hárkov meň tu, nie v kóde."""
from __future__ import unicode_literals
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
EXT_DIR = os.path.dirname(os.path.dirname(_HERE))

# Predvolená cesta k mapovacej tabuľke (data/ v extension). Ak neexistuje,
# plugin sa spýta na súbor a cestu si zapamätá v pyRevit configu.
DEFAULT_MAPPING = os.path.join(EXT_DIR, "data", "YIT_EIR_TALO_mapovanie_AA.xlsx")

SHEET_MAPPING = "Mapovanie"
SHEET_CATEGORIES = "Kategórie"

# Hlavičky stĺpcov v hárku Mapovanie (čítané podľa názvu, nie poradia)
COL_TALO = "TALO kód"
COL_OD = "Rozsah od"
COL_DO = "Rozsah do"
COL_OZ = "Označenie na výkrese"
COL_POPIS = "Popis"
COL_SKUPINA = "Skupina (TALO)"
COL_IFC = "IFC trieda – export"
COL_REVIT = "Revit kategórie"
COL_KATEGORIA = "1_Kategoria"
COL_AKTIVNY = "Aktívny"
COL_UPOZ = "Upozornenie"

# Shared parametre podľa EIR
P_KOD = "1_Kod_prvku"
P_KATEGORIA = "1_Kategoria"
P_TALO_TEXT = "1_TALO_kod"   # zapíše sa iba ak parameter v projekte existuje
# TALO kódy zapisujú len názov typu, 1_Kod_prvku a Assembly Code (+ 1_TALO_kod).
# 1_Kategoria, IfcExportAs a Type Mark rieši tlačidlo LOIN.
REQUIRED_SHARED = [P_KOD]

# Časti stĺpca Upozornenie, ktoré sa týkajú parametrov LOIN (1_Kategoria, IFC,
# skratky pre Type Mark) – v okne TALO kódov sa nezobrazujú.
LOIN_WARNING_PREFIXES = ("1_kategoria", "ifc", "skratka")

# Názvy IFC parametra pre staršie verzie / shared parameter (fallback,
# primárne sa použije BuiltInParameter.IFC_EXPORT_ELEMENT_TYPE_AS)
IFC_PARAM_NAMES = ["IfcExportAs", "Export Type to IFC As"]

# Oddeľovač medzi kódom a popisom v názve typu: 13216.101_Obklad_keramicky
NAME_SEP = "_"

# Type Mark (označenie na výkrese) zapisuje tlačidlo LOIN, nie TALO kódy
WRITE_TYPE_MARK = False

TRANSACTION_NAME = "YIT – TALO kódy"
