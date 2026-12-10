"""Validate explicit business configuration; never infer budgets or metrics."""
import math

def validate_profile(profile):
    if not isinstance(profile,dict):
        raise ValueError("Profile must be an object")
    if profile.get("automatic_publishing",False) is not False or profile.get("automatic_spending",False) is not False:
        raise ValueError("Automatic publishing and spending are prohibited")
    result = {}
    for key in ("industry","market","positioning"):
        if key in profile:
            if not isinstance(profile[key],str) or not profile[key].strip():
                raise ValueError("Invalid "+key)
            result[key]=profile[key].strip()
    for key in ("goals","audiences","channels"):
        if key in profile:
            values=profile[key]
            if not isinstance(values,list) or any(not isinstance(v,str) or not v.strip() for v in values):
                raise ValueError("Invalid "+key)
            if values:
                result[key]=values
    if "budget" in profile:
        b=profile["budget"]
        if not isinstance(b,dict) or not isinstance(b.get("currency"),str) or len(b["currency"])!=3 or type(b.get("amount")) not in (int,float) or not math.isfinite(b["amount"]) or b["amount"]<0:
            raise ValueError("Invalid budget")
        result["budget"]={"amount":b["amount"],"currency":b["currency"]}
    return result
