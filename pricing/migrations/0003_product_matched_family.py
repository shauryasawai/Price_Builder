from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("pricing", "0002_product_weight_variants_example"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="matched_family",
            field=models.CharField(blank=True, default="", max_length=200),
        ),
    ]
