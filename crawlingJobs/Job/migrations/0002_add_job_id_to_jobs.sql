-- Migration 0002: add string job_id column to jobs table.
-- Rationale: the domain Job uses `job_id: str` so keep it explicitly on the table.
-- Notes:
-- - This migration is safe for existing rows: it backfills from `id`.
-- - Uses MySQL 8+ syntax.

ALTER TABLE `jobs`
    ADD COLUMN `job_id` VARCHAR(64) NULL AFTER `id`;

UPDATE `jobs`
SET `job_id` = CAST(`id` AS CHAR)
WHERE `job_id` IS NULL;

ALTER TABLE `jobs`
    MODIFY `job_id` VARCHAR(64) NOT NULL;

CREATE UNIQUE INDEX `idx_jobs_job_id` ON `jobs` (`job_id`);
