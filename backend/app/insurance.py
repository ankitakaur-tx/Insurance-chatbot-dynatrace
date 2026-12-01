import json
from opentelemetry import trace

from .tracing import tracer

POLICY_KNOWLEDGE = [
    {
        "topic": "hospitalization",
        "text": "The sample SecureHealth policy covers medically necessary inpatient hospitalization after a 24-hour admission, subject to the sum insured, waiting periods, room-rent limits, network rules, and listed exclusions. Emergency admission is subject to policy terms and timely notification."
    },
    {
        "topic": "pre-existing conditions",
        "text": "Pre-existing diseases may be covered only after the waiting period stated in the policy schedule. The waiting period varies by product and must be verified against the customer's actual policy document."
    },
    {
        "topic": "maternity",
        "text": "Maternity benefits are not included in every health plan. Where available, they may have a waiting period, sub-limits, and limits on the number of deliveries. Check the policy schedule and endorsements."
    },
    {
        "topic": "cashless claims",
        "text": "For cashless treatment, the insured should visit a network hospital and submit a pre-authorization request. Approval is subject to insurer review and policy terms. Cashless approval is not a guarantee that every expense will be payable."
    },
    {
        "topic": "exclusions",
        "text": "Common exclusions can include non-medical consumables, cosmetic procedures not medically necessary, self-inflicted injury, and treatment specifically excluded by the policy. The exact exclusions are defined in the policy wording."
    },
    {
        "topic": "claims documents",
        "text": "A reimbursement claim may require the claim form, discharge summary, final hospital bill, payment receipts, prescriptions, diagnostic reports, and identity/policy details. The insurer may request additional documents."
    }
]

@tracer.start_as_current_span("retrieve_policy")
def retrieve(question: str, limit: int = 3):
    words = {w.lower().strip(".,?!") for w in question.split() if len(w) > 3}
    ranked = []
    for item in POLICY_KNOWLEDGE:
        score = sum(1 for word in words if word in (item["topic"] + " " + item["text"]).lower())
        ranked.append((score, item))
    ranked.sort(key=lambda x: x[0], reverse=True)
    matched = [item for score, item in ranked[:limit] if score > 0]
    result = matched or POLICY_KNOWLEDGE[:2]
    # OTel attributes must be primitives or lists of primitives, so the score map goes in as JSON.
    trace.get_current_span().set_attributes({
        "retrieval.search_terms": sorted(words),
        "retrieval.scores": json.dumps({item["topic"]: score for score, item in ranked}),
        "retrieval.fallback_used": not matched,
        "retrieval.topics": [d["topic"] for d in result],
    })
    return result
