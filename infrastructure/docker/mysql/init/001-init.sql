-- HomeAssist Phase 1 MySQL initialization
-- Creates only infrastructure-level settings. Business tables arrive via Alembic later.

SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

ALTER DATABASE homeassist_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

-- Ensure application user has expected privileges on the app database.
GRANT ALL PRIVILEGES ON homeassist_db.* TO 'homeassist'@'%';
FLUSH PRIVILEGES;
