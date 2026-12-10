"""Deterministic evidence-first workers; no network or publishing side effects."""
from dataclasses import dataclass, asdict
from typing import Protocol
from .benchmark import compare

@dataclass(frozen=True)
class Recommendation:
    worker: str
    source: str
    evidence: str
    action: str
    confidence: str = "medium"
    effort: str = "medium"
    approval_required: bool = True

class Worker(Protocol):
    name: str
    def run(self, pages, competitors, profile): ...

class RuleWorker:
    def __init__(self, name, rules):
        self.name, self.rules = name, rules
    def run(self, pages, competitors, profile):
        return [Recommendation(self.name, p["url"], evidence, action)
                for p in pages for predicate, evidence, action in self.rules if predicate(p)]

class CompetitorWorker:
    name = "competitor"
    def run(self, pages, competitors, profile):
        report = compare(pages, competitors)
        return [Recommendation(self.name, name, f"{metric}: competitor leads by {gap} percentage points",
                    "Investigate the sampled coverage gap before changing pages.")
                for name, row in report["competitors"].items()
                for metric, gap in row["gaps_percentage_points"].items() if gap is not None and gap > 0]

class MarketingWorker:
    name = "marketing"
    def run(self, pages, competitors, profile):
        goals = profile.get("goals", [])
        if not goals:
            return []
        return [Recommendation(self.name, "business_profile", "Configured goals: " + ", ".join(goals),
                 "Define a baseline and measurement plan for each goal before launching campaigns.", "high")]

class QAWorker:
    name = "qa"
    def run(self, pages, competitors, profile):
        return [Recommendation(self.name, p["url"], "Static HTML snapshot only",
                "Validate rendered content and first-party analytics before implementation.", "high", "low") for p in pages]
    def validate(self, items, sources):
        return [r for r in items if r.source in sources and r.evidence.strip() and r.action.strip()
                and r.approval_required and r.confidence in ("low","medium","high")]

def default_workers():
    return [
        RuleWorker("seo", [(lambda p:not p["audit"]["title"], "Empty title", "Write a descriptive title."),
                           (lambda p:not p["description"], "Missing meta description", "Draft an accurate summary.")]),
        RuleWorker("aeo", [(lambda p:not p["audit"]["headings"]["h2"], "No H2 headings", "Research customer questions and consider answer-focused sections.")]),
        RuleWorker("geo", [(lambda p:not p["structured_data"], "No parsed JSON-LD", "Evaluate relevant entity markup; measure AI citations separately.")]),
        RuleWorker("technical_seo", [(lambda p:not p["canonical"], "No canonical link extracted", "Review canonicalization requirements.")]),
        RuleWorker("content", [(lambda p:p["audit"]["headings"]["h1"] != 1, "H1 count differs from one", "Review heading hierarchy and page purpose.")]),
        CompetitorWorker(), MarketingWorker(),
        RuleWorker("cro", [(lambda p:not p["links"], "No anchor links extracted", "Manually review navigation and conversion paths; forms and buttons are not assessed.")]),
        QAWorker()
    ]
