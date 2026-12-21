-- One row per segment value and arm. {segment_col} is filled in by
-- liftlab.metrics.segment_metrics, only after a whitelist check.
SELECT
    CAST({segment_col} AS VARCHAR) AS segment,
    arm,
    COUNT(*)        AS n,
    AVG(visit)      AS visit_rate,
    AVG(conversion) AS conversion_rate,
    AVG(spend)      AS spend_mean
FROM hillstrom
GROUP BY ALL
ORDER BY segment, arm;
