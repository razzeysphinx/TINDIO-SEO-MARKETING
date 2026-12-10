"""Unified Phase 3–5 orchestration using explicit evidence inputs."""
from .business import validate_profile
from .orchestrator import run
from .search_intelligence import research, cluster, coverage, content_gaps, changes, visibility, prioritize
from .professional import plan_workers, validate_plans
from .approvals import register

def integrated_run(pages, competitors, profile, queries=(), search_provider=None,
                   console_rows=(), previous=None, citation_samples=None, domain=None,
                   ai_provider=None, approval_db=None):
    profile=validate_profile(profile)
    keywords=research(queries,search_provider,console_rows)
    search={"keywords":keywords,"clusters":cluster([r["query"] for r in keywords]),
            "coverage":coverage(pages),"gaps":content_gaps(pages,competitors),
            "changes":changes(previous,pages) if previous is not None else None,
            "visibility":visibility(domain,citation_samples) if citation_samples is not None else None,
            "opportunities":prioritize(keywords)}
    evidence={k:{"source":"business_profile","value":v} for k,v in profile.items()}
    if keywords:
        evidence["keywords"]={"source":"search_intelligence","value":keywords}
    measured=[r for r in keywords if r["impressions"] is not None or r["clicks"] is not None]
    if measured:
        evidence["metrics"]={"source":"supplied_search_console_rows","value":measured}
    plans,missing=plan_workers(evidence)
    plans=validate_plans(plans,evidence)
    report=run(pages,competitors,profile,ai_provider)
    report.update({"search_intelligence":search,"professional_plans":plans,"missing_evidence":missing,
                   "evidence":evidence,"execution_enabled":False})
    if approval_db is not None:
        report["approval_ids"]=[register(approval_db,p) for p in report["recommendations"]+plans]
    return report
