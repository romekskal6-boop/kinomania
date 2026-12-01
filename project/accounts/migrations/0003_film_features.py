from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts','0002_alter_seans_sala'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='FilmExtra', fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('tmdb_id',models.PositiveIntegerField(blank=True,null=True,unique=True)),('genre',models.CharField(blank=True,max_length=160)),('runtime',models.PositiveIntegerField(blank=True,null=True)),('backdrop_url',models.URLField(blank=True)),('trailer_key',models.CharField(blank=True,max_length=30)),('cast',models.TextField(blank=True)),('tmdb_rating',models.FloatField(blank=True,null=True)),('film',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name='extra',to='accounts.film'))]),
        migrations.CreateModel(name='FilmInteraction', fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('favorite',models.BooleanField(default=False)),('watchlist',models.BooleanField(default=False)),('rating',models.PositiveSmallIntegerField(blank=True,null=True)),('review',models.TextField(blank=True)),('updated_at',models.DateTimeField(auto_now=True)),('film',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='interactions',to='accounts.film')),('user',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='film_interactions',to=settings.AUTH_USER_MODEL))]),
        migrations.AddConstraint(model_name='filminteraction',constraint=models.UniqueConstraint(fields=('user','film'),name='unique_film_user_interaction')),
        migrations.AddConstraint(model_name='filminteraction',constraint=models.CheckConstraint(condition=models.Q(rating__gte=1,rating__lte=10)|models.Q(rating__isnull=True),name='rating_between_1_and_10')),
    ]
