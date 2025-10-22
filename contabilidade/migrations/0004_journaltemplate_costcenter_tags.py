from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('contabilidade', '0003_journaltemplate'),
    ]

    operations = [
        migrations.AddField(
            model_name='journaltemplate',
            name='cost_center',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='contabilidade.costcenter', verbose_name='Centro de Custo Padrão'),
        ),
        migrations.AddField(
            model_name='journaltemplate',
            name='tags',
            field=models.ManyToManyField(blank=True, to='contabilidade.tag', verbose_name='Tags Padrão'),
        ),
    ]

