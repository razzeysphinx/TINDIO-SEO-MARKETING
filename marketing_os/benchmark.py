def summarize(pages):
    n = len(pages)
    def coverage(predicate):
        return round(100 * sum(bool(predicate(p)) for p in pages) / n, 2) if n else None
    return {"sample_size": n, "title_coverage": coverage(lambda p:p["audit"]["title"]),
            "description_coverage": coverage(lambda p:p["description"]),
            "canonical_coverage": coverage(lambda p:p["canonical"]),
            "structured_data_coverage": coverage(lambda p:p["structured_data"]),
            "single_h1_coverage": coverage(lambda p:p["audit"]["headings"]["h1"] == 1)}

def compare(own, competitors):
    baseline = summarize(own)
    rows = {}
    for name, pages in competitors.items():
        metrics = summarize(pages)
        rows[name] = {"metrics": metrics, "gaps_percentage_points": {
            k: round(metrics[k]-v,2) if v is not None and metrics[k] is not None else None
            for k,v in baseline.items() if k != "sample_size"}}
    return {"baseline": baseline, "competitors": rows, "limitations": "Sampled HTML coverage only; not ranking or conversion evidence."}
