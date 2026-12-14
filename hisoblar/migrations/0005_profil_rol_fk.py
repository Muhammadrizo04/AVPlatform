import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("hisoblar", "0004_rollar_malumot"),
    ]

    operations = [
        migrations.AlterField(
            model_name="profil",
            name="rol",
            field=models.ForeignKey(
                db_column="rol",
                default="revizor",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="profillar",
                to="hisoblar.rol",
                to_field="kod",
            ),
        ),
    ]
