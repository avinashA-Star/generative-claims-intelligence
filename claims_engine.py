"""Generative Claims Intelligence - core engine.

Pipeline: rule-based risk scoring -> LLM analysis (summary, red flags,
recommendation, customer letter) -> combined report.
Works without an API key (falls back to a template-based analysis).
"""
import json
import os
from datetime import date

MODEL = os.getenv("CLAIMS_MODEL", "claude-sonnet-4-6")


def _d(s):
    return date.fromisoformat(s)


def rule_based_risk(claim: dict) -> dict:
    """Transparent, explainable fraud/risk indicators. Score 0-100."""
    score, flags = 0, []

    days_since_start = (_d(claim["incident_date"]) - _d(claim["policy_start"])).days
    if days_since_start < 30:
        score += 25
        flags.append(f"Incident only {days_since_start} days after policy start")

    report_delay = (_d(claim["reported_date"]) - _d(claim["incident_date"])).days
    if report_delay > 14:
        score += 15
        flags.append(f"Reported {report_delay} days after incident")

    if claim["amount"] >= 0.9 * claim["policy_limit"]:
        score += 20
        flags.append("Claim amount is close to the policy limit")

    if claim["prior_claims"] >= 3:
        score += 20
        flags.append(f"{claim['prior_claims']} prior claims")

    if not claim.get("police_report") and claim["claim_type"] in ("Auto", "Property", "Theft"):
        score += 15
        flags.append("No police report for a claim type that normally needs one")

    if len(claim["description"].split()) < 12:
        score += 10
        flags.append("Very vague incident description")

    score = min(score, 100)
    level = "HIGH" if score >= 60 else "MEDIUM" if score >= 30 else "LOW"
    return {"score": score, "level": level, "flags": flags}


SYSTEM_PROMPT = """You are an expert insurance claims analyst.
Given a claim and its rule-based risk indicators, respond with ONLY a JSON object
(no markdown, no preamble) with keys:
  "summary": 2-3 sentence neutral summary of the claim,
  "entities": {"locations": [], "parties": [], "damages": []},
  "red_flags": list of concerns you see (may add to the rule-based ones),
  "recommendation": one of "APPROVE", "REQUEST_MORE_INFO", "ESCALATE_TO_SIU",
  "reasoning": short explanation,
  "customer_letter": a polite, empathetic draft letter to the claimant about next steps.
Never accuse the claimant of fraud; stay factual."""


def llm_analyze(claim: dict, risk: dict) -> dict:
    import anthropic  # imported lazily so offline mode needs no package

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    msg = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"CLAIM:\n{json.dumps(claim, indent=2)}\n\n"
                       f"RULE-BASED RISK:\n{json.dumps(risk, indent=2)}",
        }],
    )
    text = "".join(b.text for b in msg.content if b.type == "text")
    text = text.replace("```json", "").replace("```", "").strip()
    return json.loads(text)


def fallback_analyze(claim: dict, risk: dict) -> dict:
    """Template analysis used when no API key / API failure."""
    rec = {"HIGH": "ESCALATE_TO_SIU", "MEDIUM": "REQUEST_MORE_INFO", "LOW": "APPROVE"}[risk["level"]]
    return {
        "summary": f"{claim['claim_type']} claim of {claim['amount']:,} by {claim['claimant']}. "
                   f"{claim['description']}",
        "entities": {"locations": [], "parties": [claim["claimant"]], "damages": []},
        "red_flags": risk["flags"],
        "recommendation": rec,
        "reasoning": f"Rule-based risk level is {risk['level']} (score {risk['score']}).",
        "customer_letter": (
            f"Dear {claim['claimant']},\n\nThank you for submitting claim {claim['claim_id']}. "
            "We are reviewing it and will contact you if we need any further documents.\n\n"
            "Warm regards,\nClaims Team"
        ),
    }


def analyze_claim(claim: dict, use_llm: bool = True) -> dict:
    risk = rule_based_risk(claim)
    mode = "offline"
    analysis = None
    if use_llm and os.getenv("ANTHROPIC_API_KEY"):
        try:
            analysis, mode = llm_analyze(claim, risk), "llm"
        except Exception as e:  # network / JSON errors -> graceful fallback
            print(f"[warn] LLM failed, using fallback: {e}")
    if analysis is None:
        analysis = fallback_analyze(claim, risk)
    return {"claim_id": claim["claim_id"], "mode": mode, "risk": risk, "analysis": analysis}


if __name__ == "__main__":
    with open("sample_claims.json") as f:
        for c in json.load(f):
            print(json.dumps(analyze_claim(c), indent=2))
