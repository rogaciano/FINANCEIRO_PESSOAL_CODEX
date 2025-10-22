from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('contabilidade', '0002_costcenter_tag_and_line_fields'),
    ]

    operations = [
        migrations.CreateModel(
            name='JournalTemplate',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120, unique=True, verbose_name='Nome do Modelo')),
                ('memo_default', models.CharField(blank=True, max_length=255, verbose_name='Descrição Padrão')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('credit_account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='templates_credit', to='contabilidade.account', verbose_name='Conta Crédito Padrão')),
                ('debit_account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='templates_debit', to='contabilidade.account', verbose_name='Conta Débito Padrão')),
            ],
            options={
                'verbose_name': 'Modelo de Lançamento',
                'verbose_name_plural': 'Modelos de Lançamento',
                'ordering': ['name'],
            },
        ),
    ]

