"""Rebuild the product catalogue from a COGS workbook.

Given a COGS .xlsx, this dedups by (subcategory, COGS), then enriches each
product with weight (Item Master + Product Master), GST (Product Master) and
MRP (product_pricing via mrp_map) — the same logic used to build products.json.
Reference files live in <BASE_DIR>/data/.
"""
import os, re, csv, difflib
from collections import defaultdict, Counter

from django.conf import settings

try:
    from pricing.mrp_map import mrp_for
except Exception:
    def mrp_for(a, b=""):
        return 0

DATA = os.path.join(settings.BASE_DIR, "data")

_DROP = {'frido','arcatron','ultimate','pro','classic','plus','core','the','and','for','with','of','a',
    'size','men','mens','women','womens','kids','black','grey','gray','blue','pink','white',
    'tan','brown','beige','green','cyan','lilly','pad','charcoal','charcol','mocha','auburn','l','m','s','xl','xs'}

def _toks(s):
    s = str(s or "").lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return [t for t in s.split() if t and t not in _DROP and len(t) > 1]

def _is_acc(s):
    sl = str(s or "").lower()
    return any(w in sl for w in ("cover", "case", "cloth"))

def _num(v):
    if v is None: return 0.0
    if isinstance(v, (int, float)): return float(v)
    s = str(v).replace(",", "").strip()
    try: return float(s)
    except ValueError: return 0.0

# ---- Item Master weight families ----
def _load_item_master():
    import openpyxl
    path = os.path.join(DATA, "item_master.xlsx")
    fam_w = defaultdict(list)
    if os.path.exists(path):
        ws = openpyxl.load_workbook(path, data_only=True)["Sheet1"]
        for r in range(2, ws.max_row + 1):
            sub = ws.cell(row=r, column=3).value
            g = ws.cell(row=r, column=7).value
            if sub and isinstance(g, (int, float)) and g > 0:
                fam_w[str(sub).strip()].append(float(g))
    weight = {k: Counter(round(x, 4) for x in v).most_common(1)[0][0] for k, v in fam_w.items()}
    tok = {k: set(_toks(k)) for k in weight}
    acc = {k: _is_acc(k) for k in weight}
    return weight, tok, acc

_OVERRIDE = {
    'frido 3d posture plus ergonomic chair': '3DPP Ergonomic Chair',
    'frido aeromesh ergo chair black': 'AeroMesh Ergo Chair',
    'frido aeromesh ergo chair grey': 'AeroMesh Ergo Chair',
    'aeromesh classic- without headrest': 'AeroMesh Ergo Classic Chair',
    'frido aeromesh classic- with headrest': 'AeroMesh Ergo Classic Chair With Headrest',
    'frido glide ergo chair': 'Glide Ergo chair',
    'frido standing desk converter': 'Standing Desk Converter',
    'frido school shoe': 'School Shoes',
    'frido nasal strips': 'Nasal Strip',
    'frido shower chair curve': 'Frido U shaped Shower Chair',
}

def _best_family(cand_t, cand_n, ca, fams, tok, acc):
    bb, bs = None, 0.0
    for fk in fams:
        ft = tok[fk]
        if not ft: continue
        inter = len(cand_t & ft)
        if inter == 0: continue
        jac = inter / len(cand_t | ft)
        seq = difflib.SequenceMatcher(None, cand_n, " ".join(sorted(ft))).ratio()
        sc = 0.6 * jac + 0.4 * seq
        if ft <= cand_t: sc += 0.2
        if cand_t <= ft: sc += 0.1
        if ca and not acc[fk]: sc -= 0.5
        if (not ca) and acc[fk]: sc -= 0.25
        if sc > bs: bs, bb = sc, fk
    return bb, bs

def _match_weight(subcat, example, weight, tok, acc):
    ns = str(subcat).lower().strip()
    if ns in _OVERRIDE:
        f = _OVERRIDE[ns]
        return weight.get(f, 0.0), f
    fams = list(weight.keys())
    ca = _is_acc(subcat) or _is_acc(example)
    bw, bf, bs = 0.0, None, 0.0
    for cand in (subcat, example):
        ct = set(_toks(cand))
        if not ct: continue
        for fk in fams:
            if tok[fk] == ct and acc[fk] == ca:
                return weight[fk], fk
        b, s = _best_family(ct, " ".join(sorted(ct)), ca, fams, tok, acc)
        if not b: continue
        if (s >= 0.62 or (s >= 0.5 and tok[b] <= ct and len(tok[b]) >= 2 and acc[b] == ca)) and s > bs:
            bw, bf, bs = weight[b], b, s
    return bw, bf

# ---- Product Master: gst + volumetric weight fallback ----
def _load_product_master():
    path = os.path.join(DATA, "product_master.csv")
    fam_gst = defaultdict(Counter)
    fam_vw = defaultdict(list)
    keys_tok = {}
    if os.path.exists(path):
        rows = list(csv.reader(open(path, encoding="utf-8-sig", errors="replace")))
        for r in rows[1:]:
            if len(r) <= 35: continue
            g = str(r[35]).replace("%", "").strip()
            try: g = float(g) / 100.0
            except ValueError: g = None
            vw = _num(r[31])
            for ci in (5, 4, 16):   # Model Name, Sub-Category, Name
                key = str(r[ci]).strip()
                if not key: continue
                if g is not None: fam_gst[key][g] += 1
                if vw and vw > 0: fam_vw[key].append(round(vw, 4))
        for k in set(list(fam_gst) + list(fam_vw)):
            keys_tok[k] = set(_toks(k))
    return fam_gst, fam_vw, keys_tok

def _snap_gst(g):
    if g is None: return 0.18, False
    if abs(g - 0.05) < 1e-6: return 0.05, True
    return 0.18, True

def _pm_match(subcat, example, fam_gst, fam_vw, keys_tok):
    keys = list(keys_tok.keys())
    ca = _is_acc(subcat) or _is_acc(example)
    best = None; bs = 0.0
    for cand in (subcat, example):
        ct = set(_toks(cand))
        if not ct: continue
        for k in keys:
            if keys_tok[k] == ct:
                return k
        b, s = _best_family(ct, " ".join(sorted(ct)), ca,
                            keys, keys_tok, {k: _is_acc(k) for k in keys})
        if b and (s >= 0.6 or (s >= 0.5 and keys_tok[b] <= ct and len(keys_tok[b]) >= 2)) and s > bs:
            best, bs = b, s
    return best


def build_products(cogs_path):
    import openpyxl
    weight, wtok, wacc = _load_item_master()
    fam_gst, fam_vw, pm_tok = _load_product_master()

    wb = openpyxl.load_workbook(cogs_path, data_only=True)
    ws = wb["COGS"] if "COGS" in wb.sheetnames else wb.active
    groups = {}
    for r in range(2, ws.max_row + 1):
        cat = ws.cell(row=r, column=1).value
        name = ws.cell(row=r, column=2).value
        sub = ws.cell(row=r, column=3).value
        cogs = round(_num(ws.cell(row=r, column=7).value), 2)
        if not name: continue
        cat = str(cat).strip() if cat else "Uncategorized"
        sub = str(sub).strip() if sub else "Other"
        name = str(name).strip()
        key = (sub, cogs)
        g = groups.setdefault(key, {"category": Counter(), "subcategory": sub,
                                    "cogs": cogs, "names": []})
        g["names"].append(name)
        g["category"][cat] += 1

    products = []
    for i, (key, g) in enumerate(sorted(groups.items()), 1):
        ex = sorted(g["names"], key=len)[0]
        sub = g["subcategory"]
        cat = g["category"].most_common(1)[0][0]
        w, fam = _match_weight(sub, ex, weight, wtok, wacc)
        # GST + weight fallback from Product Master
        pmk = _pm_match(sub, ex, fam_gst, fam_vw, pm_tok)
        gst, _ = _snap_gst(fam_gst[pmk].most_common(1)[0][0] if pmk and fam_gst.get(pmk) else None)
        if (not w) and pmk and fam_vw.get(pmk):
            w = Counter(fam_vw[pmk]).most_common(1)[0][0]
            fam = fam or pmk
        products.append({
            "id": i, "category": cat, "subcategory": sub, "name": sub,
            "cogs": g["cogs"], "weight": round(w, 4), "gst": gst,
            "variants": len(g["names"]), "example": ex,
            "matched_family": fam or "",
            "mrp": mrp_for(sub, ex) or 0,
        })
    return products
