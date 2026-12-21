# Data dictionary

Nine entities, two junction tables. Money is `DECIMAL`, never float.

| Table | Columns (type) | Keys / constraints |
|---|---|---|
| **Client** | client_id INT, name, email, company, created_at | PK client_id; UNIQUE email; name not blank |
| **Freelancer** | freelancer_id INT, name, email, headline, hourly_rate DECIMAL(10,2), created_at | PK; UNIQUE email; hourly_rate > 0 when present |
| **Skill** | skill_id INT, name | PK; UNIQUE name (case-insensitive) |
| **FreelancerSkill** | freelancer_id, skill_id | composite PK; FK to Freelancer, Skill |
| **Job** | job_id, client_id, title, description, budget DECIMAL(12,2), status, posted_at | PK; FK Client; budget > 0; status in Open/Filled/Closed |
| **JobSkill** | job_id, skill_id | composite PK; FK to Job, Skill |
| **Proposal** | proposal_id, job_id, freelancer_id, amount DECIMAL(12,2), cover_note, match_score DECIMAL(5,2), status, submitted_at | PK; FKs; **UNIQUE(job_id, freelancer_id)** (BR2); **unique index on job_id where status='Accepted'** (BR1); amount > 0; score 0-100 |
| **Contract** | contract_id, proposal_id, status, agreed_amount, created_at, started_at, completed_at, payment_status, commission_rate DECIMAL(5,4), commission_amount, net_amount, paid_at | PK; **UNIQUE proposal_id** (one contract per proposal); status in Offered/Active/Completed/Cancelled; Paid only when Completed |
| **Review** | review_id, contract_id, rating INT, comment, created_at | PK; **UNIQUE contract_id** (BR3); rating 1-5 |

## Why this is 3NF
- Every non-key column depends on its own table's key only. Client details live in Client, not in Job; freelancer details live in Freelancer, not in Proposal.
- Skills are many-to-many with both freelancers and jobs, so each has its own junction table. Without them we would repeat skill lists in a column (breaks 1NF).
- Proposal, Contract and Review are separate lifecycle records: one job has many proposals, one proposal has at most one contract, one contract has at most one review.
- Lifetime earnings is **not stored**; it is `SUM(agreed_amount)` of Paid contracts, so it can never go out of sync.

## Deliberate snapshots (not 3NF violations)
`Proposal.match_score` and the payment columns on `Contract` (`commission_rate`, `commission_amount`, `net_amount`) are **historical facts**: the score at the moment of submission and the rate in force on the day of payment. They must not change when skills or tier tables change later.

## Contract lifecycle
`Offered -> Active -> Completed`; `Offered/Active -> Cancelled`. Completed and Cancelled are terminal. Cancelling closes the job (status Closed).
