import json
import os

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from .auth import login_required
from .models import Product

# Default global assumptions taken from the GT/MT Pricing Calibration workbook
# (column DI). All values that drive the pricing formula live here so the
# front end can render them as adjustable controls.
DEFAULT_ASSUMPTIONS = {
    "direct_labour_pct": 0.0,   # DI5 (0 because COGS column G already includes direct expense)
    "logistics_rate": 12.0,     # DI8  -> Forward logistics = weight (kg) x rate
    "selling_incentives_pct": 0.02,  # DI10 (% of SP)
    "travelling_pct": 0.05,     # DI11 (% of SP)
    "employee_pct": 0.12,       # DI13 (% of SP)
    "office_pct": 0.02,         # DI14 (% of SP)
    "pg_finance_pct": 0.02,     # DI15 (% of SP)
    "ebitda_pct": 0.10,         # row 17 (% of SP)
    "gst_pct": 0.18,            # row 21
    "round_to": 10,             # MROUND(...,10)
}


def _load_products():
    """Return products from the DB, falling back to the bundled JSON file.

    Falls back whenever the DB is empty OR not yet migrated, so the app works
    even before `manage.py migrate` / `load_cogs` have been run.
    """
    try:
        qs = list(Product.objects.all())
        if qs:
            return [
                {
                    "id": p.id,
                    "category": p.category,
                    "subcategory": p.subcategory,
                    "name": p.name,
                    "cogs": p.cogs,
                    "weight": p.weight,
                    "gst": p.gst,
                    "mrp": p.mrp,
                    "variants": p.variants,
                    "example": p.example,
                    "matched_family": p.matched_family,
                }
                for p in qs
            ]
    except Exception:
        pass  # table missing / DB not ready -> use JSON fallback below
    try:
        with open(settings.PRODUCTS_JSON, "r", encoding="utf-8") as fh:
            products = json.load(fh)
        from .mrp_map import mrp_for
        for p in products:
            if not p.get("mrp"):
                p["mrp"] = mrp_for(p.get("subcategory", ""), p.get("example", ""))
        return products
    except FileNotFoundError:
        return []


@login_required
def index(request):
    products = _load_products()
    categories = {}
    for p in products:
        categories.setdefault(p["category"], set()).add(p["subcategory"])
    categories = {c: sorted(subs) for c, subs in sorted(categories.items())}

    context = {
        # Passed as raw objects; the template's |json_script handles encoding.
        "products": products,
        "categories": categories,
        "assumptions": DEFAULT_ASSUMPTIONS,
        "product_count": len(products),
    }
    return render(request, "pricing/index.html", context)


@login_required
def products_api(request):
    return JsonResponse(
        {"products": _load_products(), "assumptions": DEFAULT_ASSUMPTIONS}
    )


@login_required
@require_POST
def upload_cogs(request):
    """Accept a new COGS .xlsx, rebuild the catalogue (existing rows refreshed,
    new products added), and persist to the DB + products.json."""
    f = request.FILES.get("file")
    if not f:
        return JsonResponse({"ok": False, "error": "No file received."}, status=400)
    if not f.name.lower().endswith((".xlsx", ".xls")):
        return JsonResponse({"ok": False, "error": "Please upload an .xlsx COGS file."}, status=400)

    # Writable storage is required to persist an upload. Serverless hosts
    # (e.g. Vercel) have a read-only filesystem, so save to a temp dir there.
    import tempfile
    data_dir = os.path.join(settings.BASE_DIR, "data")
    try:
        os.makedirs(data_dir, exist_ok=True)
        dest = os.path.join(data_dir, "cogs_current.xlsx")
        with open(dest, "wb") as out:
            for chunk in f.chunks():
                out.write(chunk)
    except OSError:
        dest = os.path.join(tempfile.gettempdir(), "cogs_upload.xlsx")
        with open(dest, "wb") as out:
            for chunk in f.chunks():
                out.write(chunk)

    try:
        from .cogs_pipeline import build_products
        products = build_products(dest)
    except Exception as exc:
        return JsonResponse({"ok": False, "error": f"Could not parse COGS: {exc}"}, status=400)

    if not products:
        return JsonResponse({"ok": False, "error": "No products found in the file."}, status=400)

    # Count what's new (by subcategory + cogs) vs the current catalogue
    try:
        old_keys = {(p.subcategory, round(p.cogs, 2)) for p in Product.objects.all()}
    except Exception:
        old_keys = set()
    new_keys = {(p["subcategory"], round(p["cogs"], 2)) for p in products}
    added = len(new_keys - old_keys)

    # Rebuild the table from the new COGS (requires a writable database)
    try:
        Product.objects.all().delete()
        Product.objects.bulk_create([
            Product(
                category=p["category"], subcategory=p["subcategory"], name=p["name"],
                cogs=p["cogs"], weight=p.get("weight", 0) or 0, gst=p.get("gst", 0.18) or 0.18,
                mrp=p.get("mrp", 0) or 0, variants=p.get("variants", 1) or 1,
                example=p.get("example", "") or "", matched_family=p.get("matched_family", "") or "",
            ) for p in products
        ], batch_size=500)
    except Exception:
        return JsonResponse({"ok": False, "error": "This deployment is read-only — "
                             "COGS updates are only available on the local/persistent instance."},
                            status=400)

    # Persist products.json so the JSON fallback stays in sync
    try:
        with open(settings.PRODUCTS_JSON, "w", encoding="utf-8") as fh:
            json.dump(products, fh, indent=1)
    except Exception:
        pass

    return JsonResponse({"ok": True, "total": len(products), "added": added,
                         "updated": len(products) - added})
