/* Reporting views (SQL Server). One CREATE VIEW per batch. */
USE GigWorkforceDB;
GO

-- R1 - Top freelancers: paid earnings + average review rating. Unpaid work and unrated freelancers count as 0 / NULL (shown last).
CREATE OR ALTER VIEW dbo.vw_top_freelancers AS
SELECT f.freelancer_id,
       f.name,
       COUNT(DISTINCT CASE WHEN c.payment_status = 'Paid' THEN c.contract_id END)          AS paid_contracts,
       COALESCE(SUM(CASE WHEN c.payment_status = 'Paid' THEN c.agreed_amount END), 0)      AS gross_earnings,
       COALESCE(SUM(CASE WHEN c.payment_status = 'Paid' THEN c.net_amount END), 0)         AS net_earnings,
       AVG(r.rating * 1.0)                                                                 AS avg_rating,
       COUNT(r.review_id)                                                                  AS review_count
FROM Freelancer f
LEFT JOIN Proposal p ON p.freelancer_id = f.freelancer_id AND p.status = 'Accepted'
LEFT JOIN Contract c ON c.proposal_id = p.proposal_id
LEFT JOIN Review   r ON r.contract_id = c.contract_id
GROUP BY f.freelancer_id, f.name;
GO

-- R2 - Job fill rate: Filled jobs / eligible jobs (Open + Filled). Closed (cancelled) jobs are excluded.
CREATE OR ALTER VIEW dbo.vw_job_fill_rate AS
SELECT COUNT(*)                                             AS eligible_jobs,
       SUM(CASE WHEN status = 'Filled' THEN 1 ELSE 0 END)  AS filled_jobs,
       SUM(CASE WHEN status = 'Open'   THEN 1 ELSE 0 END)  AS open_jobs,
       ROUND(100.0 * SUM(CASE WHEN status = 'Filled' THEN 1 ELSE 0 END)
             / NULLIF(COUNT(*), 0), 2)                     AS fill_rate_pct
FROM Job
WHERE status IN ('Open', 'Filled');
GO

-- R3 - Skill demand vs supply: jobs requesting a skill vs freelancers offering it. Positive gap = shortage.
CREATE OR ALTER VIEW dbo.vw_skill_demand_supply AS
SELECT s.skill_id,
       s.name                                AS skill_name,
       COUNT(DISTINCT js.job_id)             AS jobs_requesting,
       COUNT(DISTINCT fs.freelancer_id)      AS freelancers_offering,
       COUNT(DISTINCT js.job_id) - COUNT(DISTINCT fs.freelancer_id) AS demand_supply_gap
FROM Skill s
LEFT JOIN JobSkill        js ON js.skill_id = s.skill_id
LEFT JOIN FreelancerSkill fs ON fs.skill_id = s.skill_id
GROUP BY s.skill_id, s.name;
GO

-- Example report queries
SELECT * FROM dbo.vw_top_freelancers ORDER BY net_earnings DESC, avg_rating DESC, name;
SELECT * FROM dbo.vw_job_fill_rate;
SELECT * FROM dbo.vw_skill_demand_supply ORDER BY demand_supply_gap DESC, skill_name;
GO
