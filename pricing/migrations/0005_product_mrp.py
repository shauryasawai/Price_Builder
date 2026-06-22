from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("pricing", "0004_product_gst"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="mrp",
            field=models.FloatField(default=0.0),
        ),
    ]
