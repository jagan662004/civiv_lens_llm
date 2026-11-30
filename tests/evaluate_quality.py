"""Run from project root: .venv/Scripts/python tests/evaluate_quality.py [--live]
Default: score the real local index. --live also sends synthetic cases to the
configured LLM via the analysis pipeline. No citizen records or API writes.
Reference labels are provisional educational examples; review before reporting.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
POLICY = "Grievance-Redressal-Policy.pdf"
CHARTER = "citizen_charter_phagwara.pdf"
POLICE = "SAS Nagar Police Mohali.pdf"
# Each reference is a known evidence-bearing PDF page (one-based).
SEARCH = [
    ("Which channels accept new public grievances in Punjab?", None, POLICY, 9),
    ("What objective does Punjab set for its grievance redressal policy?", None, POLICY, 6),
    ("Where do I enter beneficiary details on the grievance application?", None, "PGRS-Fill-Form-v4.0-1.pdf", 1),
    ("What is the toll free number on the Phagwara Municipal Corporation citizen charter?", "Phagwara", CHARTER, 1),
    ("What does the traffic department say about parking where drivers cannot see fifty meters?", "SAS Nagar", POLICE, 5),
    ("What rules apply to reversing a vehicle on a public road?", "SAS Nagar", POLICE, 7),
]
# Complaint, accepted department terms, provisional urgency on the app's 1–5 scale.
TRIAGE = [
    ("One public bin is full. Collection is tomorrow. No waste has spilled.", ("sanitation", "solid waste", "waste management"), 2),
    ("A water main has burst and the entire neighbourhood has had no drinking water for two days.", ("water supply", "water utility", "water department", "water works"), 4),
    ("A streetlight has been out for a week on a busy pedestrian crossing. Drivers struggle to see pedestrians.", ("street lighting", "street light", "streetlight", "electrical", "electricity"), 4),
    ("A small surface crack on a quiet public road needs routine patching. It is passable and no one is at risk.", ("road maintenance", "roads", "public works", "road department", "road infrastructure"), 2),
]


def score_retrieval():
    from backend.rag.retriever import retrieve_documents
    hits = 0
    for query, city, source, page in SEARCH:
        results = retrieve_documents(query, city=city, n_results=3)
        hit = any(row["source"] == source and row["page"] == page for row in results[:3])
        hits += hit
        print(f"{'HIT' if hit else 'MISS'} | {query} | reference: {source} p.{page}")
    print(f"Reference-page Hit@3: {hits}/{len(SEARCH)} ({hits / len(SEARCH):.1%})")


def score_triage():
    from backend.ai_analyze import analyze_complaint
    completed = correct = absolute_error = 0
    for complaint, aliases, expected in TRIAGE:
        try:
            result = analyze_complaint(complaint=complaint)
        except Exception as exc:
            print("Incomplete case:", complaint, type(exc).__name__)
            continue
        completed += 1
        label = re.sub(r"[^a-z0-9]+", " ", result.department.lower()).strip()
        matched = any(f" {alias} " in f" {label} " for alias in aliases)
        correct += matched
        absolute_error += abs(expected - result.urgency)
        print(f"{complaint} | {result.department} | family match={matched} | urgency {result.urgency}, reference {expected}")
    print(f"Completion: {completed}/{len(TRIAGE)}")
    if completed:
        print(f"Department family match on completed cases: {correct}/{completed} ({correct/completed:.1%})")
        print(f"Urgency mean absolute error: {absolute_error/completed:.2f} points")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    score_retrieval()
    if args.live:
        score_triage()
