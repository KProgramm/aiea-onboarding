from backward import ask, load_kb

rules = load_kb("kb.pl")


def values(query):
    variables, answers, _ = ask(query, rules)
    return sorted(a[0] for a in answers) if variables else bool(answers)


tests = [
    ("completed(krish, cse30)", True),
    ("completed(maya, cse12)", False),
    ("prereq(cse101, cse16)", True),
    ("requires(cse130, cse20)", True),
    ("requires(cse20, cse130)", False),
    ("requires(cse120, P)", ["cse101", "cse12", "cse16", "cse20", "cse30"]),
    ("missing_prereq(maya, cse101, P)", ["cse12", "cse30"]),
    ("can_take(krish, C)", ["cse101"]),
    ("can_take(maya, C)", ["cse12", "cse30"]),
    ("can_take(S, cse101)", ["krish"]),
    ("can_take(krish, cse120)", False),
    ("intro_course(C)", ["cse16", "cse20"]),
]

passed = 0
for query, expected in tests:
    got = values(query)
    ok = got == expected
    passed += ok
    print(f"{'PASS' if ok else 'FAIL'}  {query:<36} {got}")

print(f"\n{passed}/{len(tests)} tests passed")
