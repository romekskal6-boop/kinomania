from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("accounts", "0011_newslettersubscription")]
    operations = [migrations.AddField(model_name="rezerwacja", name="hold_expires_at", field=models.DateTimeField(blank=True, null=True, db_index=True, verbose_name="Ważność blokady miejsc"))]
