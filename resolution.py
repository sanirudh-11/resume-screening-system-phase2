# Proof by contradiction via resolution (ground, propositional-style clauses).
# A literal: (sign, predicate, args) where sign=True => positive, False => negated.
# A clause: frozenset of literals.


def literal_str(lit):
    try:
        sign, pred, args = lit
    except (ValueError, TypeError):
        return str(lit)
    return ("" if sign else "NOT ") + pred + "(" + ", ".join(map(str, args)) + ")"


def clause_str(clause):
    if not clause:
        return "empty clause"
    return " OR ".join(literal_str(l) for lit in clause for l in [lit])


def negate(lit):
    sign, pred, args = lit
    return (not sign, pred, args)


def complement(lit1, lit2):
    return lit1[1] == lit2[1] and lit1[2] == lit2[2] and lit1[0] != lit2[0]


def resolve(c1, c2):
    resolvents = []
    for l1 in c1:
        for l2 in c2:
            if complement(l1, l2):
                new = (c1 | c2) - {l1, l2}
                resolvents.append(frozenset(new))
    return resolvents


def subsumes(clause, clauses):
    for c in clauses:
        if c <= clause:
            return True
    return False


def resolution_prove(clauses, query_lit, max_steps=2000):
    """Linear input resolution focused on the negated query."""
    neg_query = frozenset([negate(query_lit)])
    working = set(clauses)
    working.add(neg_query)
    steps = []

    current = neg_query
    visited = {current}
    iteration = 0
    while iteration < max_steps:
        iteration += 1
        best = None
        best_pair = None
        for c2 in working:
            if c2 is current:
                continue
            for r in resolve(current, c2):
                steps.append((clause_str(current), clause_str(c2), clause_str(r)))
                if not r:
                    return True, steps
                if r not in visited and (best is None or len(r) < len(best)):
                    best = r
                    best_pair = (current, c2)
        if best is None:
            break
        visited.add(best)
        working.add(best)
        current = best
    return False, steps


def rule_to_clause(head, body):
    """Convert rule head <= body into a clause: NOT(body_lits) OR head.
    Comparisons are kept as literals so they must be satisfied by unit facts."""
    lits = []
    for cond in body:
        if isinstance(cond, tuple) and len(cond) >= 1:
            pred = cond[0]
            args = tuple(cond[1:])
            lits.append((False, pred, args))  # negated body literal
    h_pred = head[0]
    h_args = tuple(head[1:])
    lits.append((True, h_pred, h_args))  # positive head
    return frozenset(lits)


def comparison_unit(cond):
    """Unit clause (True, op, (a,b)) for a ground comparison that holds."""
    op = cond[0]
    a, b = cond[1], cond[2]
    return frozenset([(True, op, (a, b))])


def fact_to_clause(fact):
    pred = fact[0]
    args = list(fact[1:])
    return frozenset([(True, pred, tuple(args))])
