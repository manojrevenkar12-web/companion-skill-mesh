-- PostgreSQL schema the store creates (SQLAlchemy create_all); kept here for review and for migrations tooling.
CREATE TABLE IF NOT EXISTS members (
  id              VARCHAR(64) PRIMARY KEY,
  country         VARCHAR(2)  NOT NULL,   -- FR, BE, ES
  language        VARCHAR(2)  NOT NULL,
  plan            VARCHAR(16) NOT NULL,
  consent_health  BOOLEAN     NOT NULL DEFAULT FALSE
);

-- Health facts exist only while consent_health is true; withdrawing consent deletes them in the same transaction.
CREATE TABLE IF NOT EXISTS memory_facts (
  member_id   VARCHAR(64) NOT NULL,
  kind        VARCHAR(16) NOT NULL CHECK (kind IN ('health', 'contract', 'programme')),
  key         VARCHAR(64) NOT NULL,
  value       TEXT        NOT NULL,
  updated_at  TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (member_id, kind, key)
);

-- Which skills answered, never the message text.
CREATE TABLE IF NOT EXISTS turns (
  id          BIGSERIAL PRIMARY KEY,
  member_id   VARCHAR(64) NOT NULL,
  channel     VARCHAR(8)  NOT NULL,
  skills      TEXT        NOT NULL,
  red_flag    BOOLEAN     NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS turns_member_id ON turns (member_id);
