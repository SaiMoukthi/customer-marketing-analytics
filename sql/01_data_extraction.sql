-- ============================================================
-- 01_data_extraction.sql
-- Multi-source transactional data extraction
-- Customer & Marketing Analytics Platform | 2024
-- ============================================================

-- ── Source 1: Campaign Events ────────────────────────────────
-- Extract all campaign interaction events within the analysis window
SELECT
    ce.event_id,
    ce.campaign_id,
    ce.channel,                        -- email | paid_social | paid_search | display
    ce.event_type,                     -- impression | click | conversion
    ce.event_timestamp,
    ce.user_id,
    ce.session_id,
    ce.device_type,
    ce.country_code,
    c.campaign_name,
    c.campaign_objective,
    c.start_date,
    c.end_date,
    c.budget_usd
FROM campaign_events   ce
JOIN campaigns         c  ON ce.campaign_id = c.campaign_id
WHERE ce.event_timestamp BETWEEN '2024-01-01' AND '2024-12-31'
  AND ce.is_test_event = FALSE            -- exclude internal QA traffic
  AND ce.channel IS NOT NULL;


-- ── Source 2: Ad Spend ───────────────────────────────────────
-- Pull daily spend per campaign & channel from the media cost table
SELECT
    s.spend_date,
    s.campaign_id,
    s.channel,
    s.impressions,
    s.clicks,
    s.spend_usd,
    s.currency,
    s.platform                         -- Meta | Google | TikTok | DV360
FROM ad_spend s
WHERE s.spend_date BETWEEN '2024-01-01' AND '2024-12-31'
  AND s.is_deleted = FALSE;


-- ── Source 3: CRM Conversions ────────────────────────────────
-- Match campaign-attributed conversions from CRM
SELECT
    cv.conversion_id,
    cv.user_id,
    cv.campaign_id,
    cv.conversion_type,                -- lead | purchase | sign_up
    cv.conversion_value_usd,
    cv.conversion_timestamp,
    cv.attribution_model               -- last_click | linear | data_driven
FROM crm_conversions cv
WHERE cv.conversion_timestamp BETWEEN '2024-01-01' AND '2024-12-31'
  AND cv.is_fraudulent = FALSE
  AND cv.attribution_model = 'last_click';


-- ── Unified View: Joined Campaign Performance ────────────────
-- Aggregate all three sources into one performance view
CREATE OR REPLACE VIEW vw_campaign_performance AS
SELECT
    s.spend_date                                          AS date,
    s.campaign_id,
    c.campaign_name,
    s.channel,
    s.platform,
    s.impressions,
    s.clicks,
    ROUND(s.clicks * 1.0 / NULLIF(s.impressions, 0), 4)  AS ctr,
    COUNT(cv.conversion_id)                               AS conversions,
    ROUND(COUNT(cv.conversion_id) * 1.0
          / NULLIF(s.clicks, 0), 4)                       AS conversion_rate,
    s.spend_usd,
    ROUND(s.spend_usd
          / NULLIF(COUNT(cv.conversion_id), 0), 2)        AS cost_per_result,
    SUM(cv.conversion_value_usd)                          AS total_conversion_value,
    ROUND(SUM(cv.conversion_value_usd)
          / NULLIF(s.spend_usd, 0), 2)                    AS roas
FROM ad_spend          s
LEFT JOIN campaigns    c  ON s.campaign_id   = c.campaign_id
LEFT JOIN crm_conversions cv
       ON cv.campaign_id  = s.campaign_id
      AND DATE(cv.conversion_timestamp) = s.spend_date
GROUP BY
    s.spend_date, s.campaign_id, c.campaign_name,
    s.channel, s.platform, s.impressions, s.clicks, s.spend_usd;
