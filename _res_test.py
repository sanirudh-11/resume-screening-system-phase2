from resolution import fact_to_clause, rule_to_clause, resolution_prove

clauses = set()
facts = [
    ("job_requires_experience", "J1", 2),
    ("years_experience", "Alice", 3),
    ("job_requires_education", "J1", 3),
    ("degree_level", "Alice", 3),
    ("job_location", "J1", "Bangalore"),
    ("location", "Alice", "Bangalore"),
    ("notice_period", "Alice", 15),
]
rules = [
    (("experience_ok", "Alice", "J1"),
     [("job_requires_experience", "J1", 2), ("years_experience", "Alice", 3)]),
    (("education_ok", "Alice", "J1"),
     [("job_requires_education", "J1", 3), ("degree_level", "Alice", 3)]),
    (("location_ok", "Alice", "J1"),
     [("job_location", "J1", "Bangalore"), ("location", "Alice", "Bangalore")]),
    (("strong_match_core", "Alice", "J1"),
     [("experience_ok", "Alice", "J1"), ("education_ok", "Alice", "J1"),
      ("location_ok", "Alice", "J1")]),
    (("available_soon", "Alice"),
     [("notice_period", "Alice", 15)]),
    (("hire_recommendation", "Alice", "J1"),
     [("strong_match_core", "Alice", "J1"), ("available_soon", "Alice")]),
]
for f in facts:
    clauses.add(fact_to_clause(f))
for h, b in rules:
    clauses.add(rule_to_clause(h, b))

proved, steps = resolution_prove(clauses, ("strong_match_core", "Alice", "J1"))
print("Q1 strong_match_core(Alice,J1) proved:", proved)
print("steps:", len(steps))
for c1, c2, r in steps[:12]:
    print(" ", clause_str(c1), " X ", clause_str(c2), " => ", clause_str(r))

# NO case
clauses2 = set()
facts2 = [
    ("job_requires_experience", "J1", 2),
    ("years_experience", "Eve", 2),
    ("job_requires_education", "J1", 3),
    ("degree_level", "Eve", 2),
    ("job_location", "J1", "Bangalore"),
    ("location", "Eve", "Chennai"),
]
rules2 = [
    (("experience_ok", "Eve", "J1"),
     [("job_requires_experience", "J1", 2), ("years_experience", "Eve", 2)]),
    (("education_ok", "Eve", "J1"),
     [("job_requires_education", "J1", 3), ("degree_level", "Eve", 2)]),
    (("location_ok", "Eve", "J1"),
     [("job_location", "J1", "Bangalore"), ("location", "Eve", "Chennai")]),
    (("strong_match_core", "Eve", "J1"),
     [("experience_ok", "Eve", "J1"), ("education_ok", "Eve", "J1"),
      ("location_ok", "Eve", "J1")]),
]
for f in facts2:
    clauses2.add(fact_to_clause(f))
for h, b in rules2:
    clauses2.add(rule_to_clause(h, b))
proved2, _ = resolution_prove(clauses2, ("strong_match_core", "Eve", "J1"))
print("Q3 strong_match_core(Eve,J1) proved:", proved2, "(expect False)")
