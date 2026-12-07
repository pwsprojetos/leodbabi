-- Execute conectado a mercado_liverpoll como proprietário das funções/tabelas.
-- O trigger de auditoria grava como proprietário da função; o usuário da API
-- pode consultar os logs, mas não apagar ou alterar o histórico.
ALTER FUNCTION dbo.fn_auditar() SECURITY DEFINER;
ALTER FUNCTION dbo.fn_auditar() SET search_path = pg_catalog, dbo;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON dbo.log_atividades FROM app_mercado;
GRANT SELECT ON dbo.log_atividades TO app_mercado;
