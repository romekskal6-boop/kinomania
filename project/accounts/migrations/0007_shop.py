from django.db import migrations, models
import django.db.models.deletion
class Migration(migrations.Migration):
    dependencies=[('accounts','0006_payment')]
    operations=[
      migrations.CreateModel(name='ShopProduct',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('category',models.CharField(choices=[('bar','Bar kinowy'),('merch','Merch filmowy')],max_length=12)),('name',models.CharField(max_length=120)),('description',models.TextField(blank=True)),('price',models.DecimalField(max_digits=8,decimal_places=2)),('emoji',models.CharField(default='🍿',max_length=12)),('active',models.BooleanField(default=True)),('stock',models.PositiveIntegerField(default=100))]),
      migrations.CreateModel(name='OrderItem',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('quantity',models.PositiveIntegerField(default=1)),('unit_price',models.DecimalField(max_digits=8,decimal_places=2)),('booking',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='extras',to='accounts.rezerwacja')),('product',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to='accounts.shopproduct'))])
    ]
