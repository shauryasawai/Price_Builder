"""Load products into the database.

By default this reads the bundled data/products.json (already extracted from
the COGS workbook). You can also point it at a fresh COGS .xlsx file:

    python manage.py load_cogs
    python manage.py load_cogs --xlsx "/path/to/COGS 15 Jun.xlsx"

Column mapping for the .xlsx path: A=Category, B=Product name, C=Subcategory
(Product Category), G=COGS.
"""
import json

from django.conf import settings
from django.core.management.base import BaseCommand

from pricing.models import Product
from pricing.mrp_map import mrp_for


def _to_num(value):
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


class Command(BaseCommand):
    help = "Load products from products.json or a COGS .xlsx file."

    def add_arguments(self, parser):
        parser.add_argument("--xlsx", type=str, default=None,
                            help="Path to a COGS .xlsx file to import.")

    def handle(self, *args, **options):
        Product.objects.all().delete()

        if options["xlsx"]:
            rows = self._read_xlsx(options["xlsx"])
        else:
            with open(settings.PRODUCTS_JSON, "r", encoding="utf-8") as fh:
                rows = json.load(fh)

        objs = [
            Product(
                category=r["category"],
                subcategory=r["subcategory"],
                name=r["name"],
                cogs=r["cogs"],
                weight=r.get("weight", 0.0) or 0.0,
                gst=r.get("gst", 0.18) or 0.18,
                mrp=(r.get("mrp") or mrp_for(r.get("subcategory", ""), r.get("example", ""))),
                variants=r.get("variants", 1) or 1,
                example=r.get("example", "") or "",
                matched_family=r.get("matched_family", "") or "",
            )
            for r in rows
        ]
        Product.objects.bulk_create(objs, batch_size=500)
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(objs)} products."))

    def _read_xlsx(self, path):
        import openpyxl

        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb["COGS"] if "COGS" in wb.sheetnames else wb.active
        rows = []
        for r in range(2, ws.max_row + 1):
            cat = ws.cell(row=r, column=1).value
            name = ws.cell(row=r, column=2).value
            sub = ws.cell(row=r, column=3).value
            cogs = _to_num(ws.cell(row=r, column=7).value)  # column G
            if not name:
                continue
            rows.append({
                "category": (str(cat).strip() if cat else "Uncategorized"),
                "subcategory": (str(sub).strip() if sub else "Other"),
                "name": str(name).strip(),
                "cogs": round(cogs, 2),
            })
        return rows
