from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='Account',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=20, unique=True, verbose_name='Código')),
                ('name', models.CharField(max_length=120, verbose_name='Nome')),
                ('type', models.CharField(choices=[('AT', 'Ativo'), ('PA', 'Passivo'), ('PL', 'Patrimônio Líquido'), ('RE', 'Receita'), ('DE', 'Despesa')], max_length=2, verbose_name='Tipo')),
                ('is_active', models.BooleanField(default=True, verbose_name='Ativa')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('parent', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='children', to='contabilidade.account', verbose_name='Conta Pai')),
            ],
            options={'verbose_name': 'Conta', 'verbose_name_plural': 'Plano de Contas', 'ordering': ['code']},
        ),
        migrations.CreateModel(
            name='JournalEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField(verbose_name='Data')),
                ('memo', models.CharField(blank=True, max_length=255, verbose_name='Histórico')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'verbose_name': 'Lançamento', 'verbose_name_plural': 'Lançamentos', 'ordering': ['-date', '-id']},
        ),
        migrations.CreateModel(
            name='JournalLine',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('description', models.CharField(blank=True, max_length=255, verbose_name='Descrição')),
                ('debit', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Débito')),
                ('credit', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='Crédito')),
                ('account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='contabilidade.account', verbose_name='Conta')),
                ('entry', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='lines', to='contabilidade.journalentry', verbose_name='Lançamento')),
            ],
            options={'verbose_name': 'Linha do Lançamento', 'verbose_name_plural': 'Linhas do Lançamento'},
        ),
    ]

