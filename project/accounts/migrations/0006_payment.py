from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts', '0005_filmextra_poster_url')]
    operations = [migrations.CreateModel(name='Payment', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('method', models.CharField(choices=[('card','Karta płatnicza'),('blik','BLIK')],max_length=12)),('amount',models.DecimalField(decimal_places=2,max_digits=8)),('paid_at',models.DateTimeField(auto_now_add=True)),('reference',models.CharField(max_length=32,unique=True)),('booking',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name='payment',to='accounts.rezerwacja'))])]
