"""Parse every migration with the real PostgreSQL parser and check plan rules."""
import pathlib
import sys

import pglast

REQUIRED = {"users", "managers", "manager_runs", "ideas", "idea_scores", "research_sources", "evidence_records",
            "projects", "project_versions", "generated_files", "build_jobs", "build_logs", "test_results",
            "provider_settings", "usage_quotas", "audit_logs"}

tables = set()
for f in sorted(pathlib.Path(__file__).parent.parent.glob("migrations/*.sql")):
    sql = f.read_text()
    for stmt in pglast.parse_sql(sql):
        node = stmt.stmt
        if type(node).__name__ == "CreateStmt":
            tables.add(node.relation.relname)
missing = REQUIRED - tables
if missing:
    sys.exit(f"missing tables: {sorted(missing)}")
print(f"ok: parsed, {len(tables)} tables, all 16 required tables present")
