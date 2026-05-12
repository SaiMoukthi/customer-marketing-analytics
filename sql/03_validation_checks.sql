-- ============================================================
-- 03_validation_checks.sql
-- Data quality validation & methodology compliance rules
-- Customer & Marketing Analytics Platform | 2024
-- ============================================================


-- ── Rule 1: Null completeness audit ─────────────────────────
SELECT
    'campaign_events'                          AS table_name,
    COUNT(*)                                   AS total_rows,
    SUM(CASE WHEN campaign_id      IS NULL THEN 1 ELSE 0 END) AS null_campaign_id,
    SUM(CASE WHEN user_id          IS NULL THEN 1 ELSE 0 END) AS null_user_id,
    SUM(CASE WHEN event_type       IS NULL THEN 1 ELSE 0 END) AS null_event_type,
    SUM(CASE WHEN event_timestamp  IS NULL THEN 1 ELSE 0 END) AS null_timestamp,
    SUM(CASE WHEN channel          IS NULL THEN 1 ELSE 0 END) AS null_channel
FROM campaign_events

UNION ALL

SELECT
    'ad_spend',
    COUNT(*),
    SUM(CASE WHEN campaign_id IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN spend_date  IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN spend_usd   IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN clicks      IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN impressions IS NULL THEN 1 ELSE 0 END)
FROM ad_spend;


-- ── Rule 2: Range / sanity checks ───────────────────────────
-- CTR must be between 0 and 1; spend must be non-negative
SELECT
    spend_date,
    campaign_id,
    channel,
    impressions,
    clicks,
    spend_usd,
    CASE
        WHEN clicks > impressions         THEN 'clicks_exceed_impressions'
        WHEN spend_usd < 0               THEN 'negative_spend'
        WHEN impressions < 0             THEN 'negative_impressions'
        WHEN clicks < 0                  THEN 'negative_clicks'
        ELSE 'ok'
    END AS validation_status
FROM ad_spend
WHERE clicks > impressions
   OR spend_usd < 0
   OR impressions < 0
   OR clicks < 0;


-- ── Rule 3: Date range conformity ───────────────────────────
-- Events outside the agreed analysis window should not exist
SELECT COUNT(*) AS out_of_range_events
FROM campaign_events
WHERE event_timestamp < '2024-01-01'
   OR event_timestamp > '2024-12-31 23:59:59';


-- ── Rule 4: Referential integrity — orphan events ────────────
-- campaign_events rows with no matching campaign master record
SELECT
    ce.campaign_id,
    COUNT(*) AS orphan_event_count
FROM campaign_events ce
LEFT JOIN campaigns c ON ce.campaign_id = c.campaign_id
WHERE c.campaign_id IS NULL
GROUP BY ce.campaign_id
ORDER BY orphan_event_count DESC;


-- ── Rule 5: Funnel logic consistency ────────────────────────
-- Conversions should never exceed clicks for any campaign+day
SELECT
    s.spend_date,
    s.campaign_id,
    s.clicks,
    COUNT(cv.conversion_id) AS conversions
FROM ad_spend s
LEFT JOIN crm_conversions cv
       ON cv.campaign_id = s.campaign_id
      AND DATE(cv.conversion_timestamp) = s.spend_date
GROUP BY s.spend_date, s.campaign_id, s.clicks
HAVING COUNT(cv.conversion_id) > s.clicks;


-- ── Rule 6: Data quality score summary ──────────────────────
WITH checks AS (
    SELECT
        (SELECT COUNT(*) FROM campaign_events)                               AS total_events,
        (SELECT COUNT(*) FROM campaign_events WHERE campaign_id IS NULL)     AS null_campaign,
        (SELECT COUNT(*) FROM ad_spend WHERE clicks > impressions)           AS bad_ctr_rows,
        (SELECT COUNT(*) FROM ad_spend WHERE spend_usd < 0)                  AS negative_spend
)
SELECT
    total_events,
    null_campaign,
    bad_ctr_rows,
    negative_spend,
    ROUND(
        (1 - (null_campaign + bad_ctr_rows + negative_spend) * 1.0 / NULLIF(total_events, 0))
        * 100, 2
    ) AS data_quality_score_pct
FROM checks;
