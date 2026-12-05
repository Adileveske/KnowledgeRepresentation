
INSTITUTIONS = {"vu": "wo", "uva": "wo", "rug": "wo", "tud": "wo", "eur": "wo", "uu": "wo", "leiden": "wo","hva": "hbo", "hu": "hbo", "inholland": "hbo",}
DIRECT_ADMISSION_FIELDS = ["artificial_intelligence","computer_science", "business_analytics", "cognitive_science_and_ai", "data_science", "information_sciences","econometrics", "beta_gamma",]
PRE_MASTER_FIELDS = ["applied_ai", "ict"]
TEST_EXEMPT_FIELDS = ["artificial_intelligence", "computer_science"]
OTHER_FIELDS = ["cognitive_psychology", "psychology", "physics", "marketing"]
FIELDS = DIRECT_ADMISSION_FIELDS + PRE_MASTER_FIELDS + OTHER_FIELDS
AI_SUBJECT_AREAS = ["machine_learning", "knowledge_representation", "computational_linguistics","cognitive_science", "human_computer_interaction", "ai_philosophy_ethics", "logic",]
OTHER_SUBJECT_AREAS = ["programming", "statistics", "marketing_area"]
ROUTES = ["direct_admission", "individual_review", "pre_masters"]

REQUIREMENTS = {"req_degree":("degree",None),"req_ai_credits": ("ai_credits", 18), "req_programming_credits": ("programming_credits",6),"req_programming_test": ("test", None),"req_premaster_package": ("premaster", None),}
ROUTE_REQUIREMENTS = {"direct_admission": ["req_degree", "req_programming_test"],"individual_review": ["req_degree", "req_ai_credits", "req_programming_credits", "req_programming_test"],"pre_masters": ["req_degree", "req_premaster_package","req_programming_test"],}
POST_PREMASTER_REQUIREMENTS = ["req_ai_credits","req_programming_credits"]
ADMISSION_BOARD = "admission_board"
PROGRAMME = "msc_ai"
POLICY = "msc_ai_policy"
PROGRAMMING_TEST = "python_programming_test"
# The courses>
COURSES = {
    # CHLOE subjects/courses
    "uva_intro_cognitive_science": dict(inst="uva", areas=["cognitive_science"]),"uva_philosophy_of_mind": dict(inst="uva", outcomes=["lo_minds_and_machines"]),"uva_programming_in_python": dict(inst="uva", areas=["programming"]),"leiden_language_and_computers": dict(inst= "leiden"),       # external subject!
    # daan Psychology @RUG Groningen
    "rug_cognitive_psychology": dict(inst="rug", areas=["cognitive_science"]),"rug_hci": dict(inst="rug", areas=["human_computer_interaction"]),"rug_statistics":dict(inst="rug",areas=["statistics"]),"rug_intro_programming": dict(inst="rug", areas=["programming"]),
    # eva (Applied AI @ HVA)
    "hva_programming": dict(inst="hva", areas=["programming"]),
    # Gijs TU Delft, Physics
    "tud_intro_ai": dict(inst="tud",areas=["machine_learning"]),"leiden_machine_learning": dict(inst="leiden"),  #external
    # hanna (Inholland Marketing)
    "inholland_marketing_basics": dict(inst="inholland", areas=["marketing_area"]),
    # VU pre master courses 
    "vu_pm_logic": dict(inst="vu", areas=["logic"]),"vu_pm_machine_learning": dict(inst="vu", areas=["machine_learning"]),"vu_pm_knowledge_representation":dict(inst="vu", areas=["knowledge_representation"]),"vu_pm_nlp": dict(inst="vu", areas=["computational_linguistics"]),
    # VU extra courses approved for closing gaps (CQ13)
    "vu_knowledge_representation": dict(inst="vu", areas=["knowledge_representation"], extra=True),"vu_machine_learning": dict(inst="vu", areas=["machine_learning"], extra=True),"vu_natural_language_processing": dict(inst="vu", areas=["computational_linguistics"], extra=True),"vu_ai_ethics": dict(inst="vu", areas=["ai_philosophy_ethics"], extra=True),"vu_python_for_ai": dict(inst="vu", areas=["programming"], extra=True),"vu_data_structures": dict(inst="vu", areas=["programming"], extra=True),}

for c in COURSES.values():
    c.setdefault("credits",6)
    c.setdefault("areas",[])
    c.setdefault("outcomes", [])
    c.setdefault("extra", False)

LEARNING_OUTCOMES = {"lo_minds_and_machines": "ai_philosophy_ethics",}

COURSE_MATCHES = {
    "match_leiden_language_and_computers": dict(
        course="leiden_language_and_computers", area="computational_linguistics",
        requirement="req_ai_credits", approved=True),
    "match_leiden_machine_learning": dict(
        course="leiden_machine_learning", area="machine_learning",
        requirement="req_ai_credits", approved=False),}

PACKAGES = {"package_eva": dict(
        courses=["vu_pm_logic", "vu_pm_machine_learning", "vu_pm_knowledge_representation", "vu_pm_nlp"],
        approved=True),}

APPLICANTS = {
    "anna": dict(degree=("vu","artificial_intelligence"), courses= [], test=None, complete=True),
    "bram": dict(degree=("uva", "information_sciences"), courses=[], test=None, complete=True),
    "chloe": dict(degree=("uva", "cognitive_psychology"), courses=[("uva_intro_cognitive_science", True), ("uva_philosophy_of_mind", True),("leiden_language_and_computers", True), ("uva_programming_in_python", True)],test="passed", complete=True),
    "daan": dict(degree=("rug", "psychology"), courses=[("rug_cognitive_psychology", True), ("rug_hci", True),("rug_statistics", True), ("rug_intro_programming", False)],test=None, complete=True),
    "eva": dict(degree=("hva", "applied_ai"), courses=[("hva_programming", True), ("vu_pm_logic", True)],test=None, complete=True, package="package_eva"),
    "finn": dict(degree=("hu", "ict"), courses=[], test=None, complete=True),
    "gijs": dict(degree=("tud", "physics"), courses=[("tud_intro_ai",True), ("leiden_machine_learning", True)],test="passed", complete=False),
    "hanna":dict(degree=("inholland", "marketing"), courses=[("inholland_marketing_basics", True)], test=None, complete=True),
    "ivo":dict(degree=("eur", "econometrics"), courses=[], test="failed", complete=True),
    "julia":dict(degree=("uu", None), courses=[], test=None, complete= False),
}
#The outcomes we expect per student applying>
EXPECTED_OUTCOME = {"anna": "eligible","bram": "eligible_after_conditions","chloe": "eligible","daan": "ineligible","eva": "pre_masters_approved","finn": "needs_review","gijs": "needs_review","hanna": "ineligible","ivo": "ineligible","julia": "needs_review",}

WHAT_IF = {"bram_passes_test": dict(of="bram", passes=[], passes_test=True),"ivo_passes_test": dict(of="ivo", passes=[], passes_test=True),"daan_passes_kr": dict(of="daan", passes=["vu_knowledge_representation"]),"daan_proposal_a": dict(of="daan", passes=["vu_knowledge_representation", "vu_python_for_ai"], proposal=True),"daan_proposal_b": dict(of="daan", passes=["vu_machine_learning"], proposal=True),"eva_after_premaster": dict(of="eva", passes=["vu_pm_machine_learning", "vu_pm_knowledge_representation", "vu_pm_nlp"]),}
EXPECTED_WHAT_IF = {"bram_passes_test": "eligible","ivo_passes_test": "eligible","daan_passes_kr": "ineligible","daan_proposal_a": "eligible_after_conditions","daan_proposal_b": "ineligible","eva_after_premaster": "eligible_after_conditions",}
for w in WHAT_IF.values():
    w.setdefault("passes_test", False)
    w.setdefault("proposal", False)

def course_areas(course):
    c = COURSES[course]
    areas = set(c["areas"])
    areas |= {LEARNING_OUTCOMES[o] for o in c["outcomes"]}
    for m in COURSE_MATCHES.values():
        if m["course"] == course and m["approved"]:
            areas.add(m["area"])
    return sorted(areas)


def test_results(applicant, d):
    t = d["test"]
    if t is None:
        return []
    if isinstance(t, str):
        return [(f"test_result_{applicant}", t)]
    return [(f"test_result_{applicant}_{i}", o) for i, o in enumerate(t, 1)]
