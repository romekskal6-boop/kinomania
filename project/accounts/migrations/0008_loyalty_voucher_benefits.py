from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings

class Migration(migrations.Migration):
    dependencies=[('accounts','0007_shop'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name='LoyaltyWallet',fields=[('id',models.BigAutoField(primary_key=True,serialize=False)),('points',models.PositiveIntegerField(default=0)),('user',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name='kinomania_wallet',to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name='Voucher',fields=[('id',models.BigAutoField(primary_key=True,serialize=False)),('code',models.CharField(max_length=32,unique=True)),('value',models.DecimalField(decimal_places=2,max_digits=8)),('active',models.BooleanField(default=True)),('used_by',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),('used_at',models.DateTimeField(blank=True,null=True))]),
        migrations.CreateModel(name='BookingBenefit',fields=[('id',models.BigAutoField(primary_key=True,serialize=False)),('ticket_type',models.CharField(choices=[('normal','Normalny'),('reduced','Ulgowy'),('student','Studencki'),('vip','VIP'),('family','Rodzinny')],default='normal',max_length=12)),('points_used',models.PositiveIntegerField(default=0)),('points_earned',models.PositiveIntegerField(default=0)),('discount',models.DecimalField(decimal_places=2,default=0,max_digits=8)),('booking',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name='benefit',to='accounts.rezerwacja')),('voucher',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to='accounts.voucher'))])]
