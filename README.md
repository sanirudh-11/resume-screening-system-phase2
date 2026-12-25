# Phase 2 — Rule-Based Resume Screening Chatbot (No AI API)

Offline, knowledge-based chatbot for the resume screening domain. Rebuilds the Phase 1 chatbot
**without OpenAI or any AI API** using facts, first-order rules, and a hand-written inference
engine (`unify`, forward chaining, backward chaining), plus resolution-based proof by contradiction.

## Requirements satisfied
- Works offline; no `OPENAI_API_KEY`, no Ollama/Hugging Face generation.
- Never hallucinates: answers derived only from the knowledge base.
- Explains every answer ("Why?") by showing rules/facts used.
- Intent recognition (keywords/regex + TF-IDF cosine similarity fallback).
- Knowledge base with facts + **17 first-order rules with variables**.
- Inference engine: `unify()`, `forward_chain()`, `backward_chain()` written from scratch.
- Dialogue memory, follow-up questions for missing info.
- Proof trees: forward chaining, backward chaining, resolution (proof by contradiction).
- 10-query evaluation + Phase 1 vs Phase 2 comparison table.

## Files
- `inference_engine.py` — `Rule`, `unify`, `forward_chain`, `backward_chain`
- `knowledge_base.py` — domain facts + 17 rules (candidates, jobs, skills, experience, education, location)
- `intent_recognizer.py` — regex/keyword + TF-IDF intent classification
- `dialogue_manager.py` — conversation state, follow-ups, eligibility checks, Why explanations
- `resolution.py` — ground-clause resolution prover (proof by contradiction)
- `chatbot.py` — CLI chatbot entry point
- `test_queries.py` — 10-query runner + proof trees + comparison table

## How to run
```
cd phase2
python chatbot.py
```
Example interactions:
```
You: is Alice eligible for J1
You: skills of Bob
You: compare Alice and Bob
You: list jobs
You: why is Alice eligible for J1?
You: quit
```

Run the 10-query evaluation and proof trees:
```
cd phase2
python test_queries.py
```

## Constraints (per assignment)
- Allowed: Python, NLTK, scikit-learn (TF-IDF only), spaCy tokenization, regex, your own UI/file handling.
- Not allowed: any AI API (OpenAI/Gemini/Claude/Groq), Ollama or HF text-generation models, Rasa/Dialogflow/ChatterBot, Prolog/pyDatalog in the implementation.
- `unify()`, `forward_chain()`, `backward_chain()`, domain rules, and the comparison must be your own work.

## Submission
- Place this `phase2/` folder in your existing Phase 1 GitHub repo.
- Include a README (this file) explaining how to run.
- Report must contain: GitHub link, resolution trees, forward/backward chaining trees, Phase 1 vs Phase 2 comparison, 10-query table, AI-use declaration, both team members' names/USNs.
- Commit daily; both members must contribute.
