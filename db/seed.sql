INSERT INTO customers(full_name, risk_level, country) VALUES
('Cliente Ficticio Uno', 'LOW', 'Costa Rica'),
('Cliente Ficticio Dos', 'MEDIUM', 'Panamá'),
('Cliente Ficticio Tres', 'HIGH', 'Costa Rica')
ON CONFLICT DO NOTHING;

INSERT INTO accounts(customer_id, account_number, account_type, balance) VALUES
(1, 'CR0000000000001111', 'CHECKING', 1500.00),
(1, 'CR0000000000002222', 'SAVINGS', 2300.00),
(2, 'PA0000000000003333', 'CHECKING', 4500.00),
(3, 'CR0000000000004444', 'CHECKING', 12000.00)
ON CONFLICT DO NOTHING;

INSERT INTO transactions(account_id, amount, currency, country, transaction_time, status, channel, is_flagged, flag_reason) VALUES
(1, 45.50, 'USD', 'Costa Rica', '2026-05-26 10:30:00', 'APPROVED', 'CARD', FALSE, NULL),
(1, 9800.00, 'USD', 'Costa Rica', '2026-05-26 02:15:00', 'APPROVED', 'TRANSFER', TRUE, 'Monto alto realizado de madrugada'),
(2, 120.00, 'USD', 'Costa Rica', '2026-05-27 14:10:00', 'APPROVED', 'CARD', FALSE, NULL),
(3, 700.00, 'USD', 'Panamá', '2026-05-27 09:00:00', 'FAILED', 'CARD', TRUE, 'Transacción fallida inusual'),
(3, 710.00, 'USD', 'Colombia', '2026-05-27 09:20:00', 'APPROVED', 'CARD', TRUE, 'País distinto en corto periodo'),
(4, 15000.00, 'USD', 'Estados Unidos', '2026-05-28 01:45:00', 'APPROVED', 'WIRE', TRUE, 'Monto alto para cliente de riesgo alto')
ON CONFLICT DO NOTHING;

INSERT INTO fraud_cases(transaction_id, reason, severity) VALUES
(2, 'Revisión por monto alto y horario inusual', 'HIGH'),
(5, 'Revisión por transacciones en países distintos durante el mismo día', 'MEDIUM')
ON CONFLICT DO NOTHING;
