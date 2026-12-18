# -*- coding: utf-8 -*-
"""Log používania nástrojov DELTA_SK.

Každé spustenie nástroja zapíše jeden riadok do CSV (oddeľovač ";", otvoríš
v Exceli). Zapisuje sa: dátum a čas, nástroj, verzia Revitu, názov projektu,
trvanie, výsledok, počty prvkov a text chyby. Meno používateľa ani počítača sa
nezapisuje.

Kam sa zapisuje:
  - ZDIELANY_PRIECINOK – ak je vyplnený a dostupný (spoločný log celej firmy),
  - inak lokálne do %APPDATA%\\DELTA_SK\\logy.
Zápis nikdy nezastaví nástroj – pri akejkoľvek chybe sa ticho preskočí.
"""
import datetime
import io
import os

# spoločný log na file serveri – prázdne = len lokálny log
ZDIELANY_PRIECINOK = u"\\\\srv-sk1-file1\\sk\\TEMP\\DEL_RVT_X\\Export\\Log_plugin"

LOKALNY_PRIECINOK = os.path.join(
    os.environ.get("APPDATA") or os.path.expanduser("~"), "DELTA_SK", "logy")
SUBOR = u"pouzivanie.csv"
STLPCE = [u"datum_cas", u"nastroj", u"verzia_revitu", u"projekt", u"trvanie_s",
          u"vysledok", u"udaje", u"chyba"]


def _text(hodnota):
    if hodnota is None:
        return u""
    try:
        return unicode(hodnota)          # IronPython 2.7
    except NameError:
        return str(hodnota)
    except Exception:
        return repr(hodnota)


def _bunka(hodnota):
    """Hodnota bezpečná pre CSV – bez nových riadkov, v úvodzovkách."""
    t = _text(hodnota).replace(u"\r", u" ").replace(u"\n", u" ").strip()
    return u'"' + t.replace(u'"', u'""') + u'"'


def _zapis_do(priecinok, riadok):
    if not os.path.isdir(priecinok):
        os.makedirs(priecinok)
    cesta = os.path.join(priecinok, SUBOR)
    if not os.path.exists(cesta):
        with io.open(cesta, "w", encoding="utf-8-sig") as f:
            f.write(u";".join(STLPCE) + u"\n")
    with io.open(cesta, "a", encoding="utf-8") as f:
        f.write(riadok)


def zapis(nastroj, doc, vysledok, trvanie_s=None, udaje=None, chyba=u""):
    """Zapíše jedno spustenie nástroja.
    udaje: slovník počtov, napr. {u"nove": 12, u"zmazane": 3}."""
    try:
        try:
            verzia = doc.Application.VersionNumber
        except Exception:
            verzia = u""
        try:
            projekt = doc.Title
        except Exception:
            projekt = u""
        udaje_txt = u", ".join(u"{}={}".format(k, _text(v))
                               for k, v in sorted((udaje or {}).items()))
        hodnoty = [datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                   nastroj, verzia, projekt,
                   u"{:.1f}".format(trvanie_s) if trvanie_s is not None else u"",
                   vysledok, udaje_txt, chyba]
        riadok = u";".join(_bunka(h) for h in hodnoty) + u"\n"
    except Exception:
        return
    for priecinok in ([ZDIELANY_PRIECINOK] if ZDIELANY_PRIECINOK else []) \
            + [LOKALNY_PRIECINOK]:
        try:
            _zapis_do(priecinok, riadok)
            return
        except Exception:
            continue
