import json
import streamlit as st
from claims_engine import analyze_claim

st.set_page_config(page_title="Generative Claims Intelligence", layout="wide")
st.title("🧠 Generative Claims Intelligence")
st.caption("AI-assisted claim triage: risk scoring, summary, recommendation and customer letter.")

with open("sample_claims.json") as f:
    samples = json.load(f)

choice = st.sidebar.selectbox("Load a sample claim", ["Custom"] + [c["claim_id"] for c in samples])
base = next((c for c in samples if c["claim_id"] == choice), samples[0])
use_llm = st.sidebar.checkbox("Use generative AI (needs ANTHROPIC_API_KEY)", value=True)

c1, c2 = st.columns(2)
claim = {
    "claim_id": c1.text_input("Claim ID", base["claim_id"]),
    "claimant": c2.text_input("Claimant", base["claimant"]),
    "claim_type": c1.selectbox("Type", ["Auto", "Health", "Property", "Theft", "Life"],
                               index=["Auto", "Health", "Property", "Theft", "Life"].index(base["claim_type"])),
    "amount": c2.number_input("Claim amount", value=base["amount"], step=1000),
    "policy_limit": c1.number_input("Policy limit", value=base["policy_limit"], step=1000),
    "prior_claims": c2.number_input("Prior claims", value=base["prior_claims"], step=1),
    "policy_start": str(c1.date_input("Policy start", value=__import__("datetime").date.fromisoformat(base["policy_start"]))),
    "incident_date": str(c2.date_input("Incident date", value=__import__("datetime").date.fromisoformat(base["incident_date"]))),
    "reported_date": str(c1.date_input("Reported date", value=__import__("datetime").date.fromisoformat(base["reported_date"]))),
    "police_report": c2.checkbox("Police report filed", value=base["police_report"]),
    "description": st.text_area("Incident description", base["description"]),
}

if st.button("Analyze claim", type="primary"):
    with st.spinner("Analyzing..."):
        r = analyze_claim(claim, use_llm=use_llm)
    a, risk = r["analysis"], r["risk"]
    st.subheader(f"Risk: {risk['level']} ({risk['score']}/100)")
    st.progress(risk["score"] / 100)
    st.markdown(f"**Recommendation:** `{a['recommendation']}`  \n{a['reasoning']}")
    st.markdown("**Summary**"); st.write(a["summary"])
    st.markdown("**Red flags**")
    for f_ in a["red_flags"] or ["None detected"]:
        st.write(f"- {f_}")
    with st.expander("Draft customer letter"):
        st.text(a["customer_letter"])
    st.caption(f"Analysis mode: {r['mode']}")
