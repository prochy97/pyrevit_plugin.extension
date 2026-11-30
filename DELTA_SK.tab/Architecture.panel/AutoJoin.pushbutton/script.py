# -*- coding: utf-8 -*-
"""AutoJoin
Spojí (Join Geometry) konštrukcie, ktoré sa prekrývajú alebo dotýkajú,
a nastaví poradie rezania podľa priority. Pracuje v aktívnom pohľade,
alebo len s označenými prvkami.
"""
__title__ = "AutoJoin"
__author__ = "Matej"
__doc__ = (u"Spojí konštrukcie, ktoré sa prekrývajú alebo dotýkajú, a nastaví "
           u"poradie rezania podľa priority. Aktívny pohľad alebo označené prvky.")

# Postup:
# 1. Nič neoznačuj = spracuje sa celý aktívny pohľad.
#    Označené prvky = spracujú sa len tie (spájajú sa len medzi sebou).
# 2. V okne odškrtni typy, ktoré sa nemajú spájať, a skontroluj prioritu.
# 3. Súhrn: Vykonať / Len report / Zrušiť. Celú operáciu vráti jedno Ctrl+Z.

import os

import clr
clr.AddReference("PresentationCore")
clr.AddReference("PresentationFramework")
clr.AddReference("WindowsBase")

from System.Collections.Generic import List
from System.Windows import FontWeights
from System.Windows.Controls import CheckBox, TreeViewItem
from pyrevit import revit, DB, forms, script

doc = revit.doc
uidoc = revit.uidoc
view = doc.ActiveView
output = script.get_output()

BIC = DB.BuiltInCategory
BIP = DB.BuiltInParameter


# =============================================================================
# NASTAVENIA
# =============================================================================
BATCH_SIZE = 50          # koľko operácií sa robí v jednej dávke
BB_TOLERANCE = 0.01      # stopy (cca 3 mm) – rýchly predvýber podľa bounding boxu
DOTYK_MM = 1.0           # prvky bližšie ako toto sa berú ako dotýkajúce sa
MAX_REPORT_ROWS = 200    # max. riadkov v zoznamoch reportu

# Predvolená priorita rezania (vyššie v zozname = reže). Zároveň zoznam
# kategórií, s ktorými AutoJoin pracuje.
PREDVOLENA_PRIORITA = [
    BIC.OST_StructuralFoundation,
    BIC.OST_StructuralColumns,
    BIC.OST_StructuralFraming,
    BIC.OST_Floors,
    BIC.OST_Walls,
    BIC.OST_Roofs,
    BIC.OST_Stairs,
    BIC.OST_Columns,
    BIC.OST_Ceilings,
]
PREDVOLENE_INTS = [int(c) for c in PREDVOLENA_PRIORITA]
POVOLENE_INTS = set(PREDVOLENE_INTS)

CAT_WALLS = int(BIC.OST_Walls)
CAT_FLOORS = int(BIC.OST_Floors)
VZDY_KONSTRUKCNE = set(int(c) for c in [BIC.OST_StructuralFoundation,
                                        BIC.OST_StructuralColumns,
                                        BIC.OST_StructuralFraming])

# nastaví sa z okna
PRIORITA = dict((cid, i) for i, cid in enumerate(PREDVOLENE_INTS))


# =============================================================================
# POMOCNÉ FUNKCIE
# =============================================================================
def eid_int(eid):
    """Číslo ElementId - funguje v Revite 2023 aj 2024+."""
    try:
        return eid.Value          # Revit 2024+
    except AttributeError:
        return eid.IntegerValue   # Revit 2023


def mm2ft(v):
    return v / 304.8


def pair_key(a, b):
    return (a, b) if a < b else (b, a)


def cat_id(el):
    return eid_int(el.Category.Id)


def label(el):
    return u"{} {}".format(el.Category.Name, eid_int(el.Id))


def param_on(el, bip):
    p = el.get_Parameter(bip)
    return bool(p and p.HasValue and p.AsInteger() == 1)


def nazov_dvojice(a, b):
    names = sorted([a.Category.Name, b.Category.Name])
    return u"{} ↔ {}".format(names[0], names[1])


_nazvy_kategorii = {}
for _c in PREDVOLENA_PRIORITA:
    try:
        _nazvy_kategorii[int(_c)] = DB.Category.GetCategory(doc, _c).Name
    except Exception:
        _nazvy_kategorii[int(_c)] = str(_c).replace("OST_", "")


def nazov_kategorie(cid):
    return _nazvy_kategorii.get(cid, str(cid))


def nazov_typu(el):
    """„Rodina: Typ“ pre zobrazenie v okne."""
    try:
        t = doc.GetElement(el.GetTypeId())
    except Exception:
        t = None
    if t is None:
        return u"(bez typu)"
    try:
        meno = DB.Element.Name.GetValue(t) or u""
    except Exception:
        meno = u""
    try:
        rodina = t.FamilyName or u""
    except Exception:
        rodina = u""
    return u"{}: {}".format(rodina, meno) if rodina else meno


_struct_cache = {}


def je_konstrukcny(el):
    key = eid_int(el.Id)
    if key in _struct_cache:
        return _struct_cache[key]
    cid = cat_id(el)
    if cid in VZDY_KONSTRUKCNE:
        res = True
    elif cid == CAT_FLOORS:
        res = param_on(el, BIP.FLOOR_PARAM_IS_STRUCTURAL)
    elif cid == CAT_WALLS:
        res = param_on(el, BIP.WALL_STRUCTURAL_SIGNIFICANT)
    else:
        res = False
    _struct_cache[key] = res
    return res


def desired_cutter(a, b):
    """Ktorý prvok má rezať. None = nechať na Revite.
    1) priorita kategórie, 2) v tej istej kategórii konštrukčný pred nekonštrukčným."""
    pa = PRIORITA.get(cat_id(a), 999)
    pb = PRIORITA.get(cat_id(b), 999)
    if pa < pb:
        return a
    if pb < pa:
        return b
    sa, sb = je_konstrukcny(a), je_konstrukcny(b)
    if sa != sb:
        return a if sa else b
    return None


def is_editable(el):
    """Vo workshared modeli vynechá prvky obsadené iným používateľom."""
    if not doc.IsWorkshared:
        return True
    try:
        if DB.WorksharingUtils.GetCheckoutStatus(doc, el.Id) == DB.CheckoutStatus.OwnedByOtherUser:
            return False
        status = DB.WorksharingUtils.GetModelUpdatesStatus(doc, el.Id)
        if status == DB.ModelUpdatesStatus.UpdatedInCentral or \
                status == DB.ModelUpdatesStatus.DeletedInCentral:
            return False
    except Exception:
        pass
    return True


# --- geometria pre test dotyku ----------------------------------------------
GEO_OPT = DB.Options()
GEO_OPT.DetailLevel = DB.ViewDetailLevel.Fine
GEO_OPT.ComputeReferences = False
GEO_OPT.IncludeNonVisibleObjects = False

_t = mm2ft(DOTYK_MM)
POSUNY = [DB.XYZ(_t, 0, 0), DB.XYZ(-_t, 0, 0),
          DB.XYZ(0, _t, 0), DB.XYZ(0, -_t, 0),
          DB.XYZ(0, 0, _t), DB.XYZ(0, 0, -_t)]


def _zbieraj_solidy(geo, res):
    for g in geo:
        if isinstance(g, DB.Solid):
            if g.Volume > 1e-9:
                res.append(g)
        elif isinstance(g, DB.GeometryInstance):
            _zbieraj_solidy(g.GetInstanceGeometry(), res)


def solidy(el):
    res = []
    try:
        geo = el.get_Geometry(GEO_OPT)
    except Exception:
        return res
    if geo:
        _zbieraj_solidy(geo, res)
    return res


def dotykajuce_sa(el, kandidati):
    """Kandidáti, ktorých sa prvok dotýka plochou. Objem prvku sa posunie
    o DOTYK_MM v 6 smeroch – pri dotyku vznikne prienik v aspoň jednom smere."""
    najdene = set()
    zostava = dict((eid_int(o.Id), o) for o in kandidati)
    for s in solidy(el):
        for v in POSUNY:
            if not zostava:
                return najdene
            try:
                posunuty = DB.SolidUtils.CreateTransformed(s, DB.Transform.CreateTranslation(v))
                ids = List[DB.ElementId]([o.Id for o in zostava.values()])
                for o in DB.FilteredElementCollector(doc, ids) \
                        .WherePasses(DB.ElementIntersectsSolidFilter(posunuty)):
                    k = eid_int(o.Id)
                    najdene.add(k)
                    zostava.pop(k, None)
            except Exception:
                continue
    return najdene


def koncove_spoje_stien(steny):
    """Dvojice stien spojené na koncoch (Wall Join) – tie rieši Revit sám,
    Join Geometry by tam bol zbytočný alebo by spoj pokazil."""
    pary = set()
    for w in steny:
        lc = w.Location
        if not isinstance(lc, DB.LocationCurve):
            continue
        own = eid_int(w.Id)
        for koniec in (0, 1):
            try:
                prvky = lc.get_ElementsAtJoin(koniec)
            except Exception:
                continue
            for e in prvky:
                oid = eid_int(e.Id)
                if oid != own:
                    pary.add(pair_key(own, oid))
    return pary


# --- upozornenie „spojené, ale nepretínajú sa“ -------------------------------
_DISJOINT_GUIDS = set()
for _nm in ("JoiningDisjointWarn", "JoiningDisjoint"):
    try:
        _DISJOINT_GUIDS.add(str(getattr(DB.BuiltInFailures.JoinElementsFailures, _nm).Guid))
    except Exception:
        pass


def je_disjoint(f):
    try:
        if str(f.GetFailureDefinitionId().Guid) in _DISJOINT_GUIDS:
            return True
    except Exception:
        pass
    text = (f.GetDescriptionText() or u"").lower()
    return u"do not intersect" in text


class FailureCollector(DB.IFailuresPreprocessor):
    """Warningy zapíše do reportu a zmaže. Pri chybe alebo pri spojení prvkov,
    ktoré sa nedotýkajú, dávku vráti späť."""

    def __init__(self):
        self.warnings = []
        self.errors = []
        self.disjoint = False

    def PreprocessFailures(self, fa):
        rollback = False
        for f in fa.GetFailureMessages():
            text = f.GetDescriptionText()
            ids = list(f.GetFailingElementIds())
            if f.GetSeverity() == DB.FailureSeverity.Warning:
                if je_disjoint(f):
                    self.disjoint = True
                    rollback = True
                else:
                    self.warnings.append((text, ids))
                    fa.DeleteWarning(f)
            else:
                self.errors.append((text, ids))
                rollback = True
        if rollback:
            return DB.FailureProcessingResult.ProceedWithRollBack
        return DB.FailureProcessingResult.Continue


def do_op(op):
    """Vykoná jednu operáciu. Vracia (výsledok, prvok1, prvok2, dôvod)."""
    kind, a, b = op
    J = DB.JoinGeometryUtils

    if kind == "fix":          # a = má rezať, b = má byť rezaný
        try:
            if J.AreElementsJoined(doc, a, b) and not J.IsCuttingElementInJoin(doc, a, b):
                J.SwitchJoinOrder(doc, a, b)
                return ("fixed", a, b, None)
            return ("unchanged", a, b, None)
        except Exception as ex:
            return ("failed", a, b, u"Oprava poradia: {}".format(ex))

    # kind == "join"
    try:
        if J.AreElementsJoined(doc, a, b):
            return ("unchanged", a, b, None)
        J.JoinGeometry(doc, a, b)
    except Exception as ex:
        return ("failed", a, b, u"{}".format(ex))

    cutter = desired_cutter(a, b)
    if cutter is None:
        return ("joined", a, b, None)
    other = b if eid_int(cutter.Id) == eid_int(a.Id) else a
    try:
        if not J.IsCuttingElementInJoin(doc, cutter, other):
            J.SwitchJoinOrder(doc, cutter, other)
            return ("switched", a, b, None)
    except Exception as ex:
        return ("failed", a, b, u"Spojené, ale poradie sa nepodarilo nastaviť: {}".format(ex))
    return ("joined", a, b, None)


def run_batch(batch):
    """Jedna dávka = jedna transakcia. Vracia (úspech, výsledky, collector)."""
    fc = FailureCollector()
    t = DB.Transaction(doc, "AutoJoin")
    t.Start()
    opts = t.GetFailureHandlingOptions()
    opts.SetFailuresPreprocessor(fc)
    opts.SetClearAfterRollback(True)
    t.SetFailureHandlingOptions(opts)
    results = []
    try:
        for op in batch:
            results.append(do_op(op))
    except Exception as ex:
        if t.HasStarted() and not t.HasEnded():
            t.RollBack()
        fc.errors.append((u"{}".format(ex), []))
        return False, [], fc
    status = t.Commit()
    return status == DB.TransactionStatus.Committed, results, fc


# =============================================================================
# 1. KONTROLA A ZBER PRVKOV
# =============================================================================
if doc.IsFamilyDocument:
    forms.alert(u"AutoJoin funguje len v projekte, nie v rodine.", exitscript=True)

_filter = DB.ElementMulticategoryFilter(List[DB.BuiltInCategory](PREDVOLENA_PRIORITA))

# označené prvky povolených kategórií
zdroj = []
for _eid in uidoc.Selection.GetElementIds():
    _el = doc.GetElement(_eid)
    if _el is None or isinstance(_el, DB.ElementType) or _el.Category is None:
        continue
    if cat_id(_el) in POVOLENE_INTS:
        zdroj.append(_el)

rozsah_vyber = bool(zdroj)
if not rozsah_vyber:
    try:
        zdroj = list(DB.FilteredElementCollector(doc, view.Id)
                     .WherePasses(_filter).WhereElementIsNotElementType())
    except Exception:
        zdroj = []

pevne_vynechane = {"skupina": 0, "zavesova": 0, "zburany": 0, "option": 0}
zaznamy = []          # {"el", "cid", "kluc", "typ"}
for el in zdroj:
    if el.Category is None:
        continue
    try:
        if el.get_BoundingBox(None) is None:
            continue
    except Exception:
        continue
    if eid_int(el.GroupId) != -1:
        pevne_vynechane["skupina"] += 1
        continue
    if isinstance(el, DB.Wall):
        try:
            if el.WallType.Kind == DB.WallKind.Curtain:
                pevne_vynechane["zavesova"] += 1
                continue
        except Exception:
            pass
    p = el.get_Parameter(BIP.PHASE_DEMOLISHED)
    if p is not None:
        try:
            if eid_int(p.AsElementId()) != -1:
                pevne_vynechane["zburany"] += 1
                continue
        except Exception:
            pass
    try:
        if el.DesignOption is not None:
            pevne_vynechane["option"] += 1
            continue
    except Exception:
        pass
    cid = cat_id(el)
    typ = nazov_typu(el)
    zaznamy.append({"el": el, "cid": cid, "typ": typ,
                    "kluc": u"{}|{}".format(cid, typ)})

if len(zaznamy) < 2:
    if rozsah_vyber:
        forms.alert(u"Medzi označenými prvkami nie sú aspoň 2 konštrukcie na spojenie.\n\n"
                    u"Zruš výber, ak chceš spracovať celý aktívny pohľad.",
                    exitscript=True)
    forms.alert(u"V aktívnom pohľade nie sú konštrukcie na spojenie.\n\n"
                u"Otvor pohľad s modelom (pôdorys, rez, 3D) a skús znova.",
                exitscript=True)

# kategória -> typ (kľúč) -> [názov, počet]
typy_podla_kat = {}
for z in zaznamy:
    typy = typy_podla_kat.setdefault(z["cid"], {})
    zaznam_typu = typy.setdefault(z["kluc"], [z["typ"], 0])
    zaznam_typu[1] += 1


def nacitaj_prioritu(text):
    poradie = []
    for t in (text or u"").split(u";"):
        try:
            v = int(t)
        except ValueError:
            continue
        if v in POVOLENE_INTS and v not in poradie:
            poradie.append(v)
    for c in PREDVOLENE_INTS:
        if c not in poradie:
            poradie.append(c)
    return poradie


cfg = script.get_config()


def cfg_get(name, default):
    try:
        val = cfg.get_option(name, default)
        return default if val is None else val
    except Exception:
        return default


# =============================================================================
# 2. OKNO
# =============================================================================
class AutoJoinOkno(forms.WPFWindow):
    def __init__(self, xaml_file):
        forms.WPFWindow.__init__(self, xaml_file)
        self.result = None
        self.Title = u"AutoJoin – {}".format(view.Name)

        if rozsah_vyber:
            self.scope_tb.Text = (u"Spracujú sa označené prvky ({}). Pre celý aktívny "
                                  u"pohľad zruš výber a spusti znova.".format(len(zdroj)))
        else:
            self.scope_tb.Text = u"Spracuje sa aktívny pohľad: {}".format(view.Name)

        # 1. strom kategória -> typy
        self.vypnute_ulozene = set(k for k in cfg_get("vypnute_typy", u"").split(u";") if k)
        self.strom = []      # (rodič, [(cb, kľúč, počet)])
        for cid in PREDVOLENE_INTS:
            typy = typy_podla_kat.get(cid)
            if not typy:
                continue
            uzol = TreeViewItem()
            rodic = CheckBox()
            rodic.FontWeight = FontWeights.SemiBold
            rodic.Content = u"{} ({})".format(nazov_kategorie(cid),
                                             sum(v[1] for v in typy.values()))
            deti = []
            for kluc, (nazov, pocet) in sorted(typy.items(), key=lambda kv: kv[1][0].lower()):
                cb = CheckBox()
                cb.Content = u"{} ({})".format(nazov, pocet)
                cb.IsChecked = kluc not in self.vypnute_ulozene
                cb.Click += self._klik_dieta(rodic, deti)
                polozka = TreeViewItem()
                polozka.Header = cb
                uzol.Items.Add(polozka)
                deti.append((cb, kluc, pocet))
            rodic.Click += self._klik_rodic(rodic, deti)
            uzol.Header = rodic
            self.tree.Items.Add(uzol)
            self.strom.append((rodic, deti))
            self.stav_rodica(rodic, deti)

        # 2. priorita
        self.priorita = nacitaj_prioritu(cfg_get("priorita", u""))
        self.obnov_prioritu()

        # udalosti
        self.all_b.Click += lambda s, e: self.oznac_vsetky(True)
        self.none_b.Click += lambda s, e: self.oznac_vsetky(False)
        self.up_b.Click += lambda s, e: self.posun(-1)
        self.down_b.Click += lambda s, e: self.posun(1)
        self.reset_b.Click += self.predvolena_priorita
        self.start_b.Click += self.start
        self.cancel_b.Click += lambda s, e: self.Close()

        self.aktualizuj()

    # --- strom ----------------------------------------------------------
    @staticmethod
    def stav_rodica(rodic, deti):
        zapnute = sum(1 for cb, _, _ in deti if cb.IsChecked)
        if zapnute == 0:
            rodic.IsChecked = False
        elif zapnute == len(deti):
            rodic.IsChecked = True
        else:
            rodic.IsChecked = None      # čiastočne

    def _klik_rodic(self, rodic, deti):
        def handler(sender, args):
            stav = bool(rodic.IsChecked)
            rodic.IsChecked = stav
            for cb, _, _ in deti:
                cb.IsChecked = stav
            self.aktualizuj()
        return handler

    def _klik_dieta(self, rodic, deti):
        def handler(sender, args):
            self.stav_rodica(rodic, deti)
            self.aktualizuj()
        return handler

    def oznac_vsetky(self, stav):
        for rodic, deti in self.strom:
            for cb, _, _ in deti:
                cb.IsChecked = stav
            rodic.IsChecked = stav
        self.aktualizuj()

    def zapnute_kluce(self):
        return set(k for _, deti in self.strom for cb, k, _ in deti if cb.IsChecked)

    def aktualizuj(self):
        spolu = sum(p for _, deti in self.strom for cb, _, p in deti if cb.IsChecked)
        self.count_tb.Text = u"Prvkov na spracovanie: {}".format(spolu)

    # --- priorita -------------------------------------------------------
    def obnov_prioritu(self, vybrany=-1):
        self.priority_lb.Items.Clear()
        for i, cid in enumerate(self.priorita):
            self.priority_lb.Items.Add(u"{}. {}".format(i + 1, nazov_kategorie(cid)))
        self.priority_lb.SelectedIndex = vybrany

    def posun(self, smer):
        idx = self.priority_lb.SelectedIndex
        nove = idx + smer
        if idx < 0 or nove < 0 or nove >= len(self.priorita):
            return
        self.priorita[idx], self.priorita[nove] = self.priorita[nove], self.priorita[idx]
        self.obnov_prioritu(nove)

    def predvolena_priorita(self, sender=None, args=None):
        self.priorita = list(PREDVOLENE_INTS)
        self.obnov_prioritu()

    # --- štart ----------------------------------------------------------
    def start(self, sender, args):
        zapnute = self.zapnute_kluce()
        if sum(p for _, deti in self.strom for cb, _, p in deti if cb.IsChecked) < 2:
            forms.alert(u"Na spojenie treba aspoň 2 prvky. Zaškrtni viac konštrukcií.")
            return

        # odškrtnuté typy sa pamätajú aj pre typy, ktoré v tomto pohľade nie sú
        vsetky_tu = set(k for _, deti in self.strom for _, k, _ in deti)
        vypnute = (self.vypnute_ulozene - vsetky_tu) | (vsetky_tu - zapnute)
        try:
            cfg.set_option("vypnute_typy", u";".join(sorted(vypnute)))
            cfg.set_option("priorita", u";".join(str(c) for c in self.priorita))
            script.save_config()
        except Exception:
            pass

        self.result = {"zapnute": zapnute, "priorita": list(self.priorita)}
        self.Close()


okno = AutoJoinOkno(os.path.join(os.path.dirname(__file__), "ui.xaml"))
okno.ShowDialog()
nast = okno.result
if not nast:
    script.exit()

PRIORITA = dict((cid, i) for i, cid in enumerate(nast["priorita"]))

odskrtnute = 0
elements = []
skipped_owned = []
for z in zaznamy:
    if z["kluc"] not in nast["zapnute"]:
        odskrtnute += 1
        continue
    if is_editable(z["el"]):
        elements.append(z["el"])
    else:
        skipped_owned.append(z["el"].Id)

if len(elements) < 2:
    forms.alert(u"Po vynechaní prvkov obsadených iným používateľom ostalo "
                u"menej ako 2 prvky.", exitscript=True)


# =============================================================================
# 3. ANALÝZA (nič sa ešte nemení)
# =============================================================================
by_id = dict((eid_int(e.Id), e) for e in elements)
id_list = List[DB.ElementId]([e.Id for e in elements])
koncove = koncove_spoje_stien([e for e in elements if isinstance(e, DB.Wall)])

seen = set()
fix_ops = []
join_ops = []
pocet_prekryt = 0
pocet_dotyk = 0
existing_ok = 0
koncove_vynechane = 0
analysis_cancelled = False

with forms.ProgressBar(title=u"AutoJoin – hľadám prieniky a dotyky...", cancellable=True) as pb:
    total = len(elements)
    for i, el in enumerate(elements):
        if pb.cancelled:
            analysis_cancelled = True
            break
        if i % 10 == 0:
            pb.update_progress(i, total)

        own = eid_int(el.Id)

        # a) existujúce joiny – oprava poradia podľa priority
        try:
            joined_ids = DB.JoinGeometryUtils.GetJoinedElements(doc, el)
        except Exception:
            joined_ids = []
        for jid in joined_ids:
            oid = eid_int(jid)
            other = by_id.get(oid)
            if other is None:
                continue
            key = pair_key(own, oid)
            if key in seen:
                continue
            seen.add(key)
            cutter = desired_cutter(el, other)
            if cutter is None:
                existing_ok += 1
                continue
            cut = other if eid_int(cutter.Id) == own else el
            try:
                spravne = DB.JoinGeometryUtils.IsCuttingElementInJoin(doc, cutter, cut)
            except Exception:
                spravne = True
            if spravne:
                existing_ok += 1
            else:
                fix_ops.append(("fix", cutter, cut))

        # b) kandidáti podľa bounding boxu
        bb = el.get_BoundingBox(None)
        outline = DB.Outline(
            DB.XYZ(bb.Min.X - BB_TOLERANCE, bb.Min.Y - BB_TOLERANCE, bb.Min.Z - BB_TOLERANCE),
            DB.XYZ(bb.Max.X + BB_TOLERANCE, bb.Max.Y + BB_TOLERANCE, bb.Max.Z + BB_TOLERANCE)
        )
        try:
            bb_kandidati = list(DB.FilteredElementCollector(doc, id_list)
                                .WherePasses(DB.BoundingBoxIntersectsFilter(outline)))
        except Exception:
            continue

        kandidati = []
        for other in bb_kandidati:
            oid = eid_int(other.Id)
            if oid == own:
                continue
            key = pair_key(own, oid)
            if key in seen:
                continue
            seen.add(key)       # dvojica sa testuje len raz (test je symetrický)
            if key in koncove:
                koncove_vynechane += 1
                continue
            kandidati.append(other)
        if not kandidati:
            continue

        # c) prekrytie objemov
        prekryte = set()
        try:
            ids = List[DB.ElementId]([o.Id for o in kandidati])
            for o in DB.FilteredElementCollector(doc, ids) \
                    .WherePasses(DB.ElementIntersectsElementFilter(el)):
                prekryte.add(eid_int(o.Id))
        except Exception:
            pass

        # d) dotyk plochou
        zvysok = [o for o in kandidati if eid_int(o.Id) not in prekryte]
        dotyk = dotykajuce_sa(el, zvysok) if zvysok else set()

        for other in kandidati:
            oid = eid_int(other.Id)
            if oid in prekryte:
                pocet_prekryt += 1
                join_ops.append(("join", el, other))
            elif oid in dotyk:
                pocet_dotyk += 1
                join_ops.append(("join", el, other))

if analysis_cancelled:
    script.exit()

ops = fix_ops + join_ops

rozsah_text = u"označené prvky" if rozsah_vyber else u"aktívny pohľad"
if not ops:
    forms.alert(u"Nie je čo spojiť ani opraviť.\n\n"
                u"Existujúce joiny v správnom poradí: {}".format(existing_ok),
                exitscript=True)


# =============================================================================
# 4. SÚHRN PRED SPUSTENÍM
# =============================================================================
summary = [
    u"Pohľad: {}".format(view.Name),
    u"Rozsah: {}".format(rozsah_text),
    u"Prvkov na spracovanie: {}".format(len(elements)),
    u"",
    u"Nové joiny: {}  (prekrytie {}, dotyk {})".format(len(join_ops), pocet_prekryt, pocet_dotyk),
    u"Oprava poradia existujúcich joinov: {}".format(len(fix_ops)),
    u"Existujúce joiny v správnom poradí: {}".format(existing_ok),
    u"",
    u"Vynechané:",
    u"  – odškrtnuté typy: {}".format(odskrtnute),
    u"  – závesové steny: {}".format(pevne_vynechane["zavesova"]),
    u"  – zbúrané prvky: {}".format(pevne_vynechane["zburany"]),
    u"  – prvky v skupinách: {}".format(pevne_vynechane["skupina"]),
    u"  – prvky v design options: {}".format(pevne_vynechane["option"]),
    u"  – obsadené iným používateľom: {}".format(len(skipped_owned)),
    u"  – steny spojené na koncoch (Wall Join): {}".format(koncove_vynechane),
]

odpoved = forms.alert(u"\n".join(summary), title=u"AutoJoin – súhrn",
                      options=[u"Vykonať", u"Len report", u"Zrušiť"],
                      warn_icon=False)
if not odpoved or odpoved == u"Zrušiť":
    script.exit()
vykonat = odpoved == u"Vykonať"


# =============================================================================
# 5. VYKONANIE (dávky v jednej skupine = jedno Ctrl+Z)
# =============================================================================
pair_stats = {}       # "Kategória ↔ Kategória" -> {joined, switched, fixed}
failures = []         # (prvok1, prvok2, dôvod)
nedotykaju = []       # (prvok1, prvok2) – Revit hlásil, že sa nepretínajú -> vrátené
warnings = {}         # text -> [ElementId]
cancelled = False
done = 0


def pridaj_stat(a, b, kluc):
    s = pair_stats.setdefault(nazov_dvojice(a, b), {"joined": 0, "switched": 0, "fixed": 0})
    s[kluc] += 1


def accept(results, fc):
    for kind, a, b, reason in results:
        if kind == "failed":
            failures.append((a, b, reason))
        elif kind == "joined":
            pridaj_stat(a, b, "joined")
        elif kind == "switched":
            pridaj_stat(a, b, "joined")
            pridaj_stat(a, b, "switched")
        elif kind == "fixed":
            pridaj_stat(a, b, "fixed")
    for text, ids in fc.warnings:
        warnings.setdefault(text, []).extend(ids)


if vykonat:
    tg = DB.TransactionGroup(doc, u"AutoJoin – {}".format(view.Name))
    tg.Start()
    try:
        with forms.ProgressBar(title=u"AutoJoin – spájam prvky...", cancellable=True) as pb:
            total_ops = len(ops)
            for start in range(0, total_ops, BATCH_SIZE):
                if pb.cancelled:
                    cancelled = True
                    break
                pb.update_progress(start, total_ops)
                batch = ops[start:start + BATCH_SIZE]

                ok, results, fc = run_batch(batch)
                if ok:
                    accept(results, fc)
                else:
                    # dávka bola vrátená -> po jednom, aby sme našli problémový pár
                    for op in batch:
                        ok1, results1, fc1 = run_batch([op])
                        if ok1:
                            accept(results1, fc1)
                        elif fc1.disjoint and not fc1.errors:
                            nedotykaju.append((op[1], op[2]))
                        else:
                            reasons = sorted(set(t for t, _ in fc1.errors))
                            failures.append((op[1], op[2],
                                             u"; ".join(reasons) or u"Revit operáciu odmietol"))
                done = start + len(batch)
        tg.Assimilate()
    except Exception as ex:
        if tg.HasStarted() and not tg.HasEnded():
            tg.RollBack()
        forms.alert(u"AutoJoin zlyhal, všetky zmeny boli vrátené.\n\n{}".format(ex),
                    exitscript=True)
else:
    for kind, a, b in ops:
        pridaj_stat(a, b, "joined" if kind == "join" else "fixed")


# =============================================================================
# 6. REPORT
# =============================================================================
def linky_dvojice(a, b):
    return [output.linkify(a.Id, label(a)),
            output.linkify(b.Id, label(b)),
            output.linkify([a.Id, b.Id], u"oba")]


def sucet(kluc):
    return sum(s[kluc] for s in pair_stats.values())


output.print_md(u"# AutoJoin – {}".format(view.Name))
if not vykonat:
    output.print_md(u"**Len report – model nebol zmenený.**")
if cancelled:
    output.print_md(u"**Prerušené používateľom** – spracovaných {} z {} operácií. "
                    u"Spracovaná časť ostáva v modeli.".format(done, len(ops)))
output.print_md(u"Rozsah: **{}** | Prvkov: **{}** | Priorita: {}".format(
    rozsah_text, len(elements),
    u" > ".join(nazov_kategorie(c) for c in nast["priorita"])))

sumar = [[u"Nové joiny", sucet("joined")]]
if vykonat:
    sumar.append([u"z toho otočené poradie podľa priority", sucet("switched")])
sumar.append([u"Opravené poradie existujúcich joinov", sucet("fixed")])
sumar.append([u"Existujúce joiny v správnom poradí", existing_ok])
if vykonat:
    sumar.append([u"Nedotýkajú sa – vrátené", len(nedotykaju)])
    sumar.append([u"Neúspešné", len(failures)])
output.print_table(table_data=sumar, columns=[u"Výsledok", u"Počet"])

if pair_stats:
    if vykonat:
        rows = [[k, v["joined"], v["switched"], v["fixed"]]
                for k, v in sorted(pair_stats.items())]
        stlpce = [u"Dvojica", u"Nové joiny", u"Otočené poradie", u"Opravené poradie"]
    else:
        rows = [[k, v["joined"], v["fixed"]] for k, v in sorted(pair_stats.items())]
        stlpce = [u"Dvojica", u"Nové joiny", u"Oprava poradia"]
    output.print_table(table_data=rows,
                       title=u"Podľa kategórií" + (u"" if vykonat else u" (plán)"),
                       columns=stlpce)

if not vykonat:
    plan = []
    for kind, a, b in ops[:MAX_REPORT_ROWS]:
        if kind == "join":
            c = desired_cutter(a, b)
            reze = label(c) if c is not None else u"rozhodne Revit"
            akcia = u"spojiť"
        else:
            reze = label(a)
            akcia = u"otočiť poradie"
        plan.append(linky_dvojice(a, b) + [akcia, reze])
    output.print_table(table_data=plan,
                       title=u"Plánované operácie (klik = zobrazí prvok v modeli)",
                       columns=[u"Prvok 1", u"Prvok 2", u"Výber", u"Akcia", u"Reže"])
    if len(ops) > MAX_REPORT_ROWS:
        output.print_md(u"*… a ďalších {}*".format(len(ops) - MAX_REPORT_ROWS))

if failures:
    rows = [linky_dvojice(a, b) + [reason] for a, b, reason in failures[:MAX_REPORT_ROWS]]
    output.print_table(table_data=rows,
                       title=u"Neúspešné (klik = zobrazí prvok v modeli)",
                       columns=[u"Prvok 1", u"Prvok 2", u"Výber", u"Dôvod"])
    if len(failures) > MAX_REPORT_ROWS:
        output.print_md(u"*… a ďalších {}*".format(len(failures) - MAX_REPORT_ROWS))

if nedotykaju:
    rows = [linky_dvojice(a, b) for a, b in nedotykaju[:MAX_REPORT_ROWS]]
    output.print_table(table_data=rows,
                       title=u"Takmer sa dotýkajú, ale Revit ich nespojí – skontrolovať medzeru",
                       columns=[u"Prvok 1", u"Prvok 2", u"Výber"])

if warnings:
    rows = []
    for text, ids in sorted(warnings.items()):
        unique = list(dict((eid_int(i), i) for i in ids).values())
        rows.append([text, len(unique), output.linkify(unique, u"zobraziť")])
    output.print_table(table_data=rows,
                       title=u"Upozornenia Revitu (potlačené počas behu)",
                       columns=[u"Upozornenie", u"Prvkov", u"Výber"])

if skipped_owned:
    output.print_md(u"**Obsadené iným používateľom (nespracované):** {}".format(
        output.linkify(skipped_owned, u"{} prvkov".format(len(skipped_owned)))))

if vykonat:
    output.print_md(u"---\nCelú operáciu vrátiš jedným **Ctrl+Z**.")
