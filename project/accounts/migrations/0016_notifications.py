from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts', '0015_support_center'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='NotificationPreference', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('purchases', models.BooleanField(default=True)), ('refunds', models.BooleanField(default=True)), ('support', models.BooleanField(default=True)), ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='notification_preferences', to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name='UserNotification', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('kind', models.CharField(choices=[('purchase','Zakup biletu'),('refund','Zwrot'),('support','Obsługa klienta')], max_length=16)), ('title', models.CharField(max_length=180)), ('body', models.CharField(blank=True, max_length=500)), ('link', models.CharField(blank=True, max_length=200)), ('created_at', models.DateTimeField(auto_now_add=True)), ('read_at', models.DateTimeField(blank=True, null=True)), ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='notifications', to=settings.AUTH_USER_MODEL))], options={'ordering':['-created_at','-pk']}),
    ]
