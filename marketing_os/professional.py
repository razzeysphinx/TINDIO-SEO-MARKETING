"""Planning workers. Outputs are proposals, never executable campaigns."""
from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class Plan:
    worker: str
    evidence_id: str
    proposal: str
    status: str = "hypothesis"
    approval_required: bool = True

# Each worker has a distinct evidence prerequisite and deliverable.
SPECS = {
    "brand": ("positioning", "Draft positioning alternatives and validate differentiation with customers."),
    "market_research": ("market", "Design market research covering demand, alternatives and customer interviews."),
    "audience": ("audiences", "Draft provisional personas and validate them through interviews."),
    "content_strategy": ("keywords", "Build a content backlog aligned to observed queries; validate intent before scheduling."),
    "copywriting": ("positioning", "Draft landing-page headline and value-proposition variants for review."),
    "social": ("channels", "Plan channel-specific content experiments and editorial review."),
    "email": ("audiences", "Plan opt-in lead nurturing, consent checks and unsubscribe handling."),
    "paid_ads": ("budget", "Draft campaign structure and budget scenarios; no spend authorized."),
    "funnel": ("goals", "Map acquisition, activation and conversion stages; define tracking."),
    "cro_experiments": ("goals", "Propose a controlled conversion experiment with a primary metric and stopping rule."),
    "analytics": ("metrics", "Review supplied metrics and establish measurement definitions and baselines."),
    "marketing_director": ("goals", "Coordinate proposed workstreams, dependencies and approval priorities.")
}

def plan_workers(evidence):
    plans, missing = [], []
    for worker, (key, proposal) in SPECS.items():
        if key not in evidence:
            missing.append({"worker":worker,"required_evidence":key})
        else:
            plans.append(asdict(Plan(worker,key,proposal)))
    return plans, missing

def validate_plans(plans, evidence):
    return [p for p in plans if p.get("worker") in SPECS
            and p.get("evidence_id") == SPECS[p["worker"]][0]
            and p["evidence_id"] in evidence
            and p.get("proposal") == SPECS[p["worker"]][1]
            and p.get("status") == "hypothesis"
            and p.get("approval_required") is True]
