"""Bounded independent model calls over derived evidence, no action tools."""
from .professional import SPECS
from .workers import default_workers

def collaborate(evidence,provider,max_calls=5,max_input_chars=12000):
    import json
    if not 1<=max_calls<=21 or not 100<=max_input_chars<=50000:
        raise ValueError("Invalid usage limits")
    roles=list(dict.fromkeys([w.name for w in default_workers()]+list(SPECS)))
    findings=[]
    calls=0
    for role in roles[:max_calls]:
        payload={"role":role,"task":"Propose evidence-linked hypotheses for this specialty; no execution.",
                 "evidence":evidence,"peer_hypotheses":findings[-2:]}
        if len(json.dumps(payload,ensure_ascii=True))>max_input_chars:
            break
        calls+=1
        try:
            output=provider.generate(payload)
            findings.append({"role":role,"draft":str(output)[:4000] if output is not None else None,"verified":False,"approval_required":True})
        except Exception as exc:
            findings.append({"role":role,"error":type(exc).__name__,"verified":False,"approval_required":True})
    return {"calls":calls,"drafts":findings,"execution_enabled":False}
