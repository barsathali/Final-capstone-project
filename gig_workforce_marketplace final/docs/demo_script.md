# 10-minute demo script

Start: `python -m main.main_module` (after `python -m util.db_setup` for SQL Server).
Seed data has 6 clients, 8 freelancers, 12 skills, 10 jobs, 23 proposals, 6 contracts.

| Time | Do | Say |
|---|---|---|
| 0:00 | Show menu | Console app, layered: entity / dao / exception / util / main / tests. SQL Server is the source of truth, MongoDB is the audit log. |
| 0:45 | Show `docs/er_diagram.png` | 9 entities, 2 junction tables, 3NF, DECIMAL for money. |
| 1:45 | **1** register client, **2** register freelancer, **3** add skills `Python, SQL, AWS`, **4** post job (budget 90000, skills `Python, SQL, AWS`) | FR1, FR2. Skills are created once and shared. |
| 3:00 | **6** submit proposals for 2-3 freelancers, then submit the same freelancer again | Duplicate rejected: service check + UNIQUE(job_id, freelancer_id). |
| 3:30 | **7** rank proposals | Match % = matched skills / required x 100. Tie-break: rating, then earlier proposal. |
| 4:15 | **8** accept the top proposal | One transaction: job Filled, winner Accepted, others Rejected, contract Offered. Try accepting again: rejected. |
| 5:45 | **11** review the new contract (rejected: not completed). **9** Activate, then Complete. **10** record payment | BR3. Commission tier is read from config; Decimal, half-up rounding. |
| 7:00 | **11** review now works; try a second review | Rejected: UNIQUE(contract_id). |
| 7:45 | **12**, **13**, **14** | R1 earnings + rating, R2 filled/eligible, R3 demand vs supply (views). |
| 8:30 | **15** latest entries, by record ID, counts | MongoDB insert, find by id, date range, aggregation. |
| 9:00 | New terminal: `python -m pytest -v` | 117 tests. |
| 9:30 | Wrap up | Limits: tier numbers are placeholders until the trainer confirms; console only. |

Backup if the live demo misbehaves: `python -m main.main_module --demo` runs the whole journey automatically.
Existing seed contracts for quick demos: contract 4 (Offered), 3 (Active), 5 (Completed, unpaid, no review).
