from django.db import migrations, models
import django.db.models.deletion

def backfill(apps,schema_editor):
    Claim=apps.get_model('accounts','SeatClaim')
    Booked=apps.get_model('accounts','RezerwowaneMiejsce')
    for item in Booked.objects.select_related('rezerwacja').order_by('pk').iterator():
        Claim.objects.get_or_create(seans_id=item.rezerwacja.seans_id,miejsce_id=item.miejsce_id,defaults={'rezerwacja_id':item.rezerwacja_id})
class Migration(migrations.Migration):
    dependencies=[('accounts','0003_film_features')]
    operations=[migrations.CreateModel(name='SeatClaim',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('miejsce',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to='accounts.miejsce')),('rezerwacja',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='seat_claims',to='accounts.rezerwacja')),('seans',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='seat_claims',to='accounts.seans'))]),migrations.RunPython(backfill,migrations.RunPython.noop),migrations.AddConstraint(model_name='seatclaim',constraint=models.UniqueConstraint(fields=('seans','miejsce'),name='unique_seat_per_screening'))]
