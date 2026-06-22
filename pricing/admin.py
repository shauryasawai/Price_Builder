from django.contrib import admin
from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "subcategory", "cogs")
    list_filter = ("category", "subcategory")
    search_fields = ("name", "category", "subcategory")
