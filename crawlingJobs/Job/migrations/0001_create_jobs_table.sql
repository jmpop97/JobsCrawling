-- Migration 0001: create jobs table with fields backed by JSON where needed.
-- This script assumes a MySQL 8+ instance (JSON columns and utf8mb4 support).

CREATE TABLE IF NOT EXISTS `jobs` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    `title` VARCHAR(512) NOT NULL,
    `company` VARCHAR(256) NOT NULL,
    `link` TEXT,
    `posted` DATE,
    `deadline` DATE,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `job_careers` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    `job_id` BIGINT UNSIGNED NOT NULL,
    `career` VARCHAR(128) NOT NULL,
    PRIMARY KEY (`id`),
    KEY `idx_job_careers_job_id` (`job_id`),
    CONSTRAINT `fk_job_careers_job` FOREIGN KEY (`job_id`) REFERENCES `jobs` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `job_tags` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    `job_id` BIGINT UNSIGNED NOT NULL,
    `tag` VARCHAR(64) NOT NULL,
    PRIMARY KEY (`id`),
    KEY `idx_job_tags_job_id` (`job_id`),
    CONSTRAINT `fk_job_tags_job` FOREIGN KEY (`job_id`) REFERENCES `jobs` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `job_locations` (
    `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    `job_id` BIGINT UNSIGNED NOT NULL,
    `location` VARCHAR(256) NOT NULL,
    PRIMARY KEY (`id`),
    KEY `idx_job_locations_job_id` (`job_id`),
    CONSTRAINT `fk_job_locations_job` FOREIGN KEY (`job_id`) REFERENCES `jobs` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
