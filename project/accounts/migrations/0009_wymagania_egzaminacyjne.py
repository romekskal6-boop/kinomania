from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("accounts", "0008_loyalty_voucher_benefits")]
    operations = [
        migrations.CreateModel(name="Aktor", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("imie", models.CharField(max_length=100)), ("nazwisko", models.CharField(max_length=100)), ("zdjecie", models.ImageField(blank=True, upload_to="aktorzy/"))]),
        migrations.CreateModel(name="Rezyser", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("imie", models.CharField(max_length=100)), ("nazwisko", models.CharField(max_length=100)), ("zdjecie", models.ImageField(blank=True, upload_to="rezyserzy/"))]),
        migrations.CreateModel(name="Gatunek", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("nazwa", models.CharField(max_length=100, unique=True))], options={"ordering": ["nazwa"], "verbose_name_plural": "Gatunki"}),
        migrations.AddField(model_name="film", name="aktorzy", field=models.ManyToManyField(blank=True, related_name="filmy", to="accounts.aktor")),
        migrations.AddField(model_name="film", name="gatunki", field=models.ManyToManyField(blank=True, related_name="filmy", to="accounts.gatunek")),
        migrations.AddField(model_name="film", name="rezyser", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="filmy", to="accounts.rezyser")),
        migrations.AddField(model_name="seans", name="cena", field=models.DecimalField(decimal_places=2, default=25, max_digits=7)),
        migrations.AddField(model_name="rezerwacja", name="ilosc_miejsc", field=models.PositiveIntegerField(default=1)),
        migrations.AddField(model_name="rezerwacja", name="status", field=models.CharField(choices=[("ACTIVE", "Aktywna"), ("CANCELLED", "Anulowana")], default="ACTIVE", max_length=12)),
    ]
