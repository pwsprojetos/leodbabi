-- Move records created by 03_seed_inicial.sql into prior days so today's
-- activity KPIs count only records the user actually added today.
-- Safe to rerun: only rows still dated today are changed.
BEGIN;

UPDATE dbo.pedidos
SET criado_em = criado_em - CASE numero
    WHEN 'MC-20489' THEN INTERVAL '3 days'
    WHEN 'MC-20490' THEN INTERVAL '2 days'
    WHEN 'MC-20491' THEN INTERVAL '1 day'
END
WHERE numero IN ('MC-20489', 'MC-20490', 'MC-20491')
  AND criado_em::date = CURRENT_DATE;

UPDATE dbo.produtos
SET criado_em = criado_em - CASE sku
    WHEN 'LAT-0001' THEN INTERVAL '3 days'
    WHEN 'PAD-0001' THEN INTERVAL '2 days'
    WHEN 'HOR-0001' THEN INTERVAL '1 day'
END
WHERE sku IN ('LAT-0001', 'PAD-0001', 'HOR-0001')
  AND criado_em::date = CURRENT_DATE;

UPDATE dbo.clientes
SET criado_em = criado_em - CASE email
    WHEN 'camila@email.com' THEN INTERVAL '4 days'
    WHEN 'joao@email.com' THEN INTERVAL '3 days'
    WHEN 'mariana@email.com' THEN INTERVAL '2 days'
    WHEN 'ricardo@email.com' THEN INTERVAL '1 day'
END
WHERE email IN ('camila@email.com', 'joao@email.com', 'mariana@email.com', 'ricardo@email.com')
  AND criado_em::date = CURRENT_DATE;

UPDATE dbo.lojas
SET criado_em = criado_em - CASE nome
    WHEN 'Unidade Centro' THEN INTERVAL '2 days'
    WHEN 'Unidade Jardins' THEN INTERVAL '1 day'
END
WHERE nome IN ('Unidade Centro', 'Unidade Jardins')
  AND criado_em::date = CURRENT_DATE;

COMMIT;
