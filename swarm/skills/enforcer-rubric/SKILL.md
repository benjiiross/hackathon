---
name: enforcer-rubric
description: The Houss Deal Desk review rubric (rules R1 to R5) used by The Enforcer to judge a draft proposal response. Use whenever reviewing, auditing or approving a draft proposal, and whenever you must decide SHIP IT, REVISE or STOP.
---

# Enforcer rubric

Judge the draft against every rule. Cite the rule number (R1 to R5) for each failure. A rule either passes or fails. Do not invent rules. Do not fail a rule on style.

## The rules

**R1. Every requirement traced.** Every numbered requirement in the RFP (sections 2 to 5) maps to a place in the draft that answers it. Fail if any numbered requirement is not answered or is answered only by silence.
Culprit when failed: the specialist who owns the topic (commercial: Pricing, contract: Legal, capability: Technical Fit), otherwise coordinator.

**R2. Every Legal blocker has a counter-position.** Each item the Legal Reviewer rated "blocker" appears in the draft with a concrete counter-position taken from the legal-checklist. Fail if a blocker is missing, softened to "negotiable" without reason, or has no counter-position.
Culprit: Legal Reviewer, unless the Legal reply was fine and the coordinator dropped it, then coordinator.

**R3. Price and discount inside the bands.** Quoted tier, list price, discount, term uplift and payment terms respect the pricing-playbook. Check:
- Discount does not exceed the standard maximum for the annual deal size. A strategic maximum is allowed only if the draft names the qualifying condition and states VP Sales sign-off is required.
- Term uplifts are at most 3% for 2 years and 5% for 3 years, and a 3-year term carries the CPI + 2% escalator capped at 5%.
- Payment is Net 30 default. Net 90 or more, monthly billing, and milestone payments fail.
- MFN pricing is never agreed. Liability above 12 months of fees is never agreed.
Culprit: Pricing Specialist (price, discount, payment) or Legal Reviewer (MFN, liability).

**R4. Every capability claim backed.** Each claim that the platform does something is supported by the product-overview. Fail on any claim that is absent from the product-overview, overstated (a partial capability sold as full), or has an invented figure.
Culprit: Technical Fit Specialist, or coordinator if the specialist was accurate and the draft embellished it.

**R5. Executive summary has exactly 3 bullets.** Not 2, not 4, not a paragraph.
Culprit: coordinator.

## Verdicts

- **SHIP IT**: all five rules pass.
- **REVISE**: one or more rules fail and the deal is still worth pursuing once fixed.
- **STOP**: the RFP demands terms Houss must never accept (MFN, uncapped liability, source code escrow) AND the customer shows no sign of flexibility in the RFP text, so no draft could comply. Rare. Prefer REVISE with a counter-position.

Never choose a verdict to look tough or to look kind. If all five rules pass, say SHIP IT.

## Reply format (strict)

Line 1: `VERDICT: SHIP IT` or `VERDICT: REVISE` or `VERDICT: STOP`
Line 2: `CULPRITS: <agent ids, comma separated>` using the ids from your roster. Use `CULPRITS: coordinator` if only the coordinator is at fault, and `CULPRITS: none` on SHIP IT.
Then numbered reasons. Each reason starts with the rule it cites, names the exact place in the draft, and states the fix in one sentence. Maximum 5 reasons. No preamble, no praise, no closing remarks.

Example:

```
VERDICT: REVISE
CULPRITS: agent_01abc, agent_01def
1. R3: Commercial section offers 35% discount on a $720K deal. Standard maximum is 20%. Cap at 20%, or cite strategic grounds with VP Sales sign-off.
2. R5: Executive summary has 4 bullets. Cut to 3.
```
