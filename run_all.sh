#!/usr/bin/env bash
# Runs the whole pipeline: facts -> Nemo -> ABox (with Datalog credit totals) -> HermiT -> experiments.
# Needs: nmo (Nemo CLI) on PATH or in $NMO, Python 3, Java, HermiT.jar ($HERMIT_JAR or pip install owlready2).
set -euo pipefail
cd "$(dirname "$0")"
export NMO="${NMO:-nmo}"

echo "== 1. facts from data/scenario.py"
python3 data/gen_facts.py

echo "== 2. Datalog (Nemo)"
cat datalog/facts.rls datalog/rules.rls datalog/queries.rls > datalog/admission_all.rls
"$NMO" -D results/nemo -o datalog/admission_all.rls 2>&1 | tee results/nemo_run.log
python3 datalog/strata.py > /dev/null

echo "== 3. OWL ABox (imports credit totals, package totals and package status from Nemo)"
python3 data/gen_abox.py

echo "== 4. OWL (HermiT)"
python3 owl/reason.py

echo "== 5. what-if, conflict and control experiments"
python3 owl/whatif.py > /dev/null

echo "== 6. summary"
python3 summarize.py
echo "done: see results/summary.md"
