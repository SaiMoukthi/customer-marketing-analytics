-- ============================================================
-- 02_deduplication.sql
-- Duplicate detection & removal across data sources
-- Customer & Marketing Analytics Platform | 2024
-- ============================================================


-- ── Step 1: Identify exact duplicates in campaign_events ────
-- Flag rows where every key field is identical
WITH ranked_events AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY
                campaign_id,
                user_id,
                session_id,
                event_type,
                DATE_TRUNC('minute', event_timestamp)   -- bucket to 1-min window
            ORDER BY event_timestamp ASC
        ) AS row_rank
    FROM campaign_events
    WHERE event_timestamp BETWEEN '2024-01-01' AND '2024-12-31'
)
SELECT
    COUNT(*)                            AS total_rows,
    SUM(CASE WHEN row_rank > 1 THEN 1 ELSE 0 END) AS duplicate_rows,
    ROUND(SUM(CASE WHEN row_rank > 1 THEN 1 ELSE 0 END) * 100.0
          / COUNT(*), 2)               AS duplicate_pct
FROM ranked_events;


-- ── Step 2: Remove duplicates — keep earliest record ─────────
DELETE FROM campaign_events
WHERE event_id IN (
    SELECT event_id
    FROM (
        SELECT
            event_id,
            ROW_NUMBER() OVER (
                PARTITION BY campaign_id, user_id, session_id,
                             event_type,
                             DATE_TRUNC('minute', event_timestamp)
                ORDER BY event_timestamp ASC
            ) AS row_rank
        FROM campaign_events
    ) ranked
    WHERE row_rank > 1
);


-- ── Step 3: Detect duplicates in ad_spend (same campaign+date+channel) ──
WITH ranked_spend AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY campaign_id, spend_date, channel, platform
            ORDER BY created_at DESC       -- keep most recently inserted
        ) AS row_rank
    FROM ad_spend
)
SELECT
    campaign_id,
    spend_date,
    channel,
    COUNT(*) AS record_count
FROM ranked_spend
WHERE row_rank > 1
GROUP BY campaign_id, spend_date, channel
ORDER BY COUNT(*) DESC;


-- ── Step 4: Cross-source consistency check ───────────────────
-- Flag campaign IDs present in spend but missing from the campaigns master
SELECT DISTINCT s.campaign_id
FROM   ad_spend  s
LEFT JOIN campaigns c ON s.campaign_id = c.campaign_id
WHERE  c.campaign_id IS NULL;


-- ── Step 5: Duplicate conversion check ──────────────────────
-- Same user converting more than once within a 30-min window (potential pixel fire)
SELECT
    user_id,
    campaign_id,
    conversion_type,
    COUNT(*) AS conversion_count,
    MIN(conversion_timestamp) AS first_conversion,
    MAX(conversion_timestamp) AS last_conversion
FROM crm_conversions
GROUP BY user_id, campaign_id, conversion_type
HAVING COUNT(*) > 1
   AND MAX(conversion_timestamp) - MIN(conversion_timestamp) < INTERVAL '30 minutes'
ORDER BY conversion_count DESC;
