-- Move the three sample orders created by 03_seed_inicial.sql into prior days.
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

COMMIT;
