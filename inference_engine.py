COMPARISON_OPS = {"ge", "gt", "lt", "le", "eq", "neq"}


class Rule:
    def __init__(self, head, body, name=None):
        self.head = head
        self.body = body
        self.name = name or f"rule_{id(self)}"

    def __repr__(self):
        return f"Rule({self.name}: {self.head} <= {self.body})"


def is_variable(term):
    return isinstance(term, str) and term.startswith("?")


def is_comparison(cond):
    return isinstance(cond, tuple) and len(cond) >= 2 and cond[0] in COMPARISON_OPS


def unify(pattern, fact, subst=None):
    if subst is None:
        subst = {}
    if subst is False:
        return False

    if is_variable(pattern):
        var = pattern
        if var in subst:
            return subst if _equal(subst[var], fact) else False
        return {**subst, var: fact}

    if is_variable(fact):
        return unify(fact, pattern, subst)

    if isinstance(pattern, tuple) and isinstance(fact, tuple):
        if len(pattern) != len(fact):
            return False
        for p, f in zip(pattern, fact):
            subst = unify(p, f, subst)
            if subst is False:
                return False
        return subst

    if _equal(pattern, fact):
        return subst
    return False


def _equal(a, b):
    if isinstance(a, str) and a.startswith("?") and isinstance(b, str) and b.startswith("?"):
        return a == b
    return a == b


def apply_subst(term, subst):
    if is_variable(term):
        return subst.get(term, term)
    if isinstance(term, tuple):
        return tuple(apply_subst(t, subst) for t in term)
    return term


def _eval_comparison(cond, subst):
    op = cond[0]
    _, var, value = cond
    var_bound = subst.get(var)
    if var_bound is None:
        return False
    val_bound = subst.get(value, value) if is_variable(value) else value
    if op == "ge":
        try:
            return float(var_bound) >= float(val_bound)
        except (TypeError, ValueError):
            return str(var_bound) >= str(val_bound)
    if op == "gt":
        try:
            return float(var_bound) > float(val_bound)
        except (TypeError, ValueError):
            return str(var_bound) > str(val_bound)
    if op == "le":
        try:
            return float(var_bound) <= float(val_bound)
        except (TypeError, ValueError):
            return str(var_bound) <= str(val_bound)
    if op == "lt":
        try:
            return float(var_bound) < float(val_bound)
        except (TypeError, ValueError):
            return str(var_bound) < str(val_bound)
    if op == "eq":
        a_bound = subst.get(cond[1], cond[1]) if is_variable(cond[1]) else cond[1]
        b_bound = subst.get(cond[2], cond[2]) if is_variable(cond[2]) else cond[2]
        return _equal(a_bound, b_bound)
    if op == "neq":
        a_bound = subst.get(cond[1], cond[1]) if is_variable(cond[1]) else cond[1]
        b_bound = subst.get(cond[2], cond[2]) if is_variable(cond[2]) else cond[2]
        return not _equal(a_bound, b_bound)
    return False


def forward_chain(facts, rules, max_iterations=1000):
    facts = set(facts)
    derived = []
    trace = []
    for _ in range(max_iterations):
        changed = False
        for rule in rules:
            for subst in _body_substitutions(rule.body, facts):
                new_fact = apply_subst(rule.head, subst)
                if new_fact not in facts:
                    facts.add(new_fact)
                    derived.append(new_fact)
                    trace.append({"rule": rule.name, "head": new_fact, "substitution": subst})
                    changed = True
        if not changed:
            break
    return facts, derived, trace


def _body_substitutions(body, facts):
    subs = [{}]
    for cond in body:
        new_subs = []
        if is_comparison(cond):
            for s in subs:
                if _eval_comparison(cond, s):
                    new_subs.append(s)
        else:
            for s in subs:
                for fact in facts:
                    s2 = unify(cond, fact, dict(s))
                    if s2 is not False:
                        new_subs.append(s2)
        subs = new_subs
        if not subs:
            break
    return subs


def backward_chain(goal, facts, rules, subst=None, depth=0, max_depth=50):
    if subst is None:
        subst = {}
    if depth > max_depth:
        return False, subst, []

    goal_inst = apply_subst(goal, subst)

    # comparisons are evaluated directly, not proved
    if is_comparison(goal_inst):
        ok = _eval_comparison(goal_inst, subst)
        return (ok, subst, [("comparison", goal_inst)]) if ok else (False, subst, [])

    # direct fact match
    for fact in facts:
        s = unify(goal_inst, fact, dict(subst))
        if s is not False:
            return True, s, [("fact", goal_inst, fact)]

    # try rules
    for rule in rules:
        rule_head_inst = apply_subst(rule.head, subst)
        s = unify(goal_inst, rule_head_inst, dict(subst))
        if s is False:
            continue
        ok, final_subst, proof = _prove_body_backward(rule.body, facts, rules, dict(s), depth + 1, max_depth)
        if ok:
            head_proof = ("rule", rule.name, apply_subst(rule.head, final_subst), final_subst)
            return True, final_subst, [head_proof] + proof

    return False, subst, []


def _prove_body_backward(body, facts, rules, subst, depth, max_depth):
    current_subst = subst
    proof = []
    for cond in body:
        if is_comparison(cond):
            ok = _eval_comparison(cond, current_subst)
            if ok:
                proof.append(("comparison", apply_subst(cond, current_subst)))
            if not ok:
                return False, current_subst, proof
            continue
        inst = apply_subst(cond, current_subst)
        ok, current_subst, step_proof = backward_chain(inst, facts, rules, dict(current_subst), depth, max_depth)
        proof.extend(step_proof)
        if not ok:
            return False, current_subst, proof
    return True, current_subst, proof


# ---------------- tree-style tracing for reports ----------------
def _goal_str(goal, subst):
    inst = apply_subst(goal, subst)
    return inst[0] + "(" + ", ".join(map(str, inst[1:])) + ")" if len(inst) > 1 else inst[0]


def backward_chain_tree(goal, facts, rules, subst=None, depth=0, max_depth=50):
    """Returns (success, subst, lines) where lines is [(indent, text)] forming a tree."""
    if subst is None:
        subst = {}
    lines = []
    indent = "  " * depth

    if depth > max_depth:
        lines.append((indent, f"MAX DEPTH reached for {_goal_str(goal, subst)}"))
        return False, subst, lines

    goal_inst = apply_subst(goal, subst)

    if is_comparison(goal_inst):
        ok = _eval_comparison(goal_inst, subst)
        txt = f"{_goal_str(goal, subst)} = {'TRUE' if ok else 'FALSE'}  [comparison]"
        lines.append((indent, txt))
        return (ok, subst, lines) if ok else (False, subst, lines)

    # direct fact match
    matched = False
    for fact in facts:
        s = unify(goal_inst, fact, dict(subst))
        if s is not False:
            matched = True
            lines.append((indent, f"{_goal_str(goal, subst)} matches fact {fact}  [subst={s}]"))
            return True, s, lines

    # try rules
    for rule in rules:
        rule_head_inst = apply_subst(rule.head, subst)
        s = unify(goal_inst, rule_head_inst, dict(subst))
        if s is False:
            continue
        lines.append((indent, f"Try rule {rule.name}: {rule.head} <= {rule.body}  [subst={s}]"))
        ok, final_subst, child_lines = _prove_body_backward_tree(
            rule.body, facts, rules, dict(s), depth + 1, max_depth
        )
        if ok:
            lines.append((indent, f"  => proved {_goal_str(rule.head, final_subst)} via {rule.name}  [subst={final_subst}]"))
            lines.extend(child_lines)
            return True, final_subst, lines

    lines.append((indent, f"{_goal_str(goal, subst)}: NO matching fact or rule => NOT proved"))
    return False, subst, lines


def _prove_body_backward_tree(body, facts, rules, subst, depth, max_depth):
    lines = []
    current_subst = subst
    for cond in body:
        if is_comparison(cond):
            ok = _eval_comparison(cond, current_subst)
            inst = apply_subst(cond, current_subst)
            txt = f"{inst[0]}({', '.join(map(str, inst[1:]))}) = {'TRUE' if ok else 'FALSE'}  [comparison]"
            lines.append(("  " * (depth + 1), txt))
            if not ok:
                return False, current_subst, lines
            continue
        inst = apply_subst(cond, current_subst)
        ok, current_subst, step_lines = backward_chain_tree(
            inst, facts, rules, dict(current_subst), depth + 1, max_depth
        )
        lines.extend(step_lines)
        if not ok:
            return False, current_subst, lines
    return True, current_subst, lines


def forward_chain_trace(facts, rules, max_iterations=1000):
    """Returns [(level, rule_name, head_fact, substitution)] showing rules fired per level."""
    facts = set(facts)
    trace = []
    for level in range(max_iterations):
        fired_this_level = []
        for rule in rules:
            for subst in _body_substitutions(rule.body, facts):
                new_fact = apply_subst(rule.head, subst)
                if new_fact not in facts:
                    facts.add(new_fact)
                    fired_this_level.append((level, rule.name, new_fact, dict(subst)))
        if not fired_this_level:
            break
        trace.extend(fired_this_level)
    return trace


def format_tree(lines):
    return "\n".join(text for _, text in lines)
