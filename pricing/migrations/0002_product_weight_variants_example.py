from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("pricing", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="weight",
            field=models.FloatField(default=0.0),
        ),
        migrations.AddField(
            model_name="product",
            name="variants",
            field=models.IntegerField(default=1),
        ),
        migrations.AddField(
            model_name="product",
            name="example",
            field=models.CharField(blank=True, default="", max_length=300),
        ),
    ]
