from django.db import models


class Product(models.Model):
    """A sellable product loaded from the COGS workbook.

    `cogs` corresponds to column G (COGS) of the COGS sheet and is used as the
    full base cost ("Total cost for Gross Profit") in the pricing model.
    """

    category = models.CharField(max_length=120, db_index=True)
    subcategory = models.CharField(max_length=200, db_index=True)
    name = models.CharField(max_length=300)
    cogs = models.FloatField(default=0.0)
    weight = models.FloatField(default=0.0)        # Vol. weight (kg) from Item Master / Product Master
    gst = models.FloatField(default=0.18)          # per-product GST rate (0.05 or 0.18) from Product Master
    mrp = models.FloatField(default=0.0)           # MRP = Selling Price (MSP) from product_pricing.xlsx
    variants = models.IntegerField(default=1)      # # of SKUs collapsed into this row
    example = models.CharField(max_length=300, blank=True, default="")  # a sample SKU name
    matched_family = models.CharField(max_length=200, blank=True, default="")  # Item Master family the weight came from

    class Meta:
        ordering = ["category", "subcategory", "name"]

    def __str__(self):
        return f"{self.name} ({self.category})"
