import re
import sys


def is_var(x):
    return isinstance(x, str) and (x[0].isupper() or x[0] == "_")


def parse_atom(text):
    text = text.strip()
    neg = text.startswith("\\+")
    if neg:
        text = text[2:].strip()
    m = re.fullmatch(r"([a-z]\w*)\((.*)\)", text)
    if not m:
        raise ValueError(f"can't read: {text}")
    args = tuple(a.strip() for a in m.group(2).split(","))
    return (neg, m.group(1), args)


def split_goals(body):
    goals, depth, cur = [], 0, ""
    for ch in body:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            goals.append(cur)
            cur = ""
        else:
            cur += ch
    goals.append(cur)
    return [parse_atom(g) for g in goals if g.strip()]


def load_kb(path):
    rules = []
    text = open(path).read()
    for clause in text.split("."):
        clause = clause.strip()
        if not clause:
            continue
        if ":-" in clause:
            head, body = clause.split(":-")
            rules.append((parse_atom(head), split_goals(body)))
        else:
            rules.append((parse_atom(clause), []))
    return rules


def walk(x, theta):
    while is_var(x) and x in theta:
        x = theta[x]
    return x


def unify(a, b, theta):
    if theta is None:
        return None
    a, b = walk(a, theta), walk(b, theta)
    if a == b:
        return theta
    if is_var(a):
        return {**theta, a: b}
    if is_var(b):
        return {**theta, b: a}
    return None


def unify_args(xs, ys, theta):
    if len(xs) != len(ys):
        return None
    for x, y in zip(xs, ys):
        theta = unify(x, y, theta)
        if theta is None:
            return None
    return theta


rename_count = 0


def rename(rule):
    global rename_count
    rename_count += 1
    n = rename_count
    head, body = rule
    def fix(atom):
        neg, pred, args = atom
        return (neg, pred, tuple(f"{a}_{n}" if is_var(a) else a for a in args))
    return fix(head), [fix(g) for g in body]


def show(atom, theta):
    neg, pred, args = atom
    shown = []
    for a in args:
        v = walk(a, theta)
        shown.append("_" if is_var(v) else v)
    s = f"{pred}({', '.join(shown)})"
    return f"not {s}" if neg else s


def prove(goal, rules, theta, depth=0, max_depth=50):
    if depth > max_depth:
        return
    neg, pred, args = goal
    if neg:
        for _ in prove((False, pred, args), rules, theta, depth + 1, max_depth):
            return
        yield theta, (show(goal, theta), [])
        return
    for rule in rules:
        if rule[0][1] != pred:
            continue
        head, body = rename(rule)
        new_theta = unify_args(head[2], args, theta)
        if new_theta is None:
            continue
        for final, proofs in prove_all(body, rules, new_theta, depth + 1, max_depth):
            yield final, (show(goal, final), proofs)


def prove_all(goals, rules, theta, depth, max_depth):
    if not goals:
        yield theta, []
        return
    first, rest = goals[0], goals[1:]
    for theta1, proof1 in prove(first, rules, theta, depth, max_depth):
        for theta2, proofs in prove_all(rest, rules, theta1, depth, max_depth):
            yield theta2, [proof1] + proofs


def ask(query, rules):
    goal = parse_atom(query)
    variables = [a for a in goal[2] if is_var(a)]
    answers, proofs = [], {}
    for theta, proof in prove(goal, rules, {}):
        answer = tuple(walk(v, theta) for v in variables)
        if answer not in proofs:
            answers.append(answer)
            proofs[answer] = proof
    return variables, answers, proofs


def print_proof(proof, indent=0):
    text, children = proof
    print("  " * indent + text)
    for child in children:
        print_proof(child, indent + 1)


def main():
    rules = load_kb(sys.argv[1] if len(sys.argv) > 1 else "kb.pl")
    query = sys.argv[2] if len(sys.argv) > 2 else "can_take(maya, C)"
    variables, answers, proofs = ask(query, rules)
    if not answers:
        print("false")
        return
    for answer in answers:
        if variables:
            print(", ".join(f"{v} = {a}" for v, a in zip(variables, answer)))
        else:
            print("true")
    if "--why" in sys.argv:
        print()
        print_proof(proofs[answers[0]])


if __name__ == "__main__":
    main()
