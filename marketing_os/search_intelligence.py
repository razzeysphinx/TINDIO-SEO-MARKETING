"""Transparent lexical heuristics and observed search metrics."""
import re
from urllib.parse import urlsplit
from collections import Counter

STOP = {"the","a","an","of","and","to","for","in","is","on","with"}

def tokens(text):
    return set(re.findall(r"\w+",text.lower()))-STOP

def intent(query):
    words = tokens(query)
    for label, cues in [("transactional",{"buy","order","subscribe","book"}),
                        ("commercial",{"best","review","reviews","vs","pricing","compare"}),
                        ("informational",{"how","what","why","guide","tutorial"}),
                        ("navigational",{"login","signin","website"})]:
        if words & cues:
            return label
    return "unknown"

def cluster(queries, threshold=0.5):
    if not 0 < threshold <= 1:
        raise ValueError("Invalid threshold")
    groups = []
    for q in sorted(set(queries)):
        a = tokens(q)
        for group in groups:
            b = tokens(group[0])
            if a|b and len(a&b)/len(a|b)>=threshold:
                group.append(q)
                break
        else:
            groups.append([q])
    return groups

def research(queries, provider=None, console_rows=()):
    observed = {r["keys"][0]:r for r in console_rows if len(r.get("keys",[]))==1}
    results = []
    for q in sorted(set(queries)|set(observed)):
        row = observed.get(q,{})
        results.append({"query":q,"intent":intent(q),"intent_method":"lexical heuristic",
                        "impressions":row.get("impressions"),"clicks":row.get("clicks"),
                        "ctr":row.get("ctr"),"average_position":row.get("position"),
                        "search_volume":None,"search_results":provider.search(q) if provider else None})
    return results

def coverage(pages):
    counts = Counter()
    for p in pages:
        counts.update(tokens(p["audit"]["title"]+" "+p["description"]))
    return dict(sorted(counts.items()))

def content_gaps(own, competitors):
    base = coverage(own)
    return {name:sorted(set(coverage(pages))-set(base)) for name,pages in competitors.items()}

def changes(old, new):
    a,b = ({p["url"]:p["sha256"] for p in pages} for pages in (old,new))
    return {"added_to_sample":sorted(b.keys()-a.keys()),"missing_from_sample":sorted(a.keys()-b.keys()),
            "changed":sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])}

def visibility(domain, samples):
    """Samples must contain actual observed citation URLs; no inferred citations."""
    target = domain.lower().rstrip(".")
    if not target or "/" in target:
        raise ValueError("Expected hostname")
    def matches(url):
        host = (urlsplit(url).hostname or "").lower().rstrip(".")
        return host==target or host.endswith("."+target)
    valid = [s for s in samples if isinstance(s.get("citations"),list)]
    hits = sum(any(matches(u) for u in s["citations"]) for s in valid)
    return {"sample_count":len(valid),"citation_hits":hits,"citation_rate":hits/len(valid) if valid else None,
            "excluded_samples":len(samples)-len(valid)}

def prioritize(rows):
    """Transparent heuristic: observed impressions first, unknowns last."""
    return sorted([{"query":r["query"],"observed_impressions":r["impressions"],
                    "action":"Review search intent and landing page alignment",
                    "approval_required":True} for r in rows],
                  key=lambda r:(r["observed_impressions"] is None,-(r["observed_impressions"] or 0),r["query"]))
