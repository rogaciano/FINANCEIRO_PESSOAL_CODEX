from django.db import migrations, models
import django.core.validators
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('contabilidade', '0004_journaltemplate_costcenter_tags'),
    ]

    operations = [
        migrations.AddField(
            model_name='journalentry',
            name='competencia',
            field=models.CharField(
                default='01/2000',
                help_text='Formato mm/aaaa',
                max_length=7,
                validators=[django.core.validators.RegexValidator('^\\d{2}/\\d{4}$', 'Informe no formato mm/aaaa')],
                verbose_name='Competência',
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='journalentry',
            name='cost_center',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='contabilidade.costcenter', verbose_name='Centro de Custo'),
        ),
        migrations.AddField(
            model_name='journalentry',
            name='tags',
            field=models.ManyToManyField(blank=True, to='contabilidade.tag', verbose_name='Tags'),
        ),
        migrations.RemoveField(
            model_name='journalline',
            name='cost_center',
        ),
        migrations.RemoveField(
            model_name='journalline',
            name='tags',
        ),
    ]

