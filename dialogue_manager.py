from intent_recognizer import IntentRecognizer
from knowledge_base import (
    get_facts,
    get_rules,
    get_job_required_skills,
    get_candidate_skills,
    get_fact_summary,
)
from inference_engine import (
    forward_chain,
    backward_chain,
    apply_subst,
    unify,
)


DEGREE_LABELS = {"1": "High School", "2": "Diploma", "3": "Bachelor", "4": "Master", "5": "PhD"}


class DialogueManager:
    def __init__(self):
        self.facts = get_facts()
        self.rules = get_rules()
        self.recognizer = IntentRecognizer(use_tfidf=True)
        self.derived_facts, self.derived_list, self.forward_trace = forward_chain(self.facts, self.rules)
        self.history = []
        self.pending = None  # {"slot": str, "candidate": str, "job": str, "intent": str}
        self.last_proof = None  # (goal, success, subst, proof)
        self.context = {"candidate": None, "job": None}

    # ---------------- conversation memory ----------------
    def add_history(self, role, content):
        self.history.append({"role": role, "content": content})

    def recent_history(self, n=6):
        return self.history[-n:]

    # ---------------- inference helpers ----------------
    def _fact_set(self):
        return set(self.facts) | set(self.derived_list)

    def _candidate_field(self, candidate, field):
        for (p, c, v) in self.facts:
            if p == field and c == candidate:
                return v
        return None

    def _job_field(self, job, field):
        for (p, j, v) in self.facts:
            if p == field and j == job:
                return v
        return None

    def _backward(self, goal):
        success, subst, proof = backward_chain(goal, list(self._fact_set()), self.rules)
        self.last_proof = (goal, success, subst, proof)
        return success, subst, proof

    # ---------------- eligibility ----------------
    def check_eligibility(self, candidate, job):
        required = get_job_required_skills(job, self.facts)
        have = get_candidate_skills(candidate, self.facts)
        have_set = set(have)
        matched = [s for s in required if s in have_set]
        missing = [s for s in required if s not in have_set]

        exp_ok, _, _ = self._backward(("experience_ok", candidate, job))
        edu_ok, _, _ = self._backward(("education_ok", candidate, job))
        loc_ok, _, _ = self._backward(("location_ok", candidate, job))

        all_skills = len(required) > 0 and len(missing) == 0
        eligible = all_skills and exp_ok and edu_ok

        cand_years = self._candidate_field(candidate, "years_experience")
        req_years = self._job_field(job, "job_requires_experience")
        cand_level = self._candidate_field(candidate, "degree_level")
        req_level = self._job_field(job, "job_requires_education")

        self.context["candidate"] = candidate
        self.context["job"] = job

        return {
            "candidate": candidate,
            "job": job,
            "required_skills": required,
            "matched_skills": matched,
            "missing_skills": missing,
            "all_skills_matched": all_skills,
            "experience_ok": exp_ok,
            "education_ok": edu_ok,
            "location_ok": loc_ok,
            "candidate_years": cand_years,
            "required_years": req_years,
            "candidate_level": cand_level,
            "required_level": req_level,
            "eligible": eligible,
        }

    def format_eligibility(self, res):
        lines = []
        lines.append(f"{res['candidate']} for {res['job']} ({self._job_field(res['job'], 'job_title')}):")
        if res["eligible"]:
            lines.append("Verdict: ELIGIBLE")
        else:
            lines.append("Verdict: NOT ELIGIBLE")
        lines.append(f"Skills: matched {res['matched_skills']} of required {res['required_skills']}")
        if res["missing_skills"]:
            lines.append(f"Missing required skills: {', '.join(res['missing_skills'])}")
        lines.append(f"Experience: {res['candidate_years']} yrs vs required {res['required_years']} yrs -> {'OK' if res['experience_ok'] else 'GAP'}")
        lines.append(f"Education: level {res['candidate_level']} vs required {res['required_level']} -> {'OK' if res['education_ok'] else 'GAP'}")
        lines.append(f"Location: {'OK' if res['location_ok'] else 'mismatch'}")
        return "\n".join(lines)

    # ---------------- strong match / hire ----------------
    def check_strong_match(self, candidate, job):
        strong, subst, proof = self._backward(("strong_match_core", candidate, job))
        hire, _, _ = self._backward(("hire_recommendation", candidate, job))
        soon, _, _ = self._backward(("available_soon", candidate,))
        self.context["candidate"] = candidate
        self.context["job"] = job
        return {
            "candidate": candidate,
            "job": job,
            "strong_match": strong,
            "hire_recommendation": hire,
            "available_soon": soon,
        }

    # ---------------- intent routing ----------------
    def _extract_entities(self, text, intent, groups):
        candidate = groups.get("candidate")
        job = groups.get("job")
        c1 = groups.get("c1")
        c2 = groups.get("c2")
        skill = groups.get("skill")
        # fallback: find known names/jobs in text
        import re as _re
        if not candidate:
            for name in ["Alice", "Bob", "Charlie", "Diana", "Eve"]:
                if _re.search(r"\b" + name + r"\b", text, _re.IGNORECASE):
                    candidate = name
                    break
        if not job:
            for j in ["J1", "J2", "J3", "J4", "J5"]:
                if j in text.upper():
                    job = j
                    break
        return candidate, job, c1, c2, skill

    def process(self, user_message):
        self.add_history("user", user_message)

        # handle pending follow-up answer
        if self.pending:
            return self._handle_followup_answer(user_message)

        intent, groups, score = self.recognizer.recognize(user_message)
        candidate, job, c1, c2, skill = self._extract_entities(user_message, intent, groups)

        response = ""
        needs_followup = False

        if intent == "eligibility_check":
            if not candidate or not job:
                response = "Please tell me both the candidate name and the job (e.g., 'Is Alice eligible for J1?')."
                needs_followup = True
                self.pending = {"slot": "candidate_job", "intent": "eligibility_check"}
            else:
                res = self.check_eligibility(candidate, job)
                response = self.format_eligibility(res)
                response += "\n\nType 'why' if you want the rules used for this decision."

        elif intent == "strong_match_check":
            if not candidate or not job:
                response = "Please specify the candidate and job (e.g., 'strong match Alice for J1')."
                needs_followup = True
                self.pending = {"slot": "candidate_job", "intent": "strong_match_check"}
            else:
                res = self.check_strong_match(candidate, job)
                verdict = "STRONG MATCH" if res["strong_match"] else "not a strong match"
                avail = "and available soon" if res["available_soon"] else ""
                response = f"{candidate} for {res['job']}: {verdict} {avail}. Hire recommendation: {'YES' if res['hire_recommendation'] else 'NO'}."

        elif intent == "hire_recommendation":
            if not candidate:
                response = "Which candidate should I check? (e.g., 'hire Alice for J1')"
                needs_followup = True
                self.pending = {"slot": "candidate", "intent": "hire_recommendation"}
            else:
                j = job or "J1"
                res = self.check_strong_match(candidate, j)
                response = f"Hire recommendation for {candidate} on {j}: {'YES' if res['hire_recommendation'] else 'NO'} (strong match: {res['strong_match']}, available soon: {res['available_soon']})."

        elif intent == "skill_check":
            if not candidate:
                response = "Which candidate's skills do you want to know? (e.g., 'skills of Alice')"
                needs_followup = True
                self.pending = {"slot": "candidate", "intent": "skill_check"}
            else:
                skills = get_candidate_skills(candidate, self.facts)
                if job:
                    required = get_job_required_skills(job, self.facts)
                    missing = [s for s in required if s not in set(skills)]
                    response = f"{candidate} skills: {', '.join(skills) if skills else 'none recorded'}. For {job}, missing required: {', '.join(missing) if missing else 'none'}."
                else:
                    response = f"{candidate} skills: {', '.join(skills) if skills else 'none recorded'}."

        elif intent == "experience_check":
            if not candidate:
                response = "Which candidate? (e.g., 'experience of Alice')"
                needs_followup = True
                self.pending = {"slot": "candidate", "intent": "experience_check"}
            else:
                years = self._candidate_field(candidate, "years_experience")
                response = f"{candidate} has approximately {years} years of experience." if years is not None else f"No experience recorded for {candidate}."

        elif intent == "education_check":
            if not candidate:
                response = "Which candidate? (e.g., 'education of Alice')"
                needs_followup = True
                self.pending = {"slot": "candidate", "intent": "education_check"}
            else:
                level = self._candidate_field(candidate, "degree_level")
                label = DEGREE_LABELS.get(str(level), f"level {level}") if level is not None else None
                response = f"{candidate} education: {label}." if label else f"No education recorded for {candidate}."

        elif intent == "location_check":
            if not candidate:
                response = "Which candidate? (e.g., 'location of Alice')"
                needs_followup = True
                self.pending = {"slot": "candidate", "intent": "location_check"}
            else:
                loc = self._candidate_field(candidate, "location")
                response = f"{candidate} is located in {loc}." if loc else f"No location recorded for {candidate}."

        elif intent == "available_soon":
            if not candidate:
                response = "Which candidate? (e.g., 'is Alice available soon')"
                needs_followup = True
                self.pending = {"slot": "candidate", "intent": "available_soon"}
            else:
                soon, _, _ = self._backward(("available_soon", candidate,))
                days = self._candidate_field(candidate, "notice_period")
                response = f"{candidate} is {'available soon (<=15 days)' if soon else 'NOT available soon'} (notice period: {days} days)."

        elif intent == "list_candidates":
            summary = get_fact_summary()
            response = "Candidates: " + ", ".join(summary["candidates"]) + "."

        elif intent == "list_jobs":
            summary = get_fact_summary()
            jobs = summary["jobs"]
            titles = summary["job_titles"]
            response = "Jobs: " + ", ".join(f"{j} ({titles[j]})" for j in jobs) + "."

        elif intent == "compare_candidates":
            if not c1 or not c2:
                response = "Please name two candidates (e.g., 'compare Alice and Bob')."
                needs_followup = True
                self.pending = {"slot": "two_candidates", "intent": "compare_candidates"}
            else:
                j = job or "J1"
                r1 = self.check_eligibility(c1, j)
                r2 = self.check_eligibility(c2, j)
                response = (f"Comparison for {j}:\n{c1}: {'ELIGIBLE' if r1['eligible'] else 'NOT ELIGIBLE'} "
                            f"(skills {len(r1['matched_skills'])}/{len(r1['required_skills'])}, exp {r1['candidate_years']}yr)\n"
                            f"{c2}: {'ELIGIBLE' if r2['eligible'] else 'NOT ELIGIBLE'} "
                            f"(skills {len(r2['matched_skills'])}/{len(r2['required_skills'])}, exp {r2['candidate_years']}yr)")

        elif intent == "why_explanation":
            response = self._explain_why(user_message)

        elif intent == "out_of_domain":
            response = "I can only answer questions about the resume screening domain (candidates, jobs, skills, experience, education, eligibility). I don't have information about that."

        else:
            response = "I'm not sure I understand. You can ask about candidate eligibility, skills, experience, education, job matches, or type 'list candidates' / 'list jobs'."

        self.add_history("assistant", response)
        return response

    def _handle_followup_answer(self, user_message):
        pending = self.pending
        self.pending = None
        text = user_message.lower()

        if pending["slot"] == "candidate_job":
            import re as _re
            candidate = None
            job = None
            for name in ["Alice", "Bob", "Charlie", "Diana", "Eve"]:
                if _re.search(r"\b" + name + r"\b", text, _re.IGNORECASE):
                    candidate = name
                    break
            for j in ["J1", "J2", "J3", "J4", "J5"]:
                if j in text.upper():
                    job = j
                    break
            if not candidate or not job:
                msg = "I still need both a candidate name and a job (e.g., 'Alice for J1')."
                self.add_history("assistant", msg)
                self.pending = pending
                return msg
            if pending["intent"] == "eligibility_check":
                res = self.check_eligibility(candidate, job)
                msg = self.format_eligibility(res)
            else:
                res = self.check_strong_match(candidate, job)
                verdict = "STRONG MATCH" if res["strong_match"] else "not a strong match"
                msg = f"{candidate} for {res['job']}: {verdict}. Hire recommendation: {'YES' if res['hire_recommendation'] else 'NO'}."
            self.add_history("assistant", msg)
            return msg

        if pending["slot"] == "candidate":
            candidate = None
            for name in ["Alice", "Bob", "Charlie", "Diana", "Eve"]:
                if name.lower() in text:
                    candidate = name
                    break
            if not candidate:
                msg = "Please specify a candidate name (Alice, Bob, Charlie, Diana, Eve)."
                self.add_history("assistant", msg)
                self.pending = pending
                return msg
            job = pending.get("job") or "J1"
            if pending["intent"] == "skill_check":
                skills = get_candidate_skills(candidate, self.facts)
                msg = f"{candidate} skills: {', '.join(skills) if skills else 'none recorded'}."
            elif pending["intent"] == "experience_check":
                years = self._candidate_field(candidate, "years_experience")
                msg = f"{candidate} has approximately {years} years of experience." if years is not None else f"No experience recorded for {candidate}."
            elif pending["intent"] == "education_check":
                level = self._candidate_field(candidate, "degree_level")
                label = DEGREE_LABELS.get(str(level), f"level {level}") if level is not None else None
                msg = f"{candidate} education: {label}." if label else f"No education recorded for {candidate}."
            elif pending["intent"] == "location_check":
                loc = self._candidate_field(candidate, "location")
                msg = f"{candidate} is located in {loc}." if loc else f"No location recorded for {candidate}."
            elif pending["intent"] == "available_soon":
                soon, _, _ = self._backward(("available_soon", candidate,))
                days = self._candidate_field(candidate, "notice_period")
                msg = f"{candidate} is {'available soon' if soon else 'not available soon'} (notice: {days} days)."
            elif pending["intent"] == "hire_recommendation":
                res = self.check_strong_match(candidate, job)
                msg = f"Hire recommendation for {candidate} on {job}: {'YES' if res['hire_recommendation'] else 'NO'} (strong match: {res['strong_match']})."
            else:
                msg = "Got it. What would you like to know about " + candidate + "?"
            self.add_history("assistant", msg)
            return msg

        if pending["slot"] == "two_candidates":
            names = [n for n in ["Alice", "Bob", "Charlie", "Diana", "Eve"] if n.lower() in text]
            if len(names) < 2:
                msg = "Please name two candidates (e.g., 'Alice and Bob')."
                self.add_history("assistant", msg)
                self.pending = pending
                return msg
            c1, c2 = names[0], names[1]
            j = pending.get("job") or "J1"
            r1 = self.check_eligibility(c1, j)
            r2 = self.check_eligibility(c2, j)
            msg = (f"Comparison for {j}:\n{c1}: {'ELIGIBLE' if r1['eligible'] else 'NOT ELIGIBLE'}\n"
                   f"{c2}: {'ELIGIBLE' if r2['eligible'] else 'NOT ELIGIBLE'}")
            self.add_history("assistant", msg)
            return msg

        msg = "Thanks. How else can I help?"
        self.add_history("assistant", msg)
        return msg

    def _explain_why(self, user_message):
        import re as _re
        # find candidate and job in message
        candidate = None
        job = None
        for name in ["Alice", "Bob", "Charlie", "Diana", "Eve"]:
            if _re.search(r"\b" + name + r"\b", user_message, _re.IGNORECASE):
                candidate = name
                break
        for j in ["J1", "J2", "J3", "J4", "J5"]:
            if j in user_message.upper():
                job = j
                break

        if not candidate or not job:
            if self.context.get("candidate") and self.context.get("job"):
                candidate = self.context["candidate"]
                job = self.context["job"]
            else:
                return "Tell me which candidate and job to explain (e.g., 'why is Alice eligible for J1?')."

        res = self.check_eligibility(candidate, job)
        strong_ok, _, strong_proof = self._backward(("strong_match_core", candidate, job))

        lines = [f"Why analysis for {candidate} -> {job}:"]
        if res["eligible"] and strong_ok:
            lines.append("Result: ELIGIBLE / STRONG MATCH (all conditions proved via backward chaining).")
        elif res["eligible"]:
            lines.append("Result: ELIGIBLE (skills + experience + education met).")
        else:
            lines.append("Result: NOT ELIGIBLE (one or more conditions failed).")

        lines.append("\nConditions checked (forward-chained facts):")
        lines.append(f"  - all required skills matched: {res['all_skills_matched']}")
        if res["missing_skills"]:
            lines.append(f"  - missing required skills: {', '.join(res['missing_skills'])}")
        lines.append(f"  - experience_ok: {res['experience_ok']} ({res['candidate_years']}yr vs {res['required_years']}yr required)")
        lines.append(f"  - education_ok: {res['education_ok']} (level {res['candidate_level']} vs {res['required_level']} required)")
        lines.append(f"  - location_ok: {res['location_ok']}")
        lines.append(f"  - strong_match_core: {strong_ok}")

        lines.append("\nBackward chaining proof for strong_match_core:")
        for step in strong_proof[:14]:
            lines.append(f"  - {step}")

        lines.append("\nNote: This is a rule-based decision-support explanation, not a hiring decision.")
        return "\n".join(lines)
