from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('accounts', '0014_ticketentry'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.AddField(model_name='contactmessage', name='user', field=models.ForeignKey(to=settings.AUTH_USER_MODEL, related_name='support_tickets', on_delete=django.db.models.deletion.SET_NULL, null=True, blank=True)),
        migrations.AddField(model_name='contactmessage', name='status', field=models.CharField(max_length=16, default='NEW', db_index=True, choices=[('NEW','Nowe'),('IN_PROGRESS','W trakcie'),('ANSWERED','Odpowiedziane'),('CLOSED','Zamknięte')])),
        migrations.AddField(model_name='contactmessage', name='updated_at', field=models.DateTimeField(auto_now=True)),
        migrations.CreateModel(name='SupportReply', fields=[
            ('id', models.BigAutoField(primary_key=True, serialize=False, auto_created=True, verbose_name='ID')),
            ('body', models.TextField(max_length=5000)),
            ('created_at', models.DateTimeField(auto_now_add=True)),
            ('author', models.ForeignKey(to=settings.AUTH_USER_MODEL, on_delete=django.db.models.deletion.PROTECT, related_name='support_replies')),
            ('ticket', models.ForeignKey(to='accounts.contactmessage', on_delete=django.db.models.deletion.CASCADE, related_name='replies')),
        ], options={'ordering': ['created_at', 'pk']}),
    ]
