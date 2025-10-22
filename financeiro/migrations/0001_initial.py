from django.db import migrations, models
import django.core.validators
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('contabilidade', '0005_entry_competencia_costcenter_tags'),
    ]

    operations = [
        migrations.CreateModel(
            name='Person',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150, verbose_name='Nome')),
                ('person_type', models.CharField(choices=[('FISICA', 'Física'), ('JURIDICA', 'Jurídica')], max_length=10, verbose_name='Tipo')),
                ('document', models.CharField(blank=True, help_text='CPF ou CNPJ', max_length=18, validators=[django.core.validators.RegexValidator(r'^[0-9.\-/]*$', 'Use apenas números e os caracteres .- /')], verbose_name='Documento')),
                ('contact_name', models.CharField(blank=True, max_length=120, verbose_name='Contato')),
                ('phone', models.CharField(blank=True, max_length=30, verbose_name='Telefone')),
                ('email', models.EmailField(blank=True, max_length=254, verbose_name='E-mail')),
                ('is_active', models.BooleanField(default=True, verbose_name='Ativo')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={'ordering': ['name'], 'verbose_name': 'Pessoa', 'verbose_name_plural': 'Pessoas'},
        ),
        migrations.CreateModel(
            name='FinanceEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('entry_type', models.CharField(choices=[('PAGAR', 'Pagar'), ('RECEBER', 'Receber')], max_length=10, verbose_name='Tipo')),
                ('description', models.CharField(max_length=255, verbose_name='Descrição')),
                ('document', models.CharField(blank=True, max_length=60, verbose_name='Documento')),
                ('data_emissao', models.DateField(verbose_name='Data de emissão')),
                ('data_vencimento', models.DateField(verbose_name='Data de vencimento')),
                ('valor_previsto', models.DecimalField(decimal_places=2, max_digits=12, verbose_name='Valor previsto')),
                ('status', models.CharField(choices=[('ABERTO', 'Aberto'), ('PAGO', 'Pago/Recebido'), ('VENCIDO', 'Vencido'), ('CANCELADO', 'Cancelado')], default='ABERTO', max_length=10, verbose_name='Status')),
                ('data_liquidacao', models.DateField(blank=True, null=True, verbose_name='Data da liquidação')),
                ('valor_liquidado', models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True, verbose_name='Valor liquidado')),
                ('observacao_liquidacao', models.CharField(blank=True, max_length=255, verbose_name='Observação')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('journal_entry', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='financeiro_entries', to='contabilidade.journalentry', verbose_name='Lançamento contábil')),
                ('modelo_lancamento', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='finance_entries', to='contabilidade.journaltemplate', verbose_name='Modelo de lançamento')),
                ('person', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='finance_entries', to='financeiro.person', verbose_name='Pessoa')),
            ],
            options={'ordering': ['-data_vencimento', '-id'], 'verbose_name': 'Título Financeiro', 'verbose_name_plural': 'Títulos Financeiros'},
        ),
    ]
