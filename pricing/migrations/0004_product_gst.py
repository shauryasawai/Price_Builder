from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("pricing", "0003_product_matched_family"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="gst",
            field=models.FloatField(default=0.18),
        ),
    ]
