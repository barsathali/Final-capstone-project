/* =====================================================================
   Gig Workforce & Freelance Talent Marketplace - schema (SQL Server / T-SQL)
   Re-runnable: drops and recreates everything. Nine entities, two junction tables.
   ===================================================================== */
IF DB_ID(N'GigWorkforceDB') IS NULL
    CREATE DATABASE GigWorkforceDB;
GO
USE GigWorkforceDB;
GO

DROP VIEW  IF EXISTS dbo.vw_top_freelancers;
DROP VIEW  IF EXISTS dbo.vw_job_fill_rate;
DROP VIEW  IF EXISTS dbo.vw_skill_demand_supply;
DROP TABLE IF EXISTS dbo.Review;
DROP TABLE IF EXISTS dbo.Contract;
DROP TABLE IF EXISTS dbo.Proposal;
DROP TABLE IF EXISTS dbo.JobSkill;
DROP TABLE IF EXISTS dbo.FreelancerSkill;
DROP TABLE IF EXISTS dbo.Job;
DROP TABLE IF EXISTS dbo.Skill;
DROP TABLE IF EXISTS dbo.Freelancer;
DROP TABLE IF EXISTS dbo.Client;
GO

CREATE TABLE dbo.Client (
    client_id   INT IDENTITY(1,1) CONSTRAINT PK_Client PRIMARY KEY,
    name        NVARCHAR(100) NOT NULL,
    email       NVARCHAR(150) NOT NULL CONSTRAINT UQ_Client_Email UNIQUE,
    company     NVARCHAR(120) NULL,
    created_at  DATETIME2(0)  NOT NULL CONSTRAINT DF_Client_Created DEFAULT SYSUTCDATETIME(),
    CONSTRAINT CK_Client_Name CHECK (LEN(LTRIM(RTRIM(name))) > 0)
);

CREATE TABLE dbo.Freelancer (
    freelancer_id INT IDENTITY(1,1) CONSTRAINT PK_Freelancer PRIMARY KEY,
    name          NVARCHAR(100) NOT NULL,
    email         NVARCHAR(150) NOT NULL CONSTRAINT UQ_Freelancer_Email UNIQUE,
    headline      NVARCHAR(150) NULL,
    hourly_rate   DECIMAL(10,2) NULL,
    created_at    DATETIME2(0)  NOT NULL CONSTRAINT DF_Freelancer_Created DEFAULT SYSUTCDATETIME(),
    CONSTRAINT CK_Freelancer_Name CHECK (LEN(LTRIM(RTRIM(name))) > 0),
    CONSTRAINT CK_Freelancer_Rate CHECK (hourly_rate IS NULL OR hourly_rate > 0)
);

CREATE TABLE dbo.Skill (
    skill_id INT IDENTITY(1,1) CONSTRAINT PK_Skill PRIMARY KEY,
    name     NVARCHAR(60) COLLATE SQL_Latin1_General_CP1_CI_AS NOT NULL
             CONSTRAINT UQ_Skill_Name UNIQUE,
    CONSTRAINT CK_Skill_Name CHECK (LEN(LTRIM(RTRIM(name))) > 0)
);

-- Junction: freelancer <-> skill (many-to-many)
CREATE TABLE dbo.FreelancerSkill (
    freelancer_id INT NOT NULL CONSTRAINT FK_FS_Freelancer REFERENCES dbo.Freelancer(freelancer_id),
    skill_id      INT NOT NULL CONSTRAINT FK_FS_Skill      REFERENCES dbo.Skill(skill_id),
    CONSTRAINT PK_FreelancerSkill PRIMARY KEY (freelancer_id, skill_id)
);

CREATE TABLE dbo.Job (
    job_id      INT IDENTITY(1,1) CONSTRAINT PK_Job PRIMARY KEY,
    client_id   INT NOT NULL CONSTRAINT FK_Job_Client REFERENCES dbo.Client(client_id),
    title       NVARCHAR(150)  NOT NULL,
    description NVARCHAR(1000) NOT NULL,
    budget      DECIMAL(12,2)  NOT NULL,
    status      NVARCHAR(10)   NOT NULL CONSTRAINT DF_Job_Status DEFAULT 'Open',
    posted_at   DATETIME2(0)   NOT NULL CONSTRAINT DF_Job_Posted DEFAULT SYSUTCDATETIME(),
    CONSTRAINT CK_Job_Budget CHECK (budget > 0),
    CONSTRAINT CK_Job_Status CHECK (status IN ('Open', 'Filled', 'Closed')),
    CONSTRAINT CK_Job_Title  CHECK (LEN(LTRIM(RTRIM(title))) > 0)
);

-- Junction: job <-> required skill (many-to-many)
CREATE TABLE dbo.JobSkill (
    job_id   INT NOT NULL CONSTRAINT FK_JS_Job   REFERENCES dbo.Job(job_id),
    skill_id INT NOT NULL CONSTRAINT FK_JS_Skill REFERENCES dbo.Skill(skill_id),
    CONSTRAINT PK_JobSkill PRIMARY KEY (job_id, skill_id)
);

CREATE TABLE dbo.Proposal (
    proposal_id   INT IDENTITY(1,1) CONSTRAINT PK_Proposal PRIMARY KEY,
    job_id        INT NOT NULL CONSTRAINT FK_Proposal_Job        REFERENCES dbo.Job(job_id),
    freelancer_id INT NOT NULL CONSTRAINT FK_Proposal_Freelancer REFERENCES dbo.Freelancer(freelancer_id),
    amount        DECIMAL(12,2)  NOT NULL,
    cover_note    NVARCHAR(1000) NULL,
    match_score   DECIMAL(5,2)   NOT NULL,   -- snapshot at submission time
    status        NVARCHAR(10)   NOT NULL CONSTRAINT DF_Proposal_Status DEFAULT 'Pending',
    submitted_at  DATETIME2(0)   NOT NULL CONSTRAINT DF_Proposal_Submitted DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_Proposal_Job_Freelancer UNIQUE (job_id, freelancer_id),          -- BR2
    CONSTRAINT CK_Proposal_Amount CHECK (amount > 0),
    CONSTRAINT CK_Proposal_Score  CHECK (match_score BETWEEN 0 AND 100),
    CONSTRAINT CK_Proposal_Status CHECK (status IN ('Pending', 'Accepted', 'Rejected'))
);
-- BR1 at database level: at most ONE accepted proposal per job.
CREATE UNIQUE INDEX UX_Proposal_OneAccepted ON dbo.Proposal(job_id) WHERE status = 'Accepted';

CREATE TABLE dbo.Contract (
    contract_id       INT IDENTITY(1,1) CONSTRAINT PK_Contract PRIMARY KEY,
    proposal_id       INT NOT NULL CONSTRAINT FK_Contract_Proposal REFERENCES dbo.Proposal(proposal_id)
                      CONSTRAINT UQ_Contract_Proposal UNIQUE,                       -- one contract per proposal
    status            NVARCHAR(10)  NOT NULL CONSTRAINT DF_Contract_Status DEFAULT 'Offered',
    agreed_amount     DECIMAL(12,2) NOT NULL,
    created_at        DATETIME2(0)  NOT NULL CONSTRAINT DF_Contract_Created DEFAULT SYSUTCDATETIME(),
    started_at        DATETIME2(0)  NULL,
    completed_at      DATETIME2(0)  NULL,
    payment_status    NVARCHAR(10)  NOT NULL CONSTRAINT DF_Contract_Pay DEFAULT 'Unpaid',
    -- Payment snapshot (historical record: the rate in force on the day it was paid)
    commission_rate   DECIMAL(5,4)  NULL,
    commission_amount DECIMAL(12,2) NULL,
    net_amount        DECIMAL(12,2) NULL,
    paid_at           DATETIME2(0)  NULL,
    CONSTRAINT CK_Contract_Status  CHECK (status IN ('Offered', 'Active', 'Completed', 'Cancelled')),
    CONSTRAINT CK_Contract_Amount  CHECK (agreed_amount > 0),
    CONSTRAINT CK_Contract_PayStat CHECK (payment_status IN ('Unpaid', 'Paid')),
    CONSTRAINT CK_Contract_PaidOnlyWhenCompleted CHECK (payment_status = 'Unpaid' OR status = 'Completed'),
    CONSTRAINT CK_Contract_Rate    CHECK (commission_rate IS NULL OR commission_rate BETWEEN 0 AND 1)
);

CREATE TABLE dbo.Review (
    review_id   INT IDENTITY(1,1) CONSTRAINT PK_Review PRIMARY KEY,
    contract_id INT NOT NULL CONSTRAINT FK_Review_Contract REFERENCES dbo.Contract(contract_id)
                CONSTRAINT UQ_Review_Contract UNIQUE,                                -- BR3: one review
    rating      INT NOT NULL,
    comment     NVARCHAR(500) NULL,
    created_at  DATETIME2(0) NOT NULL CONSTRAINT DF_Review_Created DEFAULT SYSUTCDATETIME(),
    CONSTRAINT CK_Review_Rating CHECK (rating BETWEEN 1 AND 5)
);
GO
