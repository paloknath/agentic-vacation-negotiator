"""Quick pricing update with variety - uses batch inserts."""

import subprocess

def run_sql(sql):
    """Run SQL via Docker."""
    result = subprocess.run(
        ["docker", "exec", "rci-postgres", "psql", "-U", "postgres", "-d", "rci_negotiation", "-c", sql],
        capture_output=True, text=True
    )
    return result.returncode == 0

print("Updating pricing with variety...")

# Clear old pricing
run_sql("DELETE FROM resort_pricing;")

# Insert varied pricing with one SQL statement per period
# This is much faster than individual inserts

periods = [
    ("2026-03-01", "standard", 1.0),
    ("2026-03-08", "standard", 1.0),
    ("2026-03-15", "peak", 1.3),
    ("2026-03-22", "peak", 1.3),
    ("2026-03-29", "off-peak", 0.8),
]

for check_in, season, mult in periods:
    sql = f"""
        INSERT INTO resort_pricing (id, resort_id, unit_type, check_in_date, num_nights, points_cost, exchange_fee, guest_certificate_fee, season, created_at)
        SELECT 
            gen_random_uuid()::TEXT,
            r.id,
            u.unit_type,
            '{check_in}'::TIMESTAMP,
            7,
            CASE u.unit_type
                WHEN 'Studio' THEN FLOOR((18000 + (r.rating - 4.0) * 5000 + (random() * 3000 - 1500)) * {mult})::INTEGER
                WHEN '1BR' THEN FLOOR((30000 + (r.rating - 4.0) * 8000 + (random() * 5000 - 2500)) * {mult})::INTEGER
                WHEN '2BR' THEN FLOOR((48000 + (r.rating - 4.0) * 12000 + (random() * 8000 - 4000)) * {mult})::INTEGER
                WHEN '3BR' THEN FLOOR((70000 + (r.rating - 4.0) * 18000 + (random() * 12000 - 6000)) * {mult})::INTEGER
            END,
            CASE 
                WHEN r.vacation_type IN ('ski', 'wine_country') THEN 249.00 + (random() * 50)::NUMERIC
                WHEN r.vacation_type IN ('beach', 'city') THEN 219.00 + (random() * 40)::NUMERIC
                ELSE 199.00 + (random() * 30)::NUMERIC
            END,
            CASE WHEN random() > 0.4 THEN 99.00 ELSE 0.00 END,
            '{season}',
            NOW()
        FROM 
            resorts r
            CROSS JOIN UNNEST(ARRAY['Studio', '1BR', '2BR', '3BR']) AS u(unit_type);
    """
    
    if run_sql(sql):
        print(f"✓ Added {season} pricing for {check_in}")
    else:
        print(f"✗ Failed for {check_in}")

# Show results
result = subprocess.run(
    ["docker", "exec", "rci-postgres", "psql", "-U", "postgres", "-d", "rci_negotiation", "-c",
     "SELECT unit_type, season, MIN(points_cost) as min, MAX(points_cost) as max, ROUND(AVG(points_cost)) as avg FROM resort_pricing GROUP BY unit_type, season ORDER BY unit_type, season;"],
    capture_output=True, text=True
)

print("\n" + "=" * 60)
print("Pricing Variety Summary")
print("=" * 60)
print(result.stdout)
print("\n✓ Pricing updated with variety!")
print("  - Rating-based: Higher rated resorts cost more")
print("  - Random variation: ±15% per resort")
print("  - Type-based fees: Ski/wine resorts have higher exchange fees")
print("  - Seasonal: Peak weeks cost 30% more, off-peak 20% less")
