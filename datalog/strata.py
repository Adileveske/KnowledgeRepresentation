"""Compute a stratification of the Datalog program (rules.rls + queries.rls).

Builds the predicate dependency graph: an edge q -> p for every rule with head p
and body atom q. The edge is negative if q is negated (~q) or if the head of the
rule uses an aggregate (#sum, #count, ...). The stratum of a predicate is the
lowest number such that every positive edge q -> p has stratum(q) <= stratum(p)
and every negative edge has stratum(q) < stratum(p). Facts-only predicates
(EDB) get stratum 0. A cycle through a negative edge means: not stratifiable.

Writes results/strata.txt and prints a summary.
"""
import os
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILES = [os.path.join(HERE, "rules.rls"), os.path.join(HERE, "queries.rls")]
ATOM = re.compile(r"(~?)\s*([a-z][A-Za-z0-9_]*)\s*\(")


def read_rules():
    text = ""
    for f in FILES:
        with open(f) as fh:
            text += "\n".join(ln.split("%")[0] for ln in fh) + "\n"
    rules = []
    for stmt in re.split(r"\.\s*\n", text):
        stmt = " ".join(stmt.split())
        if ":-" not in stmt or stmt.startswith("@"):
            continue
        head, body = stmt.split(":-", 1)
        hp = ATOM.search(head).group(2)
        agg = "#" in head
        body_atoms = [(m.group(1) == "~", m.group(2)) for m in ATOM.finditer(body)]
        rules.append((hp, agg, body_atoms))
    return rules


def stratify(rules):
    idb = {h for h, _, _ in rules}
    edges = defaultdict(set)     # p -> {(q, negative)}
    for h, agg, body in rules:
        for neg, q in body:
            edges[h].add((q, neg or agg))
    stratum = {p: 0 for p in idb}
    for _ in range(len(idb) + 2):
        changed = False
        for p in idb:
            for q, neg in edges[p]:
                need = stratum.get(q, 0) + (1 if neg else 0)
                if need > stratum[p]:
                    stratum[p] = need
                    changed = True
        if not changed:
            return stratum, True
    return stratum, False


def main():
    rules = read_rules()
    stratum, ok = stratify(rules)
    # report strata starting at 1 for derived predicates
    low = min(stratum.values())
    by = defaultdict(list)
    for p, k in stratum.items():
        by[k - low + 1].append(p)
    n_neg = sum(1 for _, _, b in rules for neg, _ in b if neg)
    n_agg = sum(1 for _, agg, _ in rules if agg)
    lines = [f"rules: {len(rules)} (rules.rls + queries.rls)",
             f"derived predicates: {len(stratum)}",
             f"negated body atoms: {n_neg}, aggregate rules: {n_agg}",
             f"stratified: {ok}", ""]
    for k in sorted(by):
        lines.append(f"stratum {k}: {', '.join(sorted(by[k]))}")
    out = os.path.join(ROOT, "results", "strata.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
