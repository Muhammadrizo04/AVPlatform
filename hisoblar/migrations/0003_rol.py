from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("hisoblar", "0002_profil_hamma_filial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Rol",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kod", models.SlugField(unique=True)),
                ("nomi", models.CharField(max_length=100, unique=True)),
                ("tizim", models.BooleanField(default=False)),
                ("huquqlar", models.JSONField(blank=True, default=list)),
                ("yaratildi", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["pk"], "verbose_name": "rol", "verbose_name_plural": "rollar"},
        ),
    ]
