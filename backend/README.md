# Backend Mercado Liverpoll

API REST em Django para o PostgreSQL `mercado_liverpoll`, usando o schema `dbo` definido nos SQLs fornecidos. Os modelos Django são somente mapeamentos (`managed=False`): o Django não cria nem altera as tabelas de negócio.

## Preparar o PostgreSQL

1. Configure uma senha real para a role `app_mercado`. O arquivo `01_create_database.sql` contém `TROQUE_ESTA_SENHA`; não use esse valor em produção. Se a role já existe, conecte como administrador ao PostgreSQL e rode `\password app_mercado` no `psql` para defini-la sem gravar a senha no histórico do shell.
2. Execute `01_create_database.sql` conectado ao banco `postgres` e, em seguida, `02_schema_dbo.sql` e `03_seed_inicial.sql` conectando ao banco `mercado_liverpoll`. O seed cria um usuário master demonstrativo com senha `Trocar@123`; altere a senha/hash antes de disponibilizar o sistema.
3. O seed usa o e-mail `master@liverpool.com`. Entre com esse e-mail e a senha definida no seed, ou altere a linha do seed antes de executá-lo. O seed deve ser executado apenas uma vez.
4. Depois das permissões gerais do script `02_schema_dbo.sql`, execute como proprietário do schema o arquivo `sql/04_hardening.sql`. Ele restringe a tabela de auditoria para que a aplicação não possa apagar ou editar o histórico.

## Instalar e iniciar (PowerShell)

Depois do seed de demonstração, execute `sql/05_demo_order_history_dates.sql` no banco `mercado_liverpoll` para colocar os registros de exemplo de pedidos, produtos, clientes e lojas em dias anteriores e manter no KPI diário somente os cadastros feitos hoje.

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

O Django lê primeiro `backend/.env` e depois `%LOCALAPPDATA%\MercadoLiverpoll\backend.env` (este último tem precedência). Prefira guardar `DJANGO_SECRET_KEY` e `DB_PASSWORD` no arquivo de `%LOCALAPPDATA%`, fora do projeto sincronizado; use `.env.example` apenas como modelo e não versione nenhum arquivo `.env`.

```powershell
python manage.py check
python manage.py runserver 0.0.0.0:8000
```

Não rode `migrate` para criar as tabelas do mercado: a estrutura e os gatilhos são instalados pelos SQLs. O banco precisa estar acessível a partir do computador/contêiner do Django.

## Endpoints

Todas as rotas ficam em `/api/`. Exceto health e autenticação, exigem `Authorization: Bearer <access>`.

| Rota | Uso |
| --- | --- |
| `GET /api/health/` | Verifica se a API consegue consultar o banco |
| `POST /api/auth/login/` | `{ "email": "...", "password": "..." }`; retorna access e refresh JWT |
| `POST /api/auth/refresh/` | `{ "refresh": "..." }`; renova os tokens |
| `GET/PATCH /api/profile/` | Lê e atualiza o nome/e-mail do usuário autenticado |
| `GET/PATCH /api/preferences/` | Preferências pessoais de gráfico e notificações |
| `GET /api/dashboard/?dias=7` | Resumo, vendas diárias e categorias usando funções/views do schema |
| `/api/categorias/`, `/api/produtos/`, `/api/lojas/`, `/api/clientes/` | Listar e manter cadastros |
| `/api/pedidos/`, `/api/itens-pedido/` | Pedidos e itens; gatilhos SQL calculam totais e atualizam estoque |
| `/api/produtos/{id}/movimentar-estoque/` | `POST` com `{ "tipo": "ENTRADA", "quantidade": "5", "motivo": "Compra" }`; também aceita `AJUSTE` com sinal |
| `/api/promocoes/`, `/api/chamados/`, `/api/notificacoes/` | Promoções, chamados do usuário e notificações do usuário |

Listas usam paginação (`count`, `next`, `previous`, `results`). Escritas de cadastros exigem perfil `gerente` ou `master`; chamados e perfil são limitados ao usuário autenticado. Senhas nunca são retornadas pela API. O endpoint de estoque chama `dbo.fn_movimentar_estoque`, preservando os gatilhos e o histórico de movimentações.

## Notas de implantação

- O backend usa bcrypt para validar os hashes `pgcrypto` do seed e JWT assinado por `DJANGO_SECRET_KEY`.
- Em produção, sirva Django por HTTPS atrás de um servidor WSGI/ASGI e configure `DJANGO_ALLOWED_HOSTS`, `DJANGO_CORS_ORIGINS`, `DB_SSLMODE=verify-full` e certificados PostgreSQL conforme o ambiente.
- A interface Next.js ainda precisa ser apontada para `http://localhost:8000/api/` para passar a consumir estes endpoints; este pacote cria a API e não troca os dados locais do navegador automaticamente.
