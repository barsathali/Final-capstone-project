# Gig Workforce & Freelance Talent Marketplace

## Project Overview

The **Gig Workforce & Freelance Talent Marketplace** is a menu-driven, Python console application that connects clients who need project-based services with freelancers who have relevant skills. Clients can register and publish jobs with required skills and a budget. Freelancers can register, maintain their skill profiles, browse jobs and submit proposals. The system calculates skill-match scores, supports proposal selection and contract creation, tracks contract progress and payments, calculates platform commission, and allows a review after a contract is completed.

The application uses **Microsoft SQL Server** as the primary relational database and **MongoDB** for activity/audit logging. A **SQLite backend** is also provided for local demonstrations and automated tests when SQL Server is not available.

## Abstract

The increasing use of freelance and gig-based work creates a need for a structured platform where clients can publish project requirements and freelancers can offer their services. This project implements a console-based Gig Workforce & Freelance Talent Marketplace using Python. It supports client and freelancer registration, skill management, job posting, proposal submission, skill-match scoring, proposal ranking and selection, contract lifecycle management, payment recording, platform commission calculation, reviews and analytical reports.

The relational database is designed using Third Normal Form (3NF) principles. SQL Server stores the core marketplace data and maintains integrity through primary keys, foreign keys, unique constraints, check constraints and indexes. MongoDB stores activity log documents. The Python application follows a layered architecture that separates entity models, service/data-access logic, utilities, custom exceptions and the console interface. Automated tests are provided using `pytest`.

The project demonstrates the integration of Python with relational and document databases while applying database normalization, transaction management, business rules, exception handling and automated testing.

## Project Objectives

- Register clients and freelancers.
- Allow freelancers to maintain reusable skill profiles.
- Allow clients to post jobs with budgets and required skills.
- Allow freelancers to submit proposals for available jobs.
- Calculate proposal skill-match percentages and rank proposals.
- Prevent duplicate proposals from the same freelancer for the same job.
- Accept at most one proposal per job and create a contract.
- Manage contract status and record payments.
- Calculate platform commission and freelancer net payment.
- Allow one review after a contract is completed.
- Generate reports for freelancer earnings/ratings, job fill rate and skill demand versus supply.
- Store application activity in MongoDB.

## Technology Stack

| Area | Technology | Purpose |
|---|---|---|
| Programming | Python 3.13 target | Application and business logic |
| Relational database | Microsoft SQL Server | Core marketplace records |
| Document database | MongoDB | Activity/audit log |
| SQL connectivity | `pyodbc` | Python connection to SQL Server |
| MongoDB connectivity | `pymongo` | Python connection to MongoDB |
| Local/test database | SQLite | Local demo and automated tests |
| Testing | `pytest` | Automated test execution |
| Version control | Git and GitHub | Source-code management |

## Main Functional Modules

1. **Client management** – client registration.
2. **Freelancer management** – freelancer registration and profile details.
3. **Skill management** – reusable skill records and freelancer skill mapping.
4. **Job management** – job creation, required skills and job browsing.
5. **Proposal management** – proposal submission and skill-match calculation.
6. **Proposal selection** – proposal ranking, acceptance and rejection of other proposals.
7. **Contract management** – contract creation and lifecycle updates.
8. **Payment management** – payment recording, commission and net amount calculation.
9. **Review management** – rating and feedback after contract completion.
10. **Reports** – three SQL reporting views.
11. **Activity logging** – MongoDB log insertion, lookup and aggregation, with a local-file fallback.

## Agile Sprint Delivery Plan & Milestones

The project work is organized into three structured sprints. Each outcome below is mapped to its implementation evidence in this repository.

### Sprint 1 – Database Design & Domain Model

**Goal:** Design the normalized relational database and establish the domain model.

| Ref | Outcome | Evidence |
|---|---|---|
| S1-O1 | Design the relational schema using 3NF principles, keys and integrity constraints. | `database/01_create_schema.sql`, `docs/data_dictionary.md` |
| S1-O2 | Prepare the ER diagram showing the main entities, junction tables and their relationships. | `docs/er_diagram.png` |
| S1-O3 | Create SQL Server tables and insert representative seed data. | `database/01_create_schema.sql`, `database/02_seed_data.sql` |
| S1-O4 | Create SQL views for analytical reports R1–R3. | `database/03_views_and_reports.sql` |
| S1-O5 | Implement Python entity classes with encapsulated attributes and accessors. | `entity/` |

### Sprint 2 – Data Access, Business Rules & Audit Logging

**Goal:** Implement database connectivity, service operations, business rules and activity logging.

| Ref | Outcome | Evidence |
|---|---|---|
| S2-O1 | Configure application settings and connection utilities for SQL Server and MongoDB. | `config/config.example.ini`, `util/property_reader.py`, `util/db_connection.py`, `util/mongo_connection.py` |
| S2-O2 | Define the service interface for marketplace operations. | `dao/marketplace_service.py` |
| S2-O3 | Create custom exceptions for validation, business-rule and not-found cases. | `exception/marketplace_exceptions.py` |
| S2-O4 | Implement marketplace service operations and parameterized SQL queries. | `dao/marketplace_service_impl.py` |
| S2-O5 | Implement MongoDB activity logging and local-file fallback. | `dao/activity_log_dao.py`, `dao/local_activity_log.py` |

### Sprint 3 – Application, Testing & Delivery

**Goal:** Integrate the console application, validate functionality and prepare the demonstration.

| Ref | Outcome | Evidence |
|---|---|---|
| S3-O1 | Integrate the service layer with the menu-driven console application. | `main/main_module.py` |
| S3-O2 | Provide a scripted demonstration of the marketplace workflow. | `main/demo.py`, `docs/demo_script.md` |
| S3-O3 | Create automated tests for business rules, validation, database behavior, reports, exceptions and activity logging. | `tests/` |
| S3-O4 | Configure and document automated test execution and captured results. | `pytest.ini`, `docs/test_evidence.md` |
| S3-O5 | Prepare project overview, database documentation and ER diagram for delivery. | `README.md`, `docs/` |

## ER Diagram and Database Design

The SQL Server schema contains **nine tables: seven main business tables and two junction tables**. The diagram is stored at [`docs/er_diagram.png`](docs/er_diagram.png).

### Tables

- Main tables: `Client`, `Freelancer`, `Skill`, `Job`, `Proposal`, `Contract`, `Review`.
- Junction tables: `FreelancerSkill`, `JobSkill`.

### Relationships and Cardinalities

| Relationship | Cardinality | Explanation |
|---|---|---|
| Client – Job | One-to-many (1:M) | One client can post many jobs; each job belongs to one client. |
| Job – Proposal | One-to-many (1:M) | One job can receive many proposals; each proposal belongs to one job. |
| Freelancer – Proposal | One-to-many (1:M) | One freelancer can submit proposals for multiple jobs; each proposal belongs to one freelancer. |
| Freelancer – Skill | Many-to-many (M:N) | Implemented through `FreelancerSkill`. |
| Job – Skill | Many-to-many (M:N) | Implemented through `JobSkill`. |
| Proposal – Contract | Optional one-to-one (1:0..1) | A proposal may have no contract or at most one contract; `Contract.proposal_id` is unique. |
| Contract – Review | Optional one-to-one (1:0..1) | A contract may have no review or at most one review; `Review.contract_id` is unique. |

### Keys and Constraints

- Primary keys uniquely identify each row.
- Foreign keys enforce valid relationships between related tables.
- Composite primary keys in `FreelancerSkill` and `JobSkill` prevent duplicate mappings.
- `UNIQUE(job_id, freelancer_id)` prevents duplicate proposals by the same freelancer for one job.
- A filtered unique index on accepted proposals ensures at most one accepted proposal per job.
- Unique foreign keys enforce at most one contract per proposal and one review per contract.
- Check constraints validate budgets, amounts, statuses, ratings and skill-match scores.
- Monetary fields use `DECIMAL` for accurate financial calculations.

For the complete column-level details, see [`docs/data_dictionary.md`](docs/data_dictionary.md).

## Business Rules

- **BR1 – One accepted proposal per job:** Proposal acceptance updates the job, selected proposal and other proposals and creates a contract as one transaction. A filtered unique index enforces the one-accepted-proposal rule in SQL Server.
- **BR2 – One proposal per freelancer per job:** Enforced through application validation and `UNIQUE(job_id, freelancer_id)`.
- **BR3 – One review per completed contract:** A review is allowed only after completion and the unique `contract_id` constraint prevents a second review.
- **BR4 – Tiered commission:** Commission is calculated from lifetime paid earnings using `Decimal` arithmetic and half-up rounding. The supplied commission thresholds/rates are placeholders and must be confirmed with the trainer before final deployment.

## SQL Reports and Transactions

The file `database/03_views_and_reports.sql` creates:

- **R1 – Top freelancers:** paid earnings, average rating and review information.
- **R2 – Job fill rate:** filled jobs as a percentage of eligible open and filled jobs.
- **R3 – Skill demand versus supply:** jobs requesting each skill compared with freelancers offering it.

The file `database/04_transactions_demo.sql` demonstrates transaction handling using `BEGIN TRANSACTION`, `COMMIT` and `ROLLBACK`.

## Project Architecture

```text
config/       Configuration template
 database/    SQL Server schema, seed data, reports, transaction demo and SQLite scripts
 docs/        ER diagram, data dictionary, demo script and test evidence
 entity/      Domain entity classes
 dao/         Service interface, service implementation and activity-log DAOs
 exception/   Custom application exceptions
 util/        Database connections, configuration, validation and calculations
 main/        Console application and demo
 tests/       Automated test cases
 scripts/     ER diagram generation helper
```

The application follows a layered design: entity classes represent domain data, the DAO/service layer implements operations and business rules, utility modules manage configuration and connections, exception classes handle application errors, and the main module provides the console interface.

## Setup and Execution

### Option 1 – Run the local SQLite demo

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m main.main_module --backend sqlite
```

To run the scripted walkthrough:

```bash
python -m main.main_module --backend sqlite --demo
```

### Option 2 – Run with SQL Server and MongoDB

1. Install and start Microsoft SQL Server.
2. Install the Microsoft ODBC Driver 18 for SQL Server.
3. Start MongoDB.
4. Copy `config/config.example.ini` to `config/config.ini` and enter your database settings. Do not commit passwords or secrets to GitHub.
5. Create the database schema, seed data and views by running:

```bash
python -m util.db_setup
```

Alternatively, execute these scripts in order using SQL Server Management Studio, Azure Data Studio or `sqlcmd`:

```text
database/01_create_schema.sql
database/02_seed_data.sql
database/03_views_and_reports.sql
```

6. Start the application:

```bash
python -m main.main_module
```

If MongoDB is unavailable and fallback is enabled, the application records activity in `data/activity_log.jsonl` and reports the selected logging backend at startup.

## Unit Testing

Run the tests from the project root:

```bash
python -m pytest -v
```

The repository includes a captured test-evidence file reporting **117 passed tests** in its build environment using Python 3.12.3, SQLite and a MongoDB mock/local-file path. Re-run the tests in your own environment and retain the fresh terminal output for your review. The captured test evidence does not by itself confirm a live SQL Server and MongoDB integration test on every machine.

## Demonstration Flow

The console menu supports a complete workflow:

1. Register a client and freelancer.
2. Add freelancer skills.
3. Post a job and define its required skills.
4. Submit proposals and view skill-match ranking.
5. Accept a proposal and create a contract.
6. Update the contract lifecycle.
7. Record payment and commission.
8. Submit a review after completion.
9. View analytical reports.
10. View MongoDB activity logs.

See [`docs/demo_script.md`](docs/demo_script.md) for the suggested 10-minute demonstration sequence.

## Limitations and Future Enhancements

- The current application is console-based.
- Payments are recorded in the application; no external payment gateway is integrated.
- Commission tiers are placeholders and require confirmation.
- The SQL Server and live MongoDB connection paths should be validated in the target environment.
- Future enhancements could include authentication, notifications, dispute management, file attachments and payment-gateway integration.

## Conclusion

The Gig Workforce & Freelance Talent Marketplace demonstrates the end-to-end workflow of a basic freelance marketplace, from user registration and job posting to proposals, contracts, payments and reviews. It combines a normalized relational database, document-based activity logging and a layered Python application, while demonstrating database constraints, transaction handling, business-rule validation, reporting and automated testing.
