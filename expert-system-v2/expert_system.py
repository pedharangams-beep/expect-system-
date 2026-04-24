"""
MediSys Expert System — Python Console Version
===============================================
Run: python expert_system.py
"""

import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional

# ─── Data Structures ───────────────────────────────────

@dataclass
class Fact:
    name: str
    value: bool
    cf: float
    source: str = "user"

    def __post_init__(self):
        self.cf = max(-1.0, min(1.0, self.cf))

@dataclass
class Condition:
    fact_name: str
    expected_value: bool = True
    weight: float = 1.0

@dataclass
class Rule:
    rule_id: str
    conditions: List[Condition]
    hypothesis: str
    rule_cf: float
    explanation: str = ""

    def __post_init__(self):
        self.rule_cf = max(-1.0, min(1.0, self.rule_cf))

@dataclass
class AuditStep:
    stage: str
    description: str
    rule_id: Optional[str] = None
    cf_before: Optional[float] = None
    cf_after: Optional[float] = None
    note: str = ""

# ─── CF Math ───────────────────────────────────────────

class CFEngine:
    @staticmethod
    def combine(a: float, b: float) -> float:
        if a >= 0 and b >= 0:
            r = a + b * (1.0 - a)
        elif a < 0 and b < 0:
            r = a + b * (1.0 + a)
        else:
            d = 1.0 - min(abs(a), abs(b))
            r = (a + b) / d if d else 0.0
        return max(-1.0, min(1.0, r))

    @staticmethod
    def premise_cf(conditions: List[Condition], wm: Dict) -> float:
        total_w = sum(c.weight for c in conditions)
        wcf = 0.0
        for c in conditions:
            f = wm.get(c.fact_name)
            contrib = 0.0 if f is None else (f.cf if f.value == c.expected_value else -f.cf)
            wcf += contrib * (c.weight / total_w)
        return max(-1.0, min(1.0, wcf))

    @staticmethod
    def fire(premise_cf: float, rule_cf: float) -> float:
        return max(-1.0, min(1.0, premise_cf * rule_cf))

# ─── Knowledge Base ────────────────────────────────────

class KnowledgeBase:
    def __init__(self):
        self.rules: List[Rule] = [
            Rule("R01", [Condition("fever",w=2),Condition("cough",w=1.5),Condition("sore_throat",w=1)],
                 "upper_respiratory_infection", 0.80, "Classic URI triad"),
            Rule("R02", [Condition("fever",w=2),Condition("headache",w=1.5),Condition("stiff_neck",w=2),Condition("light_sensitivity",w=1.5)],
                 "meningitis_risk", 0.90, "Meningitis red flag"),
            Rule("R03", [Condition("chest_pain",w=3),Condition("shortness_of_breath",w=2),Condition("sweating",w=1.5)],
                 "cardiac_event_risk", 0.85, "Cardiac emergency signs"),
            Rule("R04", [Condition("cough",w=2),Condition("shortness_of_breath",w=2),Condition("wheezing",w=2)],
                 "asthma_exacerbation", 0.75, "Asthma pattern"),
            Rule("R05", [Condition("fever",w=1.5),Condition("body_aches",w=2),Condition("fatigue",w=1.5),Condition("cough",w=1)],
                 "influenza", 0.78, "Flu: systemic symptoms"),
            Rule("R06", [Condition("nausea",w=1.5),Condition("vomiting",w=2),Condition("diarrhea",w=2),Condition("abdominal_pain",w=1.5)],
                 "gastroenteritis", 0.82, "GI symptom cluster"),
            Rule("R07", [Condition("upper_respiratory_infection",w=1),Condition("fever",w=1.5)],
                 "needs_medical_review", 0.65, "URI + fever → review"),
            Rule("R08", [Condition("meningitis_risk",w=3)],
                 "emergency_referral", 0.95, "Meningitis → emergency"),
            Rule("R09", [Condition("cardiac_event_risk",w=3)],
                 "emergency_referral", 0.98, "Cardiac → emergency"),
        ]

# ─── Inference Engine ──────────────────────────────────

FIRE_THRESHOLD   = 0.20
REPORT_THRESHOLD = 0.15

class InferenceEngine:
    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        self.cf = CFEngine()
        self.wm: Dict[str, Fact] = {}
        self.trail: List[AuditStep] = []
        self.hyp_cfs: Dict[str, float] = {}

    def add_fact(self, name: str, value: bool, cf: float):
        if name in self.wm:
            old = self.wm[name].cf
            combined = self.cf.combine(old, cf)
            self.wm[name] = Fact(name, value, combined, "combined")
            self.trail.append(AuditStep("1-FactAcquisition",
                f"Updated '{name}': {old:.2f} ⊕ {cf:.2f} = {combined:.2f}",
                cf_before=old, cf_after=combined,
                note="Independent evidence combined using MYCIN formula."))
        else:
            self.wm[name] = Fact(name, value, cf)
            self.trail.append(AuditStep("1-FactAcquisition",
                f"Added '{name}' CF={cf:.2f}",
                cf_after=cf,
                note=f"User certainty CF={cf:.2f}. Near 0=uncertain, near 1=confident."))

    def run(self) -> Dict[str, float]:
        iteration = 0
        while True:
            iteration += 1
            new_facts = False
            for rule in self.kb.rules:
                pCF = self.cf.premise_cf(rule.conditions, self.wm)
                if abs(pCF) < FIRE_THRESHOLD:
                    self.trail.append(AuditStep("2-RuleMatching",
                        f"Rule {rule.rule_id} skipped (premise CF={pCF:.2f} < {FIRE_THRESHOLD})",
                        rule_id=rule.rule_id, cf_before=pCF,
                        note="Insufficient evidence to fire this rule."))
                    continue

                cCF = self.cf.fire(pCF, rule.rule_cf)
                self.trail.append(AuditStep("2-RuleMatching",
                    f"Rule {rule.rule_id} FIRED → '{rule.hypothesis}'",
                    rule_id=rule.rule_id, cf_before=pCF, cf_after=cCF,
                    note=f"{pCF:.2f} × {rule.rule_cf:.2f} = {cCF:.2f}. {rule.explanation}"))

                prev = self.hyp_cfs.get(rule.hypothesis, 0.0)
                final = cCF
                if prev != 0.0:
                    final = self.cf.combine(prev, cCF)
                    self.trail.append(AuditStep("3-CFCombination",
                        f"Combined '{rule.hypothesis}': {prev:.2f} ⊕ {cCF:.2f} = {final:.2f}",
                        rule_id=rule.rule_id, cf_before=prev, cf_after=final,
                        note="Multiple rules → same hypothesis. MYCIN combination applied."))

                self.hyp_cfs[rule.hypothesis] = final
                if rule.hypothesis not in self.wm or abs(final) > abs(self.wm[rule.hypothesis].cf):
                    self.wm[rule.hypothesis] = Fact(rule.hypothesis, final > 0, abs(final), f"derived-{rule.rule_id}")
                    new_facts = True

            if not new_facts:
                self.trail.append(AuditStep("4-ForwardChaining",
                    f"Fixpoint reached after {iteration} iteration(s). Inference complete.",
                    note="No new conclusions derivable."))
                break

        ranked = {k: v for k, v in sorted(self.hyp_cfs.items(), key=lambda x: abs(x[1]), reverse=True)
                  if abs(v) >= REPORT_THRESHOLD}
        self.trail.append(AuditStep("5-HypothesisRanking",
            f"{len(ranked)} hypothesis(es) above threshold {REPORT_THRESHOLD}",
            note="Sorted by |CF| descending. Higher = stronger evidence."))
        return ranked

# ─── Console UI ────────────────────────────────────────

SYMPTOMS = [
    "fever","cough","sore_throat","headache","stiff_neck",
    "light_sensitivity","chest_pain","shortness_of_breath","sweating",
    "wheezing","body_aches","fatigue","nausea","vomiting",
    "diarrhea","abdominal_pain"
]

def cf_label(cf):
    v = abs(cf)
    if v >= 0.8: return "Definitely"
    if v >= 0.6: return "Very likely"
    if v >= 0.4: return "Probably"
    if v >= 0.2: return "Possibly"
    return "Weakly suggests"

def run_console():
    print("\n" + "═"*62)
    print("  MediSys — Expert System with Uncertainty (MYCIN CF Model)")
    print("═"*62)
    print("\nAvailable symptoms:")
    for i, s in enumerate(SYMPTOMS, 1):
        print(f"  {i:2}. {s}")

    engine = InferenceEngine(KnowledgeBase())

    print("\nEnter symptoms one by one. Set confidence 0.1 (barely there)")
    print("to 1.0 (absolutely certain). Type 'done' when finished.\n")

    while True:
        sym = input("Symptom (or 'done'): ").strip().lower()
        if sym == "done":
            break
        if sym not in SYMPTOMS:
            print(f"  ⚠  Not recognised. Choose from the list above.")
            continue
        try:
            cf = float(input(f"  Confidence for '{sym}' [0.1–1.0]: "))
            cf = max(0.1, min(1.0, cf))
        except ValueError:
            cf = 0.7
            print(f"  Using default CF=0.70")
        engine.add_fact(sym, True, cf)

    if not engine.wm:
        print("\nNo symptoms entered. Exiting.\n")
        return

    print("\n" + "─"*62)
    print("  Running inference engine …")
    print("─"*62)
    results = engine.run()

    print("\n📋  AUDIT TRAIL")
    print("─"*62)
    for step in engine.trail:
        print(f"\n[{step.stage}]  {step.description}")
        if step.rule_id:
            print(f"   Rule : {step.rule_id}")
        if step.cf_before is not None and step.cf_after is not None:
            print(f"   CF   : {step.cf_before:.3f} → {step.cf_after:.3f}")
        elif step.cf_before is not None:
            print(f"   CF   : {step.cf_before:.3f}")
        elif step.cf_after is not None:
            print(f"   CF   : {step.cf_after:.3f}")
        if step.note:
            print(f"   Note : {step.note}")

    print("\n" + "═"*62)
    print("  CONCLUSIONS")
    print("═"*62)
    if not results:
        print("  No hypothesis reached reporting threshold.")
        print("  Try adding more symptoms or increasing confidence.\n")
    else:
        for hyp, cf in results.items():
            pct = int(abs(cf) * 100)
            bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
            print(f"\n  {hyp.replace('_',' ').upper()}")
            print(f"  [{bar}]  {pct}%  CF={cf:+.3f}")
            print(f"  → {cf_label(cf)}")

        if "emergency_referral" in results:
            print("\n  🚨 EMERGENCY REFERRAL — Seek immediate medical care!")

    print("\n⚠  Educational prototype only. Not medical advice.\n")

    # Save audit as JSON
    with open("audit_trail.json", "w") as f:
        json.dump([{
            "stage": s.stage,
            "description": s.description,
            "rule_id": s.rule_id,
            "cf_before": s.cf_before,
            "cf_after": s.cf_after,
            "note": s.note
        } for s in engine.trail], f, indent=2)
    print("📁  Audit trail saved → audit_trail.json\n")

if __name__ == "__main__":
    run_console()
