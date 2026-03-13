-- Migration 0003: prefix jobs.job_id with the source namespace.
-- Writer stores Saramin ids as "saramin_<raw_id>".

UPDATE jobs
LEFT JOIN jobs j2
  ON j2.job_id = CONCAT('saramin_', jobs.job_id)
SET jobs.job_id = CONCAT('saramin_', jobs.job_id)
WHERE jobs.job_id NOT LIKE 'saramin\\_%'
  AND j2.id IS NULL;
