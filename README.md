# Financeiro Pessoal (Django)

Aplicativo simples de financas pessoais inspirado na contabilidade: plano de contas, lancamentos por partidas dobradas, balancete e DRE. Feito com Django, Tailwind (CDN), Alpine.js e HTMX.

## Requisitos
- Python 3.10+
- Pip + virtualenv (recomendado)

## Instalacao
1. Crie e ative um ambiente virtual
   - Windows (PowerShell):
     ```ps1
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
2. Instale dependencias:
   ```bash
   pip install -r requirements.txt
   ```
3. Aplique as migracoes e crie um superusuario (opcional):
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```
4. Popule o plano de contas basico (idempotente):
   ```bash
   python manage.py seed_plano_contas
   ```
5. Popule Centros de Custo e Tags padrao (idempotente):
   ```bash
   python manage.py seed_cc_tags
   ```
6. Execute o servidor de desenvolvimento:
   ```bash
   python manage.py runserver
   ```

Acesse:
- App: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

## Sobre a modelagem
- `Account`: plano de contas com hierarquia (pai/filho) e tipos (Ativo, Passivo, PL, Receita, Despesa)
- `JournalEntry`: lancamento contabil com data, competencia (mm/aaaa), historico, centro de custo e tags (compartilhados entre as linhas)
- `JournalLine`: linhas de debito/credito (partidas dobradas)
- `JournalTemplate`: modelos reutilizaveis com contas, centro de custo e tags padrao
- `Person`: fornecedores/clientes cadastrados para o modulo Financeiro
- `FinanceEntry`: titulos a pagar/receber ligados a Pessoas e a um Modelo de Lancamento

## Relatorios
- Balancete: consolida debitos, creditos e saldo por conta no periodo
- DRE: soma receitas e despesas para o resultado do periodo

## Modulo contabil
- Navegacao: Plano de Contas, Lancamentos, Lancamento Rapido, Modelos, Balancete, DRE, Centros de Custo e Tags
- Lancamento Rapido usa modelos para gerar partida dobrada em segundos

## Modulo financeiro
- Pessoas: CRUD completo para fornecedores/clientes (filtros por nome, ativacao)
- Contas a Pagar/Receber: CRUD com filtros por tipo/status e destaque para titulos vencidos
- Liquidacao: gera automaticamente o lancamento contabil usando o modelo associado e marca o titulo como pago

### Fluxo de liquidacao
1. Cadastre um titulo com tipo (Pagar/Receber), pessoa, datas, valor e modelo de lancamento
2. Na listagem, clique em **Liquidar** para informar data e valor efetivos (modal via HTMX)
3. Ao confirmar, o sistema cria o lancamento contabil no Diario e atualiza o titulo como pago/recebido

## Testes
Execute os testes com:
```bash
python manage.py test
```
