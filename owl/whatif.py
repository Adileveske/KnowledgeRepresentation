"""What-if, conflict and control experiments in both formalisms.

E1  bram passes the test, added to bram himself         -> OWL inconsistent (clash with closure)
E2  bram passes the test, as a new copied individual     -> OWL eligible (Datalog: cq20)
E3  ivo's test result recorded as both passed and failed -> OWL inconsistent; Datalog derives a conflict
E4  chloe, course match NOT approved                     -> both: Leiden course stops counting
E5  chloe, learning outcome link removed                 -> both: philosophy course stops counting
E6  gijs, record marked complete                         -> both: unknown becomes a confirmed gap
E7  ivo fails, then passes a separate retake             -> both: eligible (no conflict)
E8  eva's package grows to 36 EC                         -> Datalog: needs_review; OWL cannot check the limit
E9  eva's package has no courses                         -> Datalog: needs_review; OWL: no outcome
E10 eva's record of passes is incomplete                 -> Datalog CQ16: 'unknown' instead of 'remaining'
E11 eva's package gets a course without a recorded EC    -> Datalog: needs_review; OWL: no total, so no outcome
E12 daan passed an AI course without a recorded EC       -> both: AI requirement unknown, not unmet

Writes results/experiments.json and results/experiments.txt.
"""
import copy
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "data"))
sys.path.insert(0, HERE)
import scenario as s      # noqa: E402
import gen_facts          # noqa: E402
import gen_abox           # noqa: E402
import reason             # noqa: E402

NMO = os.environ.get("NMO") or shutil.which("nmo") or "nmo"
REAL = list(s.APPLICANTS)


# ------------------------------------------------------------------ helpers
def run_nemo(facts_text):
    tmp = tempfile.mkdtemp()
    prog = os.path.join(tmp, "all.rls")
    with open(prog, "w") as fh:
        fh.write(facts_text)
        for f in ("rules.rls", "queries.rls"):
            with open(os.path.join(ROOT, "datalog", f)) as g:
                fh.write(g.read())
    subprocess.run([NMO, "-D", os.path.join(tmp, "out"), "-o", prog], check=True,
                   capture_output=True, text=True)
    res = {}
    for name in os.listdir(os.path.join(tmp, "out")):
        with open(os.path.join(tmp, "out", name)) as fh:
            res[name[:-4]] = [tuple(r) for r in csv.reader(fh)]
    shutil.rmtree(tmp)
    return res


def nemo_outcomes(res):
    return {a: o for a, o in res["outcome"]}


def owl_from_nemo(nres, applicants=None, extra=(), tag="variant"):
    """Build an ABox with the Datalog-computed values of this variant and run HermiT."""
    credits = {(a, q): int(x) for a, q, x in nres["creditTotalKnown"]}
    ptot = {p: int(x) for p, x in nres.get("packageTotal", [])}
    pkg = {p: st for p, st in nres.get("packageStatus", [])}
    text, _ = gen_abox.build(applicants=applicants, extra_axioms=extra, credits=credits,
                             package_status=pkg, package_total=ptot)
    return reason.run_hermit(text, reason.cq_queries(), os.path.join(reason.BUILD, f"exp_{tag}.json"))


def owl_outcome_of(res, a):
    if not res["consistent"]:
        return "INCONSISTENT"
    o = reason.outcomes(res).get(a)
    return o[0] if o and len(o) == 1 else (o or "(none)")


class Variant:
    """Temporarily change the scenario module."""
    def __init__(self, change):
        self.change = change

    def __enter__(self):
        self.saved = {k: copy.deepcopy(getattr(s, k)) for k in
                      ("APPLICANTS", "COURSES", "COURSE_MATCHES", "LEARNING_OUTCOMES", "PACKAGES")}
        self.change()
        return self

    def __exit__(self, *exc):
        for k, v in self.saved.items():
            setattr(s, k, v)


# ------------------------------------------------------------------ experiments
def main():
    out = {}
    base_facts, _ = gen_facts.build()
    base = run_nemo(base_facts)
    base_out = nemo_outcomes(base)

    # E1: in place -> inconsistent
    extra = ["ClassAssertion(:PassedTestResult :test_result_bram_new)",
             "ObjectPropertyAssertion(:hasTestResult :bram :test_result_bram_new)"]
    r = owl_from_nemo(base, extra=extra, tag="e1")
    out["E1_bram_passes_test_in_place"] = {"owl": "consistent" if r["consistent"] else "INCONSISTENT"}

    # E2: copy without the 'no result' closure
    apps = dict(s.APPLICANTS)
    apps["bram_whatif"] = dict(s.APPLICANTS["bram"], test="passed")
    credits_copy = list(base["creditTotalKnown"]) + [("bram_whatif", q, x) for a, q, x in base["creditTotalKnown"] if a == "bram"]
    nres = dict(base, creditTotalKnown=credits_copy)
    r = owl_from_nemo(nres, applicants=apps, tag="e2")
    out["E2_bram_passes_test_as_copy"] = {
        "owl_before": owl_outcome_of(r, "bram"), "owl_after": owl_outcome_of(r, "bram_whatif"),
        "datalog": [row for row in base["cq20"] if row[1] == "bram_passes_test"]}

    # E3: conflicting record for one test result
    facts = base_facts + "testOutcome(test_result_ivo, passed).\n"
    n3 = run_nemo(facts)
    r = owl_from_nemo(base, extra=["ClassAssertion(:PassedTestResult :test_result_ivo)"], tag="e3")
    o3 = nemo_outcomes(n3)
    out["E3_ivo_conflicting_test_result"] = {
        "owl": "consistent" if r["consistent"] else "INCONSISTENT (PassedTestResult and FailedTestResult are disjoint)",
        "datalog_ivo_test_status": [row for row in n3["cq11"] if row[0] == "ivo"],
        "datalog_ivo_outcome": o3["ivo"],
        "datalog_other_outcomes_unchanged": all(o3[a] == base_out[a] for a in REAL if a != "ivo")}

    # E4/E5/E6: change the data, rerun BOTH pipelines
    def no_match_approval():
        s.COURSE_MATCHES["match_leiden_language_and_computers"]["approved"] = False

    def no_learning_outcome():
        s.COURSES["uva_philosophy_of_mind"]["outcomes"] = []

    def gijs_complete():
        s.APPLICANTS["gijs"]["complete"] = True

    def ivo_retake():
        s.APPLICANTS["ivo"]["test"] = ["failed", "passed"]

    def package_36():
        s.COURSES["vu_pm_extra_1"] = dict(inst="vu", credits=6, areas=["logic"], outcomes=[], extra=False)
        s.COURSES["vu_pm_extra_2"] = dict(inst="vu", credits=6, areas=["logic"], outcomes=[], extra=False)
        s.PACKAGES["package_eva"]["courses"] += ["vu_pm_extra_1", "vu_pm_extra_2"]

    def package_empty():
        s.PACKAGES["package_eva"]["courses"] = []

    def eva_incomplete():
        s.APPLICANTS["eva"]["complete"] = False

    def package_unknown_ec():
        s.COURSES["vu_pm_unregistered"] = dict(inst="vu", credits=None, areas=["logic"], outcomes=[], extra=False)
        s.PACKAGES["package_eva"]["courses"] += ["vu_pm_unregistered"]

    def daan_unknown_ec():
        s.COURSES["rug_neural_networks"] = dict(inst="rug", credits=None, areas=["machine_learning"], outcomes=[], extra=False)
        s.APPLICANTS["daan"]["courses"] = s.APPLICANTS["daan"]["courses"] + [("rug_neural_networks", True)]

    for key, change, who in (("E4_chloe_match_not_approved", no_match_approval, "chloe"),
                             ("E5_chloe_learning_outcome_removed", no_learning_outcome, "chloe"),
                             ("E6_gijs_record_complete", gijs_complete, "gijs"),
                             ("E7_ivo_passes_separate_retake", ivo_retake, "ivo"),
                             ("E8_eva_package_36_EC", package_36, "eva"),
                             ("E9_eva_package_without_courses", package_empty, "eva"),
                             ("E10_eva_record_incomplete", eva_incomplete, "eva"),
                             ("E11_eva_package_course_without_EC", package_unknown_ec, "eva"),
                             ("E12_daan_ai_course_without_EC", daan_unknown_ec, "daan")):
        with Variant(change):
            facts, _ = gen_facts.build()
            nres = run_nemo(facts)
            r = owl_from_nemo(nres, tag=key)
            ind = r["individuals"] if r["consistent"] else {}
            out[key] = {
                "datalog_credits": [row for row in nres["creditTotal"] if row[0] == who],
                "datalog_status": [row for row in nres["cq19reason"] if row[0] == who],
                "datalog_outcome_before": base_out[who], "datalog_outcome_after": nemo_outcomes(nres)[who],
                "owl_outcome_after": owl_outcome_of(r, who),
                "owl_ai_courses_passed": sorted(c for c in ind.get(who, {}).get("passedCourse", [])
                                                if "AiCourse" in ind.get(c, {}).get("types", [])),
                "datalog_test_status": [row for row in nres["cq11"] if row[0] == who],
                "datalog_cq16": [row for row in nres["cq16"] if row[0] == who],
                "datalog_next_step": [row[2] for row in nres["cq19"] if row[0] == who],
                "owl_cq16_remaining": r["queries"].get(f"cq16_{who}_remaining", {}).get("instances") if r["consistent"] else None,
                "owl_assessment_status": {k: v.get("hasStatus", []) for k, v in ind.items()
                                          if k.startswith(f"assessment_{who}_")},
            }

    # expected behaviour, checked automatically
    def unk(v):
        return sorted(r[1] for r in v["datalog_cq16"] if r[2] == "unknown")
    checks = {
        "E1": out["E1_bram_passes_test_in_place"]["owl"] == "INCONSISTENT",
        "E2": out["E2_bram_passes_test_as_copy"]["owl_after"] == "eligible",
        "E3": out["E3_ivo_conflicting_test_result"]["owl"].startswith("INCONSISTENT")
              and out["E3_ivo_conflicting_test_result"]["datalog_ivo_test_status"] == [("ivo", "conflict")]
              and out["E3_ivo_conflicting_test_result"]["datalog_other_outcomes_unchanged"],
        "E4": out["E4_chloe_match_not_approved"]["datalog_outcome_after"] == "ineligible"
              and out["E4_chloe_match_not_approved"]["owl_outcome_after"] == "ineligible",
        "E5": out["E5_chloe_learning_outcome_removed"]["datalog_outcome_after"] == "ineligible"
              and out["E5_chloe_learning_outcome_removed"]["owl_outcome_after"] == "ineligible",
        "E6": out["E6_gijs_record_complete"]["datalog_outcome_after"] == "ineligible"
              and out["E6_gijs_record_complete"]["owl_outcome_after"] == "ineligible",
        "E7": out["E7_ivo_passes_separate_retake"]["datalog_outcome_after"] == "eligible"
              and out["E7_ivo_passes_separate_retake"]["owl_outcome_after"] == "eligible",
        "E8": out["E8_eva_package_36_EC"]["datalog_outcome_after"] == "needs_review"
              and out["E8_eva_package_36_EC"]["owl_outcome_after"] == "needs_review",
        "E9": out["E9_eva_package_without_courses"]["datalog_outcome_after"] == "needs_review"
              and out["E9_eva_package_without_courses"]["owl_outcome_after"] == "(none)",
        "E10": out["E10_eva_record_incomplete"]["datalog_outcome_after"] == "pre_masters_approved"
               and len(unk(out["E10_eva_record_incomplete"])) == 3
               and out["E10_eva_record_incomplete"]["owl_cq16_remaining"] == [],
        "E11": out["E11_eva_package_course_without_EC"]["datalog_outcome_after"] == "needs_review"
               and out["E11_eva_package_course_without_EC"]["owl_outcome_after"] == "(none)",
        "E12": ("daan", "req_ai_credits", "unknown") in out["E12_daan_ai_course_without_EC"]["datalog_status"]
               and out["E12_daan_ai_course_without_EC"]["datalog_outcome_after"] == "ineligible"
               and out["E12_daan_ai_course_without_EC"]["owl_assessment_status"].get("assessment_daan_ai") == []
               and out["E12_daan_ai_course_without_EC"]["owl_outcome_after"] == "ineligible",
    }
    out["checks"] = checks

    with open(os.path.join(reason.RESULTS, "experiments.json"), "w") as fh:
        json.dump(out, fh, indent=2)
    with open(os.path.join(reason.RESULTS, "experiments.txt"), "w") as fh:
        for k, v in out.items():
            fh.write(f"{k}\n")
            for kk, vv in v.items():
                fh.write(f"    {kk}: {vv}\n")
    for k, v in out.items():
        print(k, json.dumps(v))
    if not all(checks.values()):
        raise SystemExit(f"experiment checks failed: {[k for k, ok in checks.items() if not ok]}")


if __name__ == "__main__":
    main()
