-- One row per experiment arm. Every rate is per customer randomised, not per buyer.
SELECT
    arm,
    COUNT(*)        AS n,
    AVG(visit)      AS visit_rate,
    AVG(conversion) AS conversion_rate,
    AVG(spend)      AS spend_mean
FROM hillstrom
GROUP BY arm
ORDER BY arm;
