-- SQLite twin of 01_create_schema.sql (used for local demo/tests when SQL Server is not available).
DROP VIEW  IF EXISTS vw_top_freelancers;
DROP VIEW  IF EXISTS vw_job_fill_rate;
DROP VIEW  IF EXISTS vw_skill_demand_supply;
DROP TABLE IF EXISTS Review;
DROP TABLE IF EXISTS Contract;
DROP TABLE IF EXISTS Proposal;
DROP TABLE IF EXISTS JobSkill;
DROP TABLE IF EXISTS FreelancerSkill;
DROP TABLE IF EXISTS Job;
DROP TABLE IF EXISTS Skill;
DROP TABLE IF EXISTS Freelancer;
DROP TABLE IF EXISTS Client;

CREATE TABLE Client (
    client_id  INTEGER PRIMARY KEY,
    name       TEXT NOT NULL CHECK (length(trim(name)) > 0),
    email      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    company    TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE Freelancer (
    freelancer_id INTEGER PRIMARY KEY,
    name          TEXT NOT NULL CHECK (length(trim(name)) > 0),
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    headline      TEXT,
    hourly_rate   DECIMAL(10,2) CHECK (hourly_rate IS NULL OR hourly_rate > 0),
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE Skill (
    skill_id INTEGER PRIMARY KEY,
    name     TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(trim(name)) > 0)
);

CREATE TABLE FreelancerSkill (
    freelancer_id INTEGER NOT NULL REFERENCES Freelancer(freelancer_id),
    skill_id      INTEGER NOT NULL REFERENCES Skill(skill_id),
    PRIMARY KEY (freelancer_id, skill_id)
);

CREATE TABLE Job (
    job_id      INTEGER PRIMARY KEY,
    client_id   INTEGER NOT NULL REFERENCES Client(client_id),
    title       TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL,
    budget      DECIMAL(12,2) NOT NULL CHECK (budget > 0),
    status      TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'Filled', 'Closed')),
    posted_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE JobSkill (
    job_id   INTEGER NOT NULL REFERENCES Job(job_id),
    skill_id INTEGER NOT NULL REFERENCES Skill(skill_id),
    PRIMARY KEY (job_id, skill_id)
);

CREATE TABLE Proposal (
    proposal_id   INTEGER PRIMARY KEY,
    job_id        INTEGER NOT NULL REFERENCES Job(job_id),
    freelancer_id INTEGER NOT NULL REFERENCES Freelancer(freelancer_id),
    amount        DECIMAL(12,2) NOT NULL CHECK (amount > 0),
    cover_note    TEXT,
    match_score   DECIMAL(5,2) NOT NULL CHECK (match_score BETWEEN 0 AND 100),
    status        TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Accepted', 'Rejected')),
    submitted_at  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (job_id, freelancer_id)
);
CREATE UNIQUE INDEX UX_Proposal_OneAccepted ON Proposal(job_id) WHERE status = 'Accepted';

CREATE TABLE Contract (
    contract_id       INTEGER PRIMARY KEY,
    proposal_id       INTEGER NOT NULL UNIQUE REFERENCES Proposal(proposal_id),
    status            TEXT NOT NULL DEFAULT 'Offered'
                      CHECK (status IN ('Offered', 'Active', 'Completed', 'Cancelled')),
    agreed_amount     DECIMAL(12,2) NOT NULL CHECK (agreed_amount > 0),
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    started_at        TEXT,
    completed_at      TEXT,
    payment_status    TEXT NOT NULL DEFAULT 'Unpaid' CHECK (payment_status IN ('Unpaid', 'Paid')),
    commission_rate   DECIMAL(5,4) CHECK (commission_rate IS NULL OR commission_rate BETWEEN 0 AND 1),
    commission_amount DECIMAL(12,2),
    net_amount        DECIMAL(12,2),
    paid_at           TEXT,
    CHECK (payment_status = 'Unpaid' OR status = 'Completed')
);

CREATE TABLE Review (
    review_id   INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL UNIQUE REFERENCES Contract(contract_id),
    rating      INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment     TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
