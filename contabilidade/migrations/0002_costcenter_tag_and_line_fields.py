from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('contabilidade', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='CostCenter',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=20, unique=True, verbose_name='Código')),
                ('name', models.CharField(max_length=120, verbose_name='Nome')),
                ('is_active', models.BooleanField(default=True, verbose_name='Ativo')),
            ],
            options={'verbose_name': 'Centro de Custo', 'verbose_name_plural': 'Centros de Custo', 'ordering': ['code']},
        ),
        migrations.CreateModel(
            name='Tag',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=50, unique=True, verbose_name='Nome')),
            ],
            options={'verbose_name': 'Tag', 'verbose_name_plural': 'Tags', 'ordering': ['name']},
        ),
        migrations.AddField(
            model_name='journalline',
            name='cost_center',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='contabilidade.costcenter', verbose_name='Centro de Custo'),
        ),
        migrations.AddField(
            model_name='journalline',
            name='tags',
            field=models.ManyToManyField(blank=True, to='contabilidade.tag', verbose_name='Tags'),
        ),
    ]

