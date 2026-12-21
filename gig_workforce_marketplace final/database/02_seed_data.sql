/* Seed data (portable INSERTs: runs on SQL Server and SQLite).
   6 clients, 8 freelancers, 12 skills, 10 jobs, 23 proposals, 6 contracts, 2 reviews.
   Rows are inserted in id order so identity values are 1..n. */
INSERT INTO Client (name, email, company, created_at) VALUES
('Aarav Mehta',  'aarav.mehta@brightlabs.in',  'BrightLabs',      '2026-08-03 09:00:00'),
('Priya Nair',   'priya.nair@urbancart.in',    'UrbanCart',       '2026-08-05 10:30:00'),
('Rohan Iyer',   'rohan.iyer@finedge.io',      'FinEdge',         '2026-08-09 11:15:00'),
('Sara Thomas',  'sara.thomas@greenleaf.co',   'GreenLeaf Foods', '2026-08-12 14:00:00'),
('Karthik Raja', 'karthik.raja@medisync.in',   'MediSync',        '2026-08-20 16:45:00'),
('Neha Kapoor',  'neha.kapoor@learnloop.in',   'LearnLoop',       '2026-09-01 12:00:00');

INSERT INTO Freelancer (name, email, headline, hourly_rate, created_at) VALUES
('Ananya Rao',       'ananya.rao@mail.com',       'Full-stack web developer',       1800.00, '2026-08-01 09:00:00'),
('Vikram Singh',     'vikram.singh@mail.com',     'Python backend engineer',        2200.00, '2026-08-01 09:30:00'),
('Meera Pillai',     'meera.pillai@mail.com',     'UI/UX designer',                 1500.00, '2026-08-02 10:00:00'),
('Arjun Das',        'arjun.das@mail.com',        'Data engineer',                  2500.00, '2026-08-02 11:00:00'),
('Divya Menon',      'divya.menon@mail.com',      'Mobile app developer',           2000.00, '2026-08-03 12:00:00'),
('Imran Sheikh',     'imran.sheikh@mail.com',     'DevOps engineer',                2300.00, '2026-08-04 13:00:00'),
('Lakshmi Narayan',  'lakshmi.narayan@mail.com',  'Technical writer',               1200.00, '2026-08-05 14:00:00'),
('Farhan Ali',       'farhan.ali@mail.com',       'QA automation engineer',         1600.00, '2026-08-06 15:00:00');

INSERT INTO Skill (name) VALUES
('Python'), ('Java'), ('SQL'), ('React'), ('Node.js'), ('Figma'),
('Docker'), ('AWS'), ('Data Analysis'), ('Flutter'), ('Technical Writing'), ('Selenium');

INSERT INTO FreelancerSkill (freelancer_id, skill_id) VALUES
(1,4),(1,5),(1,3),
(2,1),(2,3),(2,7),(2,8),
(3,6),(3,4),
(4,1),(4,3),(4,9),(4,8),
(5,10),(5,2),(5,5),
(6,7),(6,8),(6,1),
(7,11),(7,9),
(8,12),(8,1),(8,2);

INSERT INTO Job (client_id, title, description, budget, status, posted_at) VALUES
(1, 'Customer analytics dashboard',  'Build a React dashboard backed by a Node.js API and SQL reports.',      80000.00, 'Filled', '2026-09-10 09:00:00'),
(2, 'Product recommendation API',    'REST API in Python that serves recommendations from SQL, hosted on AWS.', 120000.00, 'Filled', '2026-09-25 10:00:00'),
(3, 'Fintech analytics pipeline',    'Batch pipeline for transaction data: Python, SQL and data analysis.',   150000.00, 'Filled', '2026-10-15 11:00:00'),
(4, 'Mobile ordering app',           'Cross-platform ordering app (Flutter) with a Node.js backend.',          90000.00, 'Filled', '2026-11-30 09:30:00'),
(5, 'CI/CD pipeline setup',          'Containerise services and build a deployment pipeline on AWS.',          60000.00, 'Filled', '2026-10-08 10:30:00'),
(6, 'API documentation portal',      'Write developer documentation and tutorials for a public API.',          40000.00, 'Open',   '2026-12-08 09:00:00'),
(1, 'Regression test suite',         'Automated UI and API regression tests using Selenium, Python and Java.', 55000.00, 'Open',   '2026-12-10 09:00:00'),
(2, 'Marketing site redesign',       'Redesign the marketing site in Figma and implement it in React.',        45000.00, 'Open',   '2026-12-11 09:00:00'),
(3, 'Data warehouse migration',      'Migrate reporting data to a new warehouse: SQL, AWS, Python, analysis.', 130000.00, 'Open',  '2026-12-12 09:00:00'),
(4, 'Inventory service in Java',     'Inventory microservice with a SQL data layer.',                          70000.00, 'Closed', '2026-11-15 09:00:00');

INSERT INTO JobSkill (job_id, skill_id) VALUES
(1,4),(1,5),(1,3),
(2,1),(2,3),(2,8),
(3,1),(3,3),(3,9),
(4,10),(4,5),
(5,7),(5,8),
(6,11),
(7,12),(7,1),(7,2),
(8,6),(8,4),
(9,3),(9,8),(9,9),(9,1),
(10,2),(10,3);

INSERT INTO Proposal (job_id, freelancer_id, amount, cover_note, match_score, status, submitted_at) VALUES
(1, 1,  70000.00, 'I have built three similar dashboards.',              100.00, 'Accepted', '2026-09-12 10:00:00'),
(1, 3,  65000.00, 'Strong on the React front end.',                       33.33, 'Rejected', '2026-09-12 12:00:00'),
(1, 2,  72000.00, 'Can cover the SQL and API layer.',                     33.33, 'Rejected', '2026-09-13 09:00:00'),
(2, 2, 100000.00, 'Ready to start next week.',                           100.00, 'Accepted', '2026-09-27 10:00:00'),
(2, 4, 105000.00, 'Experienced with recommendation pipelines.',          100.00, 'Rejected', '2026-09-27 15:00:00'),
(2, 6,  95000.00, 'Good AWS background.',                                  66.67, 'Rejected', '2026-09-28 09:00:00'),
(3, 4, 130000.00, 'Data engineering is my day job.',                     100.00, 'Accepted', '2026-10-17 10:00:00'),
(3, 2, 125000.00, 'Python and SQL specialist.',                           66.67, 'Rejected', '2026-10-18 11:00:00'),
(4, 5,  80000.00, 'Flutter and Node.js in production apps.',             100.00, 'Accepted', '2026-12-02 10:00:00'),
(4, 1,  85000.00, 'Backend focused.',                                      50.00, 'Rejected', '2026-12-03 10:00:00'),
(5, 6,  55000.00, 'I set up CI/CD for a living.',                        100.00, 'Accepted', '2026-10-10 10:00:00'),
(5, 2,  58000.00, 'Docker and AWS experience.',                          100.00, 'Rejected', '2026-10-11 10:00:00'),
(6, 7,  38000.00, 'Documentation is my specialty.',                      100.00, 'Pending',  '2026-12-09 10:00:00'),
(7, 8,  50000.00, 'Complete Selenium, Python and Java coverage.',        100.00, 'Pending',  '2026-12-11 10:00:00'),
(7, 2,  45000.00, 'Python test automation.',                              33.33, 'Pending',  '2026-12-11 14:00:00'),
(7, 5,  48000.00, 'Java test frameworks.',                                33.33, 'Pending',  '2026-12-12 09:00:00'),
(8, 3,  42000.00, 'Design and React implementation in one hand.',        100.00, 'Pending',  '2026-12-12 10:00:00'),
(8, 1,  40000.00, 'React specialist.',                                    50.00, 'Pending',  '2026-12-12 11:00:00'),
(9, 4, 120000.00, 'Led two warehouse migrations.',                       100.00, 'Pending',  '2026-12-13 10:00:00'),
(9, 2, 110000.00, 'Strong on SQL, AWS and Python.',                       75.00, 'Pending',  '2026-12-13 12:00:00'),
(9, 6, 105000.00, 'AWS and Python automation.',                           50.00, 'Pending',  '2026-12-14 09:00:00'),
(10, 5,  65000.00, 'Java services are my strength.',                      50.00, 'Accepted', '2026-11-17 10:00:00'),
(10, 8,  62000.00, 'Java and testing experience.',                        50.00, 'Rejected', '2026-11-18 10:00:00');

INSERT INTO Contract (proposal_id, status, agreed_amount, created_at, started_at, completed_at,
                      payment_status, commission_rate, commission_amount, net_amount, paid_at) VALUES
(1,  'Completed',  70000.00, '2026-09-21 10:00:00', '2026-09-22 09:00:00', '2026-10-30 17:00:00', 'Paid',   0.2000, 14000.00, 56000.00, '2026-11-02 11:00:00'),
(4,  'Completed', 100000.00, '2026-10-06 10:00:00', '2026-10-07 09:00:00', '2026-11-20 17:00:00', 'Paid',   0.2000, 20000.00, 80000.00, '2026-11-23 12:00:00'),
(7,  'Active',    130000.00, '2026-11-10 10:00:00', '2026-11-11 09:00:00', NULL,                  'Unpaid', NULL,    NULL,     NULL,     NULL),
(9,  'Offered',    80000.00, '2026-12-14 10:00:00', NULL,                  NULL,                  'Unpaid', NULL,    NULL,     NULL,     NULL),
(11, 'Completed',  55000.00, '2026-10-20 10:00:00', '2026-10-21 09:00:00', '2026-12-05 17:00:00', 'Unpaid', NULL,    NULL,     NULL,     NULL),
(22, 'Cancelled',  65000.00, '2026-11-25 10:00:00', NULL,                  NULL,                  'Unpaid', NULL,    NULL,     NULL,     NULL);

INSERT INTO Review (contract_id, rating, comment, created_at) VALUES
(1, 5, 'Delivered ahead of schedule and communicated clearly.', '2026-11-03 10:00:00'),
(2, 4, 'Solid API, minor delays at the start.',                  '2026-11-24 10:00:00');
