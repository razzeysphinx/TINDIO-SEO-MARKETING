-- Proposed PostgreSQL schema, not yet connected to the application.
CREATE TABLE IF NOT EXISTS workspaces (id text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS research_jobs (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 workspace_id text NOT NULL REFERENCES workspaces(id),
 payload jsonb NOT NULL,
 status text NOT NULL DEFAULT 'queued',
 attempts integer NOT NULL DEFAULT 0,
 due timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE research_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE research_jobs FORCE ROW LEVEL SECURITY;
CREATE POLICY workspace_scope ON research_jobs
 USING (workspace_id = current_setting('app.workspace_id', true))
 WITH CHECK (workspace_id = current_setting('app.workspace_id', true));
