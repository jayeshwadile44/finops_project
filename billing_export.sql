-- Standard Cloud Billing export. Replace the table and UTC dates before running.
-- Select entire calendar months. Save query results as CSV with the header row.
SELECT
  'GCP' AS provider,
  DATE(usage_start_time, 'UTC') AS usage_date,
  COALESCE(NULLIF(project.id, ''), 'Unallocated') AS project,
  COALESCE(NULLIF(service.description, ''), 'Other') AS service,
  COALESCE(NULLIF(sku.description, ''), 'Other') AS sku,
  COALESCE(NULLIF(location.region, ''), NULLIF(location.location, ''), 'global') AS region,
  COALESCE((SELECT ANY_VALUE(NULLIF(l.value, '')) FROM UNNEST(labels) l WHERE l.key = 'team'), 'Unallocated') AS team,
  COALESCE(NULLIF(usage.pricing_unit, ''), 'unknown') AS unit,
  currency,
  ROUND(SUM(COALESCE(CAST(usage.amount_in_pricing_units AS NUMERIC), 0)), 9) AS quantity,
  ROUND(SUM(CAST(cost AS NUMERIC)), 6) AS cost,
  ROUND(SUM(IFNULL((SELECT SUM(CAST(c.amount AS NUMERIC)) FROM UNNEST(credits) c), 0)), 6) AS credits
FROM `YOUR_PROJECT.DATASET.gcp_billing_export_v1_BILLING_ACCOUNT_ID`
WHERE usage_start_time >= TIMESTAMP('2026-01-01')
  AND usage_start_time < TIMESTAMP('2026-07-01')
  AND cost_type = 'regular'
GROUP BY 1,2,3,4,5,6,7,8,9
ORDER BY 2,3,4,5
