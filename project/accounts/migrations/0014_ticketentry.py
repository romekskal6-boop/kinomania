from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts','0013_booking_refund'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name='TicketEntry', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('checked_at', models.DateTimeField(auto_now_add=True)), ('booking', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='entry', to='accounts.rezerwacja')), ('payment', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='accounts.payment')), ('checked_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='checked_entries', to=settings.AUTH_USER_MODEL))])]
