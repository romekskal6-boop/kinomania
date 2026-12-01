from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts', '0012_booking_hold_expiry')]
    operations = [
        migrations.CreateModel(name='BookingRefund', fields=[
            ('id', models.BigAutoField(primary_key=True, serialize=False)),
            ('amount', models.DecimalField(max_digits=8, decimal_places=2)),
            ('reason', models.CharField(blank=True, max_length=255)),
            ('created_at', models.DateTimeField(auto_now_add=True)),
            ('booking', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='refund', to='accounts.rezerwacja')),
            ('payment', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='refund', to='accounts.payment')),
        ])
    ]
