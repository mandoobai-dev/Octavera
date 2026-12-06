-- Octavera schema, Milestone 1. Plan: docs/MASTER_SPEC_EN.md sec. 11.
-- Plain PostgreSQL, also valid on Supabase. No secrets are stored here:
-- provider_settings holds only a reference name of the secret, never the key.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TYPE user_role AS ENUM ('owner', 'admin', 'member', 'viewer');
CREATE TYPE run_status AS ENUM ('queued', 'running', 'succeeded', 'failed', 'cancelled');
CREATE TYPE idea_status AS ENUM ('draft', 'researching', 'scored', 'approved', 'rejected', 'in_development', 'built');
CREATE TYPE evidence_kind AS ENUM ('verified', 'assumption');
CREATE TYPE veto_reason AS ENUM ('illegal', 'requires_paid_service', 'serious_security_flaw', 'critical_requirement_failed');

-- Current user id comes from the session setting app.user_id (set by the backend after auth).
CREATE FUNCTION app_uid() RETURNS uuid LANGUAGE sql STABLE AS
$$ SELECT NULLIF(current_setting('app.user_id', true), '')::uuid $$;

CREATE FUNCTION touch_updated_at() RETURNS trigger LANGUAGE plpgsql AS
$$ BEGIN NEW.updated_at = now(); RETURN NEW; END $$;

CREATE TABLE users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  display_name text NOT NULL,
  role user_role NOT NULL DEFAULT 'member',
  locale text NOT NULL DEFAULT 'ar' CHECK (locale IN ('ar', 'en')),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE managers (
  key text PRIMARY KEY,
  name_en text NOT NULL,
  name_ar text NOT NULL,
  responsibility_en text NOT NULL,
  responsibility_ar text NOT NULL,
  system_prompt text,                       -- filled in Milestone 2
  provider text,
  model text,
  enabled boolean NOT NULL DEFAULT true
);

CREATE TABLE ideas (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name text NOT NULL,
  description text NOT NULL,
  problem_solved text NOT NULL,
  target_audience text NOT NULL,
  proposed_features jsonb NOT NULL DEFAULT '[]',
  category text NOT NULL CHECK (category IN ('tools', 'productivity', 'game2d', 'other')),
  competitors jsonb NOT NULL DEFAULT '[]',
  differentiation text,
  monetization_options jsonb NOT NULL DEFAULT '[]',
  technical_complexity smallint CHECK (technical_complexity BETWEEN 1 AND 5),
  estimated_effort_days integer CHECK (estimated_effort_days >= 0),
  free_feasibility text,
  risks jsonb NOT NULL DEFAULT '[]',
  status idea_status NOT NULL DEFAULT 'draft',
  source text NOT NULL DEFAULT 'manual' CHECK (source IN ('manual', 'scheduled', 'category', 'user', 'competitor_inspired')),
  duplicate_of uuid REFERENCES ideas(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE manager_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  manager_key text NOT NULL REFERENCES managers(key),
  idea_id uuid REFERENCES ideas(id) ON DELETE CASCADE,
  status run_status NOT NULL DEFAULT 'queued',
  provider text,
  model text,
  input_chars integer NOT NULL DEFAULT 0,   -- size only, never the content
  input_tokens integer NOT NULL DEFAULT 0,
  output_tokens integer NOT NULL DEFAULT 0,
  output jsonb,
  error text,
  started_at timestamptz,
  finished_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE idea_scores (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  idea_id uuid NOT NULL REFERENCES ideas(id) ON DELETE CASCADE,
  manager_key text NOT NULL REFERENCES managers(key),
  criterion text NOT NULL CHECK (criterion IN ('problem_importance', 'audience_potential', 'differentiation', 'monetization',
    'development_simplicity', 'free_feasibility', 'viral_potential', 'scalability')),
  rating numeric(4,2) NOT NULL CHECK (rating BETWEEN 0 AND 10),
  rationale text,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (idea_id, manager_key, criterion)
);

CREATE TABLE research_sources (
  key text PRIMARY KEY,                      -- e.g. github, pypi
  name text NOT NULL,
  base_url text NOT NULL CHECK (base_url ~ '^https://'),
  enabled boolean NOT NULL DEFAULT false,
  rate_limit_per_hour integer CHECK (rate_limit_per_hour > 0),
  respects_robots boolean NOT NULL DEFAULT true,
  terms_note text
);

CREATE TABLE evidence_records (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  idea_id uuid NOT NULL REFERENCES ideas(id) ON DELETE CASCADE,
  criterion text NOT NULL,
  kind evidence_kind NOT NULL,
  source_key text REFERENCES research_sources(key),
  url text,
  excerpt text,
  retrieved_at timestamptz,
  created_by text NOT NULL REFERENCES managers(key),
  created_at timestamptz NOT NULL DEFAULT now(),
  -- a verified record needs a URL, an excerpt and a retrieval time; nothing is invented
  CONSTRAINT verified_needs_proof CHECK (kind <> 'verified' OR (url IS NOT NULL AND excerpt IS NOT NULL AND retrieved_at IS NOT NULL))
);

CREATE TABLE projects (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  idea_id uuid NOT NULL UNIQUE REFERENCES ideas(id) ON DELETE CASCADE,
  owner_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name text NOT NULL,
  package_id text CHECK (package_id ~ '^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$'),
  template text NOT NULL CHECK (template IN ('tools', 'productivity', 'game2d')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE project_versions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  version_number integer NOT NULL CHECK (version_number > 0),
  change_note text,
  git_commit text,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (project_id, version_number)        -- a working version is never overwritten
);

CREATE TABLE generated_files (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  version_id uuid NOT NULL REFERENCES project_versions(id) ON DELETE CASCADE,
  path text NOT NULL CHECK (path !~ '(^/|\.\.|\\)'),   -- no absolute paths, no traversal
  sha256 char(64) NOT NULL,
  size_bytes bigint NOT NULL CHECK (size_bytes >= 0),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (version_id, path)
);

CREATE TABLE build_jobs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  version_id uuid NOT NULL REFERENCES project_versions(id) ON DELETE CASCADE,
  status run_status NOT NULL DEFAULT 'queued',
  attempt integer NOT NULL DEFAULT 1 CHECK (attempt > 0),
  ci_run_url text,
  apk_sha256 char(64),
  aab_sha256 char(64),
  signing_status text CHECK (signing_status IN ('debug', 'upload_key', 'unsigned')),
  started_at timestamptz,
  finished_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  -- "succeeded" requires a real APK checksum: no build is reported without an artifact
  CONSTRAINT success_needs_artifact CHECK (status <> 'succeeded' OR apk_sha256 IS NOT NULL)
);

CREATE TABLE build_logs (
  id bigserial PRIMARY KEY,
  job_id uuid NOT NULL REFERENCES build_jobs(id) ON DELETE CASCADE,
  step text NOT NULL,
  level text NOT NULL DEFAULT 'info' CHECK (level IN ('info', 'warning', 'error')),
  message text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE test_results (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id uuid NOT NULL REFERENCES build_jobs(id) ON DELETE CASCADE,
  suite text NOT NULL,
  passed integer NOT NULL CHECK (passed >= 0),
  failed integer NOT NULL CHECK (failed >= 0),
  skipped integer NOT NULL DEFAULT 0 CHECK (skipped >= 0),
  executed_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE provider_settings (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  provider text NOT NULL CHECK (provider IN ('gemini', 'ollama', 'huggingface')),
  model text NOT NULL,
  priority integer NOT NULL CHECK (priority >= 0),
  enabled boolean NOT NULL DEFAULT false,
  secret_ref text,                            -- NAME of the secret in the host's secret store, never the key itself
  commercial_use_checked boolean NOT NULL DEFAULT false,  -- model licence check (spec sec. 7)
  UNIQUE (provider, model),
  CONSTRAINT no_key_material CHECK (secret_ref IS NULL OR secret_ref ~ '^[A-Z][A-Z0-9_]{2,63}$')
);

CREATE TABLE usage_quotas (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  provider text NOT NULL,
  day date NOT NULL,
  max_requests integer NOT NULL CHECK (max_requests >= 0),
  max_tokens bigint NOT NULL CHECK (max_tokens >= 0),
  used_requests integer NOT NULL DEFAULT 0,
  used_tokens bigint NOT NULL DEFAULT 0,
  UNIQUE (provider, day)
);

CREATE TABLE audit_logs (
  id bigserial PRIMARY KEY,
  actor_id uuid REFERENCES users(id) ON DELETE SET NULL,
  action text NOT NULL,
  entity text NOT NULL,
  entity_id text,
  details jsonb NOT NULL DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now()
);

-- Veto reasons are stored apart from scores so a veto cannot be outvoted.
CREATE TABLE idea_vetoes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  idea_id uuid NOT NULL REFERENCES ideas(id) ON DELETE CASCADE,
  reason veto_reason NOT NULL,
  raised_by text NOT NULL REFERENCES managers(key),
  note text,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (idea_id, reason)
);

-- Indexes for the lookups the app screens make.
CREATE INDEX ideas_owner_status_idx ON ideas (owner_id, status, created_at DESC);
CREATE INDEX ideas_category_idx ON ideas (category);
CREATE INDEX manager_runs_idea_idx ON manager_runs (idea_id, created_at DESC);
CREATE INDEX manager_runs_manager_status_idx ON manager_runs (manager_key, status);
CREATE INDEX idea_scores_idea_idx ON idea_scores (idea_id);
CREATE INDEX evidence_idea_idx ON evidence_records (idea_id, criterion);
CREATE INDEX projects_owner_idx ON projects (owner_id);
CREATE INDEX versions_project_idx ON project_versions (project_id, version_number DESC);
CREATE INDEX build_jobs_version_idx ON build_jobs (version_id, created_at DESC);
CREATE INDEX build_jobs_status_idx ON build_jobs (status) WHERE status IN ('queued', 'running');
CREATE INDEX build_logs_job_idx ON build_logs (job_id, id);
CREATE INDEX test_results_job_idx ON test_results (job_id);
CREATE INDEX audit_logs_entity_idx ON audit_logs (entity, entity_id, created_at DESC);

CREATE TRIGGER ideas_touch BEFORE UPDATE ON ideas FOR EACH ROW EXECUTE FUNCTION touch_updated_at();
CREATE TRIGGER projects_touch BEFORE UPDATE ON projects FOR EACH ROW EXECUTE FUNCTION touch_updated_at();

-- Row level security: owners see their own ideas and projects.
ALTER TABLE ideas ENABLE ROW LEVEL SECURITY;
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
CREATE POLICY ideas_owner ON ideas USING (owner_id = app_uid()) WITH CHECK (owner_id = app_uid());
CREATE POLICY projects_owner ON projects USING (owner_id = app_uid()) WITH CHECK (owner_id = app_uid());
