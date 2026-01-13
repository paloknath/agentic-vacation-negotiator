-- Fast pricing update with variety using pure SQL

BEGIN;

-- Clear old pricing
DELETE FROM resort_pricing;

-- Insert pricing for all 5 weeks with variety
-- Week 1: Standard pricing
INSERT INTO resort_pricing (id, resort_id, unit_type, check_in_date, num_nights, points_cost, exchange_fee, guest_certificate_fee, season, created_at)
SELECT 
    gen_random_uuid()::TEXT,
    r.id,
    u.unit_type,
    '2026-03-01'::TIMESTAMP,
    7,
    CASE u.unit_type
        WHEN 'Studio' THEN FLOOR((18000 + (r.rating - 4.0) * 5000 + (random() * 3000 - 1500)) * 1.0)::INTEGER
        WHEN '1BR' THEN FLOOR((30000 + (r.rating - 4.0) * 8000 + (random() * 5000 - 2500)) * 1.0)::INTEGER
        WHEN '2BR' THEN FLOOR((48000 + (r.rating - 4.0) * 12000 + (random() * 8000 - 4000)) * 1.0)::INTEGER
        WHEN '3BR' THEN FLOOR((70000 + (r.rating - 4.0) * 18000 + (random() * 12000 - 6000)) * 1.0)::INTEGER
    END,
    CASE 
        WHEN r.vacation_type IN ('ski', 'wine_country') THEN 249.00 + (random() * 50)::NUMERIC
        WHEN r.vacation_type IN ('beach', 'city') THEN 219.00 + (random() * 40)::NUMERIC
        ELSE 199.00 + (random() * 30)::NUMERIC
    END,
    CASE WHEN random() > 0.4 THEN 99.00 ELSE 0.00 END,
    'standard',
    NOW()
FROM resorts r CROSS JOIN UNNEST(ARRAY['Studio', '1BR', '2BR', '3BR']) AS u(unit_type);

-- Week 2: Standard pricing
INSERT INTO resort_pricing (id, resort_id, unit_type, check_in_date, num_nights, points_cost, exchange_fee, guest_certificate_fee, season, created_at)
SELECT 
    gen_random_uuid()::TEXT, r.id, u.unit_type, '2026-03-08'::TIMESTAMP, 7,
    CASE u.unit_type
        WHEN 'Studio' THEN FLOOR((18000 + (r.rating - 4.0) * 5000 + (random() * 3000 - 1500)) * 1.0)::INTEGER
        WHEN '1BR' THEN FLOOR((30000 + (r.rating - 4.0) * 8000 + (random() * 5000 - 2500)) * 1.0)::INTEGER
        WHEN '2BR' THEN FLOOR((48000 + (r.rating - 4.0) * 12000 + (random() * 8000 - 4000)) * 1.0)::INTEGER
        WHEN '3BR' THEN FLOOR((70000 + (r.rating - 4.0) * 18000 + (random() * 12000 - 6000)) * 1.0)::INTEGER
    END,
    CASE 
        WHEN r.vacation_type IN ('ski', 'wine_country') THEN 249.00 + (random() * 50)::NUMERIC
        WHEN r.vacation_type IN ('beach', 'city') THEN 219.00 + (random() * 40)::NUMERIC
        ELSE 199.00 + (random() * 30)::NUMERIC
    END,
    CASE WHEN random() > 0.4 THEN 99.00 ELSE 0.00 END,
    'standard', NOW()
FROM resorts r CROSS JOIN UNNEST(ARRAY['Studio', '1BR', '2BR', '3BR']) AS u(unit_type);

-- Week 3: Peak pricing (Spring break)
INSERT INTO resort_pricing (id, resort_id, unit_type, check_in_date, num_nights, points_cost, exchange_fee, guest_certificate_fee, season, created_at)
SELECT 
    gen_random_uuid()::TEXT, r.id, u.unit_type, '2026-03-15'::TIMESTAMP, 7,
    CASE u.unit_type
        WHEN 'Studio' THEN FLOOR((18000 + (r.rating - 4.0) * 5000 + (random() * 3000 - 1500)) * 1.3)::INTEGER
        WHEN '1BR' THEN FLOOR((30000 + (r.rating - 4.0) * 8000 + (random() * 5000 - 2500)) * 1.3)::INTEGER
        WHEN '2BR' THEN FLOOR((48000 + (r.rating - 4.0) * 12000 + (random() * 8000 - 4000)) * 1.3)::INTEGER
        WHEN '3BR' THEN FLOOR((70000 + (r.rating - 4.0) * 18000 + (random() * 12000 - 6000)) * 1.3)::INTEGER
    END,
    CASE 
        WHEN r.vacation_type IN ('ski', 'wine_country') THEN 249.00 + (random() * 50)::NUMERIC
        WHEN r.vacation_type IN ('beach', 'city') THEN 219.00 + (random() * 40)::NUMERIC
        ELSE 199.00 + (random() * 30)::NUMERIC
    END,
    CASE WHEN random() > 0.4 THEN 99.00 ELSE 0.00 END,
    'peak', NOW()
FROM resorts r CROSS JOIN UNNEST(ARRAY['Studio', '1BR', '2BR', '3BR']) AS u(unit_type);

-- Week 4: Peak pricing (Spring break)
INSERT INTO resort_pricing (id, resort_id, unit_type, check_in_date, num_nights, points_cost, exchange_fee, guest_certificate_fee, season, created_at)
SELECT 
    gen_random_uuid()::TEXT, r.id, u.unit_type, '2026-03-22'::TIMESTAMP, 7,
    CASE u.unit_type
        WHEN 'Studio' THEN FLOOR((18000 + (r.rating - 4.0) * 5000 + (random() * 3000 - 1500)) * 1.3)::INTEGER
        WHEN '1BR' THEN FLOOR((30000 + (r.rating - 4.0) * 8000 + (random() * 5000 - 2500)) * 1.3)::INTEGER
        WHEN '2BR' THEN FLOOR((48000 + (r.rating - 4.0) * 12000 + (random() * 8000 - 4000)) * 1.3)::INTEGER
        WHEN '3BR' THEN FLOOR((70000 + (r.rating - 4.0) * 18000 + (random() * 12000 - 6000)) * 1.3)::INTEGER
    END,
    CASE 
        WHEN r.vacation_type IN ('ski', 'wine_country') THEN 249.00 + (random() * 50)::NUMERIC
        WHEN r.vacation_type IN ('beach', 'city') THEN 219.00 + (random() * 40)::NUMERIC
        ELSE 199.00 + (random() * 30)::NUMERIC
    END,
    CASE WHEN random() > 0.4 THEN 99.00 ELSE 0.00 END,
    'peak', NOW()
FROM resorts r CROSS JOIN UNNEST(ARRAY['Studio', '1BR', '2BR', '3BR']) AS u(unit_type);

-- Week 5: Off-peak pricing
INSERT INTO resort_pricing (id, resort_id, unit_type, check_in_date, num_nights, points_cost, exchange_fee, guest_certificate_fee, season, created_at)
SELECT 
    gen_random_uuid()::TEXT, r.id, u.unit_type, '2026-03-29'::TIMESTAMP, 7,
    CASE u.unit_type
        WHEN 'Studio' THEN FLOOR((18000 + (r.rating - 4.0) * 5000 + (random() * 3000 - 1500)) * 0.8)::INTEGER
        WHEN '1BR' THEN FLOOR((30000 + (r.rating - 4.0) * 8000 + (random() * 5000 - 2500)) * 0.8)::INTEGER
        WHEN '2BR' THEN FLOOR((48000 + (r.rating - 4.0) * 12000 + (random() * 8000 - 4000)) * 0.8)::INTEGER
        WHEN '3BR' THEN FLOOR((70000 + (r.rating - 4.0) * 18000 + (random() * 12000 - 6000)) * 0.8)::INTEGER
    END,
    CASE 
        WHEN r.vacation_type IN ('ski', 'wine_country') THEN 249.00 + (random() * 50)::NUMERIC
        WHEN r.vacation_type IN ('beach', 'city') THEN 219.00 + (random() * 40)::NUMERIC
        ELSE 199.00 + (random() * 30)::NUMERIC
    END,
    CASE WHEN random() > 0.4 THEN 99.00 ELSE 0.00 END,
    'off-peak', NOW()
FROM resorts r CROSS JOIN UNNEST(ARRAY['Studio', '1BR', '2BR', '3BR']) AS u(unit_type);

COMMIT;

-- Show summary
SELECT 'Total pricing records: ' || COUNT(*) FROM resort_pricing;
SELECT unit_type, season, MIN(points_cost) as min, MAX(points_cost) as max, ROUND(AVG(points_cost)) as avg 
FROM resort_pricing 
GROUP BY unit_type, season 
ORDER BY unit_type, season;
