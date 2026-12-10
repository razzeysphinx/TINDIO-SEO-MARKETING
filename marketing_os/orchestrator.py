from dataclasses import asdict
from .workers import default_workers, QAWorker
from .providers import DisabledProvider

def run(pages, competitors, profile, provider=None, workers=None):
    workers = default_workers() if workers is None else workers
    sources = {p["url"] for p in pages} | set(competitors) | {"business_profile"}
    items, errors = [], []
    for worker in workers:
        try:
            items.extend(worker.run(pages, competitors, profile))
        except Exception as exc:
            errors.append({"worker":worker.name,"error":type(exc).__name__})
    validated = QAWorker().validate(items, sources)
    unique = list(dict.fromkeys(validated))
    recommendations = [asdict(r) for r in unique]
    recommendations.sort(key=lambda r: ({"high":0,"medium":1,"low":2}[r["confidence"]], r["worker"], r["source"]))
    report = {"recommendations":recommendations,"worker_errors":errors,
              "rejected_count":len(items)-len(validated),"ai_summary":None,
              "limitations":["Rule-based observations, not ranking predictions","All actions require human approval"]}
    try:
        # Bound provider input; only send derived findings, not raw HTML.
        report["ai_summary"] = (provider or DisabledProvider()).generate(recommendations[:50])
    except Exception as exc:
        report["worker_errors"].append({"worker":"provider","error":type(exc).__name__})
    return report
