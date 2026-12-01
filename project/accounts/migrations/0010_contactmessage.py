from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('accounts', '0009_wymagania_egzaminacyjne')]
    operations = [migrations.CreateModel(name='ContactMessage',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('name',models.CharField(max_length=120)),('email',models.EmailField(max_length=254)),('topic',models.CharField(max_length=120)),('message',models.TextField()),('created_at',models.DateTimeField(auto_now_add=True)),('resolved',models.BooleanField(default=False))])]
