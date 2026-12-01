from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts', '0018_rewardredemption')]
    operations = [
        migrations.AddField(model_name='notificationpreference', name='reminders', field=models.BooleanField(default=True)),
        migrations.CreateModel(name='ReminderDelivery', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('email_sent_at', models.DateTimeField(blank=True, null=True)),
            ('attempts', models.PositiveIntegerField(default=0)),
            ('last_error', models.TextField(blank=True)),
            ('created_at', models.DateTimeField(auto_now_add=True)),
            ('booking', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='reminder_delivery', to='accounts.rezerwacja')),
            ('notification', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='accounts.usernotification')),
        ]),
    ]
