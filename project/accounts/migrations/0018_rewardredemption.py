from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts', '0017_promotions'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name='RewardRedemption', fields=[
        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
        ('points_spent', models.PositiveIntegerField()),
        ('created_at', models.DateTimeField(auto_now_add=True)),
        ('user', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='reward_redemptions', to=settings.AUTH_USER_MODEL)),
        ('voucher', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, to='accounts.voucher')),
    ])]
