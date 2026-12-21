/* =====================================================================
   Multi-table transaction demo (SQL Server): explicit COMMIT, then ROLLBACK.
   Run after 01-03. Run in Azure Data Studio / SSMS / sqlcmd. Adds a few rows tagged TXN-DEMO.
   ===================================================================== */
USE GigWorkforceDB;
GO
SET NOCOUNT ON;
SET XACT_ABORT ON;
GO

/* ---------- Part A: accept a proposal atomically (COMMIT) ---------- */
BEGIN TRY
    BEGIN TRANSACTION;

    DECLARE @client_id INT, @job_id INT, @p_good INT, @p_other INT;

    INSERT INTO Client (name, email, company)
    VALUES (N'TXN-DEMO Client', CONCAT(N'txn.demo.', CONVERT(NVARCHAR(36), NEWID()), N'@example.com'), N'TXN-DEMO Co');
    SET @client_id = SCOPE_IDENTITY();

    INSERT INTO Job (client_id, title, description, budget, status)
    VALUES (@client_id, N'TXN-DEMO job', N'Created inside a transaction', 50000.00, 'Open');
    SET @job_id = SCOPE_IDENTITY();

    INSERT INTO JobSkill (job_id, skill_id) VALUES (@job_id, 1), (@job_id, 3);   -- Python, SQL

    INSERT INTO Proposal (job_id, freelancer_id, amount, match_score) VALUES (@job_id, 2, 48000.00, 100.00);
    SET @p_good = SCOPE_IDENTITY();
    INSERT INTO Proposal (job_id, freelancer_id, amount, match_score) VALUES (@job_id, 1, 45000.00, 50.00);
    SET @p_other = SCOPE_IDENTITY();

    -- accept one proposal: job filled, winner accepted, others rejected, contract created
    UPDATE Job      SET status = 'Filled'   WHERE job_id = @job_id AND status = 'Open';
    UPDATE Proposal SET status = 'Accepted' WHERE proposal_id = @p_good;
    UPDATE Proposal SET status = 'Rejected' WHERE job_id = @job_id AND proposal_id <> @p_good AND status = 'Pending';
    INSERT INTO Contract (proposal_id, status, agreed_amount) VALUES (@p_good, 'Offered', 48000.00);

    COMMIT TRANSACTION;
    PRINT 'Part A committed.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

SELECT p.proposal_id, p.status AS proposal_status, j.status AS job_status
FROM Proposal p JOIN Job j ON j.job_id = p.job_id
WHERE j.title = N'TXN-DEMO job';
GO

/* ---------- Part B: a failing transaction is fully rolled back (BR1 guard) ---------- */
DECLARE @jobs_before INT = (SELECT COUNT(*) FROM Job);
BEGIN TRY
    BEGIN TRANSACTION;

    DECLARE @c INT = (SELECT TOP 1 client_id FROM Client WHERE name = N'TXN-DEMO Client');
    INSERT INTO Job (client_id, title, description, budget, status)
    VALUES (@c, N'TXN-DEMO job (rolled back)', N'Should never persist', 10000.00, 'Open');
    DECLARE @j INT = SCOPE_IDENTITY();
    INSERT INTO Proposal (job_id, freelancer_id, amount, match_score, status) VALUES (@j, 1, 9000.00, 100.00, 'Accepted');
    -- A second accepted proposal for the same job violates UX_Proposal_OneAccepted -> error -> CATCH
    INSERT INTO Proposal (job_id, freelancer_id, amount, match_score, status) VALUES (@j, 2, 9500.00, 100.00, 'Accepted');

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    PRINT 'Part B rolled back: ' + ERROR_MESSAGE();
END CATCH;

SELECT @jobs_before AS jobs_before,
       (SELECT COUNT(*) FROM Job) AS jobs_after,
       (SELECT COUNT(*) FROM Job WHERE title = N'TXN-DEMO job (rolled back)') AS rolled_back_rows_found;
GO

/* ---------- Part C: explicit ROLLBACK ---------- */
BEGIN TRANSACTION;
    DECLARE @n_before INT = (SELECT COUNT(*) FROM Skill);
    INSERT INTO Skill (name) VALUES (N'TXN-DEMO Skill');
    SELECT COUNT(*) AS skills_inside_transaction FROM Skill;
ROLLBACK TRANSACTION;
SELECT COUNT(*) AS skills_after_rollback FROM Skill;
GO
