from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings

class Migration(migrations.Migration):
    dependencies = [('accounts','0016_notifications'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Promotion', fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('code',models.CharField(max_length=32,unique=True)),('name',models.CharField(max_length=120)),('discount_type',models.CharField(choices=[('PERCENT','Procent'),('AMOUNT','Kwota')],max_length=8)),('value',models.DecimalField(decimal_places=2,max_digits=8)),('starts_at',models.DateTimeField()),('ends_at',models.DateTimeField()),('usage_limit',models.PositiveIntegerField(default=100)),('uses',models.PositiveIntegerField(default=0)),('active',models.BooleanField(default=True))]),
        migrations.CreateModel(name='PromotionRedemption', fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('amount',models.DecimalField(decimal_places=2,max_digits=8)),('created_at',models.DateTimeField(auto_now_add=True)),('booking',models.OneToOneField(on_delete=django.db.models.deletion.PROTECT,related_name='promotion_redemption',to='accounts.rezerwacja')),('promotion',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='redemptions',to='accounts.promotion')),('user',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL))]),
    ]
