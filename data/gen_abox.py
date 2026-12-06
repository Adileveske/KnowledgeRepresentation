"""Write owl/abox.ofn from data/scenario.py. - Script: made with help of AI

Run after Nemo: the credit totals (results/nemo/creditTotalKnown.csv), the
package totals (results/nemo/packageTotal.csv) and the package status
(results/nemo/packageStatus.csv) are computed by Datalog and imported here,
because OWL cannot add up credits or compute "all package courses passed".
A total is only exported when every course involved has a known EC value.
Nothing else is taken from the Datalog results.

Closure axioms are written only for applicants with a complete record.
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenario as s  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEMO = os.path.join(ROOT, "results", "nemo")
OUT = os.path.join(ROOT, "owl", "abox.ofn")

TBOX_NAMED_VALUES = [
    "direct_admission", "individual_review", "pre_masters",
    "met", "unmet", "unknown", "not_applicable",
    "eligible", "eligible_after_conditions", "pre_masters_approved", "ineligible", "needs_review",
    "cond_pass_programming_test",
]


def read_csv(name):
    with open(os.path.join(NEMO, name + ".csv")) as fh:
        return [row for row in csv.reader(fh)]


def one_of(items):
    if not items:
        return "owl:Nothing"
    return "ObjectOneOf(" + " ".join(":" + i for i in items) + ")"


def build(applicants=None, extra_axioms=(), credits=None, package_status=None, package_total=None):
    """Return the ABox text. Arguments allow whatif.py to build variants."""
    applicants = applicants if applicants is not None else s.APPLICANTS
    credits = credits if credits is not None else {
        (a, q): int(x) for a, q, x in read_csv("creditTotalKnown")}
    package_total = package_total if package_total is not None else {
        p: int(x) for p, x in read_csv("packageTotal")}
    package_status = package_status if package_status is not None else {
        p: st for p, st in read_csv("packageStatus")}

    ax = []          # axioms
    inds = set(TBOX_NAMED_VALUES)
    inds |= set(s.FIELDS) | set(s.AI_SUBJECT_AREAS) | set(s.OTHER_SUBJECT_AREAS) | set(s.REQUIREMENTS)

    def cls(c, i):
        inds.add(i)
        ax.append(f"ClassAssertion(:{c} :{i})")

    def obj(p, a, b):
        inds.add(a)
        inds.add(b)
        ax.append(f"ObjectPropertyAssertion(:{p} :{a} :{b})")

    def data(p, a, v, t):
        inds.add(a)
        ax.append(f'DataPropertyAssertion(:{p} :{a} "{v}"^^xsd:{t})')

    # ---- policy
    cls("AdmissionPolicy", s.POLICY)
    cls("MscProgramme", s.PROGRAMME)
    cls("AdmissionBoard", s.ADMISSION_BOARD)
    cls("ProgrammingTest", s.PROGRAMMING_TEST)
    for inst, kind in s.INSTITUTIONS.items():
        cls("ResearchUniversity" if kind == "wo" else "UniversityOfAppliedSciences", inst)
    for f in s.FIELDS:
        cls("FieldOfStudy", f)
    for f in s.DIRECT_ADMISSION_FIELDS:
        obj("appliesTo", "direct_admission", f)
    for a in s.OTHER_SUBJECT_AREAS:
        cls("SubjectArea", a)
    for r in s.ROUTES:
        obj("includesRoute", s.POLICY, r)
        for q in s.ROUTE_REQUIREMENTS[r]:
            obj("hasApplicableRequirement", r, q)
    data("hasMinimumAiCredits", "req_ai_credits", s.REQUIREMENTS["req_ai_credits"][1], "integer")
    data("hasMinimumProgrammingCredits", "req_programming_credits",
         s.REQUIREMENTS["req_programming_credits"][1], "integer")

    # ---- courses, learning outcomes, matches, packages
    for c, d in s.COURSES.items():
        cls("ApprovedExtraCourse" if d["extra"] else "Course", c)
        obj("offeredBy", c, d["inst"])
        if d["credits"] is not None:
            data("hasCredits", c, d["credits"], "integer")
        for a in d["areas"]:
            obj("coversSubjectArea", c, a)
        for o in d["outcomes"]:
            obj("hasLearningOutcome", c, o)
    for o, a in s.LEARNING_OUTCOMES.items():
        cls("LearningOutcome", o)
        obj("coversSubjectArea", o, a)
    for m, d in s.COURSE_MATCHES.items():
        cls("CourseMatch", m)
        obj("hasMatchedCourse", m, d["course"])
        obj("coversSubjectArea", m, d["area"])
        obj("countsToward", m, d["requirement"])
        if d["approved"]:
            obj("approvedBy", m, s.ADMISSION_BOARD)
    for p, d in s.PACKAGES.items():
        cls("PreMastersPackage", p)
        for c in d["courses"]:
            obj("includesCourse", p, c)
        if d["approved"]:
            obj("approvedBy", p, s.ADMISSION_BOARD)
        if p in package_total:
            data("hasPackageCredits", p, package_total[p], "integer")
        if p in package_status:
            data("isCompleted", p, "true" if package_status[p] == "completed" else "false", "boolean")

    # ---- applicants
    closed_courses = set()
    for a, d in applicants.items():
        inst, fld = d["degree"]
        deg, prog, app = f"degree_{a}", f"programme_{a}", f"application_{a}"
        cls("Applicant", a)
        obj("holdsDegree", a, deg)
        cls("BachelorsDegree", deg)
        obj("awardedBy", deg, inst)
        if fld is not None:
            cls("BachelorsProgramme", prog)
            obj("awardedFor", deg, prog)
            obj("inField", prog, fld)
        cls("Application", app)
        obj("hasApplication", a, app)
        obj("forProgramme", app, s.PROGRAMME)
        data("hasIntakeYear", app, 2027, "integer")
        data("isRecordComplete", a, "true" if d["complete"] else "false", "boolean")

        if d["courses"]:
            t = f"transcript_{a}"
            cls("Transcript", t)
            obj("hasTranscript", a, t)
            for i, (c, passed) in enumerate(d["courses"], 1):
                e = f"entry_{a}_{i}"
                cls("TranscriptEntry", e)
                obj("listsEntry", t, e)
                obj("recordsCourse", e, c)
                data("isPassed", e, "true" if passed else "false", "boolean")

        results = []
        for r, outcome in s.test_results(a, d):
            results.append(r)
            cls("PassedTestResult" if outcome == "passed" else "FailedTestResult", r)
            obj("hasTestResult", a, r)
            obj("forTest", r, s.PROGRAMMING_TEST)
        if d.get("package"):
            obj("hasAssignedPackage", a, d["package"])

        # credit totals computed by Datalog
        if (a, "req_ai_credits") in credits:
            data("hasAiCredits", a, credits[(a, "req_ai_credits")], "integer")
        if (a, "req_programming_credits") in credits:
            data("hasProgrammingCredits", a, credits[(a, "req_programming_credits")], "integer")

        # reified assessments of the credit requirements; OWL itself decides whether one applies
        for q, short in (("req_ai_credits", "ai"), ("req_programming_credits", "programming")):
            x = f"assessment_{a}_{short}"
            cls("RequirementAssessment", x)
            obj("assessesApplicant", x, a)
            obj("assessesRequirement", x, q)

        # closure axioms: only for a complete record
        if d["complete"]:
            passed = [c for c, ok in d["courses"] if ok]
            ax.append(f"ClassAssertion(ObjectAllValuesFrom(:passedCourse {one_of(passed)}) :{a})")
            closed_courses |= set(passed)
            if not results:
                ax.append(f"ClassAssertion(ObjectMaxCardinality(0 :hasTestResult) :{a})")
            else:
                ax.append(f"ClassAssertion(ObjectAllValuesFrom(:hasTestResult {one_of(results)}) :{a})")
            if not d.get("package"):
                ax.append(f"ClassAssertion(ObjectMaxCardinality(0 :hasAssignedPackage) :{a})")
    for c in sorted(closed_courses):
        ax.append(f"ClassAssertion(ObjectAllValuesFrom(:coversSubjectArea {one_of(s.course_areas(c))}) :{c})")

    ax.extend(extra_axioms)
    for line in extra_axioms:
        for tok in line.replace("(", " ").replace(")", " ").split():
            if tok.startswith(":") and tok[1:2].islower():
                inds.add(tok[1:])

    decl = [f"Declaration(NamedIndividual(:{i}))" for i in sorted(inds)]
    unique = "DifferentIndividuals(" + " ".join(":" + i for i in sorted(inds)) + ")"
    head = ("Prefix(:=<http://example.org/kr-admission#>)\n"
            "Prefix(owl:=<http://www.w3.org/2002/07/owl#>)\n"
            "Prefix(xsd:=<http://www.w3.org/2001/XMLSchema#>)\n"
            "Prefix(rdfs:=<http://www.w3.org/2000/01/rdf-schema#>)\n\n"
            "Ontology(<http://example.org/kr-admission/abox>\n"
            "Import(<http://example.org/kr-admission/tbox>)\n"
            "# Generated by data/gen_abox.py from data/scenario.py - do not edit by hand.\n")
    return head + "\n".join(decl + ax + ["# no unique name assumption in OWL: state it", unique]) + "\n)\n", len(inds)


def main():
    text, n = build()
    with open(OUT, "w") as fh:
        fh.write(text)
    print(f"wrote {OUT} ({n} individuals)")


if __name__ == "__main__":
    main()
