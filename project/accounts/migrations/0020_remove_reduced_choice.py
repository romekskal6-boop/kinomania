from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [('accounts','0019_reminder_delivery')]
    operations = [migrations.AlterField(model_name='bookingbenefit',name='ticket_type',field=models.CharField(max_length=12,choices=[('normal','Normalny'),('student','Studencki'),('vip','VIP'),('family','Rodzinny')],default='normal'))]
