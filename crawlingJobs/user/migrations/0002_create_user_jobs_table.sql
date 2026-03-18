-- Migration 0002: create n:m table between users and jobs with action flags.
-- Stores timestamps for when the user applied/viewed/bookmarked a job.

CREATE TABLE IF NOT EXISTS `user_jobs` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` VARCHAR(64) NOT NULL,
  `job_pk` BIGINT UNSIGNED NOT NULL,
  `applied_at` TIMESTAMP NULL DEFAULT NULL,
  `viewed_at` TIMESTAMP NULL DEFAULT NULL,
  `bookmarked_at` TIMESTAMP NULL DEFAULT NULL,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_user_jobs_user_job` (`user_id`, `job_pk`),
  KEY `idx_user_jobs_user` (`user_id`),
  KEY `idx_user_jobs_job` (`job_pk`),
  CONSTRAINT `fk_user_jobs_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_user_jobs_job` FOREIGN KEY (`job_pk`) REFERENCES `jobs` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

