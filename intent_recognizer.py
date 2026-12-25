import re
from typing import Optional, Tuple, List


INTENT_PATTERNS = [
    ("eligibility_check", [
        r"\bis\s+(?P<candidate>\w+)\s+eligible\s+for\s+(?P<job>J\d+)\b",
        r"\b(?P<candidate>\w+)\s+eligible\s+(?P<job>J\d+)\b",
        r"\bcan\s+(?P<candidate>\w+)\s+(?:apply\s+for|get)\s+(?P<job>J\d+)\b",
        r"\beligibility\s+of\s+(?P<candidate>\w+)\s+for\s+(?P<job>J\d+)\b",
    ]),
    ("strong_match_check", [
        r"\bstrong match\s+(?P<candidate>\w+)\s+(?P<job>J\d+)\b",
        r"\bis\s+(?P<candidate>\w+)\s+a\s+strong match\s+for\s+(?P<job>J\d+)\b",
        r"\b(?P<candidate>\w+)\s+strong match\s+(?P<job>J\d+)\b",
    ]),
    ("hire_recommendation", [
        r"\bhire\s+(?P<candidate>\w+)\s+for\s+(?P<job>J\d+)\b",
        r"\brecommend\s+(?P<candidate>\w+)\s+for\s+(?P<job>J\d+)\b",
        r"\bshould\s+we\s+hire\s+(?P<candidate>\w+)\b",
    ]),
    ("skill_check", [
        r"\bskills?\s+of\s+(?P<candidate>\w+)\b",
        r"\b(?P<candidate>\w+)\s+(?:knows|has)\s+(?P<skill>\w+)\b",
        r"\bdoes\s+(?P<candidate>\w+)\s+have\s+(?P<skill>\w+)\b",
        r"\bmissing skills?\s+(?P<candidate>\w+)\s+(?P<job>J\d+)\b",
        r"\b(?P<candidate>\w+)\s+skills?\b",
    ]),
    ("experience_check", [
        r"\bexperience\s+of\s+(?P<candidate>\w+)\b",
        r"\b(?P<candidate>\w+)\s+years?\s+of\s+experience\b",
        r"\bexperience\s+(?P<candidate>\w+)\b",
    ]),
    ("education_check", [
        r"\beducation\s+of\s+(?P<candidate>\w+)\b",
        r"\bdegree\s+of\s+(?P<candidate>\w+)\b",
        r"\b(?P<candidate>\w+)\s+degree\b",
    ]),
    ("location_check", [
        r"\blocation\s+of\s+(?P<candidate>\w+)\b",
        r"\b(?P<candidate>\w+)\s+location\b",
    ]),
    ("available_soon", [
        r"\bis\s+(?P<candidate>\w+)\s+available\s+soon\b",
        r"\b(?P<candidate>\w+)\s+notice period\b",
        r"\bnotice period\s+of\s+(?P<candidate>\w+)\b",
    ]),
    ("list_candidates", [
        r"\blist\s+candidates\b",
        r"\ball candidates\b",
        r"\bcandidates\b",
    ]),
    ("list_jobs", [
        r"\blist\s+jobs\b",
        r"\ball jobs\b",
        r"\bjobs\b",
    ]),
    ("compare_candidates", [
        r"\bcompare\s+(?P<c1>\w+)\s+and\s+(?P<c2>\w+)\b",
        r"\b(?P<c1>\w+)\s+vs\s+(?P<c2>\w+)\b",
        r"\b(?P<c1>\w+)\s+versus\s+(?P<c2>\w+)\b",
    ]),
    ("why_explanation", [
        r"\bwhy\s+(.+)\b",
        r"\bexplain\s+(.+)\b",
        r"\bbecause\b",
    ]),
    ("out_of_domain", [
        r"\b(weather|news|sports|movie|song|joke|recipe)\b",
    ]),
]


TFIDF_EXAMPLES = {
    "eligibility_check": [
        "is Alice eligible for J1",
        "can Bob apply for J2",
        "eligibility of Charlie for J3",
        "will Diana get J4",
        "is Eve suitable for J5",
    ],
    "strong_match_check": [
        "strong match Alice for J1",
        "is Bob a strong match for J2",
        "Charlie strong match J3",
    ],
    "hire_recommendation": [
        "hire Alice for J1",
        "recommend Bob for J2",
        "should we hire Charlie",
    ],
    "skill_check": [
        "skills of Alice",
        "does Bob know Java",
        "missing skills Alice J1",
        "Charlie skills",
    ],
    "experience_check": [
        "experience of Alice",
        "Bob years of experience",
        "Charlie experience",
    ],
    "education_check": [
        "education of Alice",
        "degree of Bob",
        "Charlie degree",
    ],
    "location_check": [
        "location of Alice",
        "Bob location",
    ],
    "available_soon": [
        "is Alice available soon",
        "Bob notice period",
    ],
    "list_candidates": [
        "list candidates",
        "all candidates",
    ],
    "list_jobs": [
        "list jobs",
        "all jobs",
    ],
    "compare_candidates": [
        "compare Alice and Bob",
        "Alice vs Bob",
    ],
    "why_explanation": [
        "why is Alice eligible for J1",
        "explain why Bob is not eligible",
    ],
    "out_of_domain": [
        "what is the weather today",
        "tell me a joke",
        "latest news",
    ],
}


class IntentRecognizer:
    def __init__(self, use_tfidf: bool = True):
        self.use_tfidf = use_tfidf
        self._vectorizer = None
        self._intent_matrix = None
        self._intent_labels = []
        if use_tfidf:
            self._build_tfidf()

    def _build_tfidf(self):
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.metrics.pairwise import cosine_similarity
            self._TfidfVectorizer = TfidfVectorizer
            self._cosine_similarity = cosine_similarity
            corpus = []
            labels = []
            for intent, examples in TFIDF_EXAMPLES.items():
                for ex in examples:
                    corpus.append(ex)
                    labels.append(intent)
            self._intent_labels = labels
            self._vectorizer = self._TfidfVectorizer().fit(corpus)
            self._intent_matrix = self._vectorizer.transform(corpus)
        except Exception:
            self.use_tfidf = False

    def _regex_match(self, text: str) -> Optional[Tuple[str, dict, float]]:
        for intent, patterns in INTENT_PATTERNS:
            for pat in patterns:
                m = re.search(pat, text, re.IGNORECASE)
                if m:
                    return intent, m.groupdict(), 0.95
        return None

    def _tfidf_match(self, text: str) -> Optional[Tuple[str, dict, float]]:
        if not self.use_tfidf:
            return None
        try:
            vec = self._vectorizer.transform([text])
            sims = self._cosine_similarity(vec, self._intent_matrix)[0]
            best_idx = int(sims.argmax())
            best_score = float(sims[best_idx])
            if best_score < 0.30:
                return None
            return self._intent_labels[best_idx], {}, best_score
        except Exception:
            return None

    def recognize(self, text: str) -> Tuple[str, dict, float]:
        regex_res = self._regex_match(text)
        if regex_res:
            return regex_res
        tfidf_res = self._tfidf_match(text)
        if tfidf_res:
            return tfidf_res
        return "out_of_domain", {}, 0.5
