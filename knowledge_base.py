from inference_engine import Rule


DOMAIN_FACTS = [
    # candidate facts: (predicate, name, value)
    ("has_skill", "Alice", "Python"),
    ("has_skill", "Alice", "SQL"),
    ("has_skill", "Alice", "Django"),
    ("years_experience", "Alice", 3),
    ("degree_level", "Alice", 3),
    ("location", "Alice", "Bangalore"),
    ("notice_period", "Alice", 15),

    ("has_skill", "Bob", "Java"),
    ("has_skill", "Bob", "Spring Boot"),
    ("has_skill", "Bob", "SQL"),
    ("years_experience", "Bob", 5),
    ("degree_level", "Bob", 4),
    ("location", "Bob", "Pune"),
    ("notice_period", "Bob", 30),

    ("has_skill", "Charlie", "Python"),
    ("has_skill", "Charlie", "React"),
    ("years_experience", "Charlie", 1),
    ("degree_level", "Charlie", 3),
    ("location", "Charlie", "Remote"),
    ("notice_period", "Charlie", 7),

    ("has_skill", "Diana", "Python"),
    ("has_skill", "Diana", "AWS"),
    ("has_skill", "Diana", "Docker"),
    ("years_experience", "Diana", 4),
    ("degree_level", "Diana", 3),
    ("location", "Diana", "Bangalore"),
    ("notice_period", "Diana", 60),

    ("has_skill", "Eve", "JavaScript"),
    ("has_skill", "Eve", "React"),
    ("years_experience", "Eve", 2),
    ("degree_level", "Eve", 2),
    ("location", "Eve", "Chennai"),
    ("notice_period", "Eve", 15),

    # job facts: (predicate, job_id, value)
    ("job_requires_skill", "J1", "Python"),
    ("job_requires_skill", "J1", "SQL"),
    ("job_requires_experience", "J1", 2),
    ("job_requires_education", "J1", 3),
    ("job_location", "J1", "Bangalore"),
    ("job_title", "J1", "Backend Developer"),

    ("job_requires_skill", "J2", "Java"),
    ("job_requires_skill", "J2", "Spring Boot"),
    ("job_requires_experience", "J2", 3),
    ("job_requires_education", "J2", 4),
    ("job_location", "J2", "Pune"),
    ("job_title", "J2", "Java Architect"),

    ("job_requires_skill", "J3", "Python"),
    ("job_requires_skill", "J3", "React"),
    ("job_requires_experience", "J3", 2),
    ("job_requires_education", "J3", 3),
    ("job_location", "J3", "Remote"),
    ("job_title", "J3", "Full Stack Developer"),

    ("job_requires_skill", "J4", "Python"),
    ("job_requires_skill", "J4", "AWS"),
    ("job_requires_skill", "J4", "Docker"),
    ("job_requires_experience", "J4", 3),
    ("job_requires_education", "J4", 3),
    ("job_location", "J4", "Bangalore"),
    ("job_title", "J4", "DevOps Engineer"),

    ("job_requires_skill", "J5", "JavaScript"),
    ("job_requires_skill", "J5", "React"),
    ("job_requires_experience", "J5", 1),
    ("job_requires_education", "J5", 2),
    ("job_location", "J5", "Chennai"),
    ("job_title", "J5", "Frontend Developer"),

    # degree level reference (higher number = higher degree)
    ("degree_level_label", "1", "High School"),
    ("degree_level_label", "2", "Diploma"),
    ("degree_level_label", "3", "Bachelor"),
    ("degree_level_label", "4", "Master"),
    ("degree_level_label", "5", "PhD"),
]


def make_rule(name, head, body):
    return Rule(head=head, body=body, name=name)


DOMAIN_RULES = [
    # R1: candidate has a required skill of the job -> skill_match(c, j, s)
    make_rule(
        "R1_skill_match",
        ("skill_match", "?c", "?j", "?s"),
        [
            ("job_requires_skill", "?j", "?s"),
            ("has_skill", "?c", "?s"),
        ],
    ),

    # R2: experience meets requirement -> experience_ok(c, j)
    make_rule(
        "R2_experience_ok",
        ("experience_ok", "?c", "?j"),
        [
            ("job_requires_experience", "?j", "?req_years"),
            ("years_experience", "?c", "?cand_years"),
            ("ge", "?cand_years", "?req_years"),
        ],
    ),

    # R3: experience below requirement -> experience_gap(c, j)
    make_rule(
        "R3_experience_gap",
        ("experience_gap", "?c", "?j"),
        [
            ("job_requires_experience", "?j", "?req_years"),
            ("years_experience", "?c", "?cand_years"),
            ("lt", "?cand_years", "?req_years"),
        ],
    ),

    # R4: education meets requirement -> education_ok(c, j)
    make_rule(
        "R4_education_ok",
        ("education_ok", "?c", "?j"),
        [
            ("job_requires_education", "?j", "?req_level"),
            ("degree_level", "?c", "?cand_level"),
            ("ge", "?cand_level", "?req_level"),
        ],
    ),

    # R5: education below requirement -> education_gap(c, j)
    make_rule(
        "R5_education_gap",
        ("education_gap", "?c", "?j"),
        [
            ("job_requires_education", "?j", "?req_level"),
            ("degree_level", "?c", "?cand_level"),
            ("lt", "?cand_level", "?req_level"),
        ],
    ),

    # R6: location matches -> location_ok(c, j)
    make_rule(
        "R6_location_ok",
        ("location_ok", "?c", "?j"),
        [
            ("job_location", "?j", "?loc"),
            ("location", "?c", "?loc"),
        ],
    ),

    # R7: short notice period -> available_soon(c)
    make_rule(
        "R7_available_soon",
        ("available_soon", "?c"),
        [
            ("notice_period", "?c", "?days"),
            ("le", "?days", 15),
        ],
    ),

    # R8: strong match = experience_ok + education_ok + location_ok
    make_rule(
        "R8_strong_match_core",
        ("strong_match_core", "?c", "?j"),
        [
            ("experience_ok", "?c", "?j"),
            ("education_ok", "?c", "?j"),
            ("location_ok", "?c", "?j"),
        ],
    ),

    # R9: hire recommendation = strong match + available soon
    make_rule(
        "R9_hire_recommendation",
        ("hire_recommendation", "?c", "?j"),
        [
            ("strong_match_core", "?c", "?j"),
            ("available_soon", "?c"),
        ],
    ),

    # R10: conditional offer due to experience gap
    make_rule(
        "R10_conditional_experience",
        ("conditional_offer", "?c", "?j", "experience"),
        [
            ("education_ok", "?c", "?j"),
            ("location_ok", "?c", "?j"),
            ("experience_gap", "?c", "?j"),
        ],
    ),

    # R11: conditional offer due to education gap
    make_rule(
        "R11_conditional_education",
        ("conditional_offer", "?c", "?j", "education"),
        [
            ("experience_ok", "?c", "?j"),
            ("location_ok", "?c", "?j"),
            ("education_gap", "?c", "?j"),
        ],
    ),

    # R12: not eligible due to experience gap
    make_rule(
        "R12_not_eligible_experience",
        ("not_eligible", "?c", "?j", "experience"),
        [
            ("experience_gap", "?c", "?j"),
        ],
    ),

    # R13: not eligible due to education gap
    make_rule(
        "R13_not_eligible_education",
        ("not_eligible", "?c", "?j", "education"),
        [
            ("education_gap", "?c", "?j"),
        ],
    ),

    # R14: degree level label lookup -> degree_label(c, label)
    make_rule(
        "R15_degree_label",
        ("degree_label", "?c", "?label"),
        [
            ("degree_level", "?c", "?level"),
            ("degree_level_label", "?level", "?label"),
        ],
    ),

    # R16: job education requirement label -> job_edu_label(j, label)
    make_rule(
        "R16_job_edu_label",
        ("job_edu_label", "?j", "?label"),
        [
            ("job_requires_education", "?j", "?level"),
            ("degree_level_label", "?level", "?label"),
        ],
    ),

    # R17: long notice period -> not_available_soon(c)
    make_rule(
        "R17_not_available_soon",
        ("not_available_soon", "?c"),
        [
            ("notice_period", "?c", "?days"),
            ("gt", "?days", 15),
        ],
    ),
]


def get_facts():
    return list(DOMAIN_FACTS)


def get_rules():
    return list(DOMAIN_RULES)


def get_job_required_skills(job_id, facts):
    return [s for (p, j, s) in facts if p == "job_requires_skill" and j == job_id]


def get_candidate_skills(candidate, facts):
    return [s for (p, c, s) in facts if p == "has_skill" and c == candidate]


def get_fact_summary():
    return {
        "candidates": ["Alice", "Bob", "Charlie", "Diana", "Eve"],
        "jobs": ["J1", "J2", "J3", "J4", "J5"],
        "job_titles": {
            "J1": "Backend Developer",
            "J2": "Java Architect",
            "J3": "Full Stack Developer",
            "J4": "DevOps Engineer",
            "J5": "Frontend Developer",
        },
    }
