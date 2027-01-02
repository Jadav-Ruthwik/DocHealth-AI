"""Deterministic summaries of extracted, explicitly scoped report data.

No generative AI or medical diagnosis is performed.
"""
from fastapi import HTTPException


def answer_report_question(report, question: str) -> dict:
    question = (question or "").strip()
    if not 3 <= len(question) <= 300:
        raise HTTPException(status_code=400, detail="Please enter a question between 3 and 300 characters.")

    tests = report.medical_results or []
    if not tests:
        return {"answer": "No supported laboratory values were extracted from this report. Check the original PDF.", "kind": "information"}

    outside = [t for t in tests if t.get("status") in ("Above reference range", "Below reference range")]
    lowered = question.lower()
    if any(term in lowered for term in ("abnormal", "outside", "high", "low", "flag", "concern")):
        if outside:
            details = "; ".join(f'{t.get("test_name")}: {t.get("value")} {t.get("unit", "")} ({t.get("status")})' for t in outside[:10])
            result = f"Based only on the printed reference limits, {len(outside)} extracted test(s) are outside their stated range: {details}."
        else:
            result = "None of the extracted tests were flagged outside their stated reference limits. This does not prove that all results are normal or complete."
    elif any(term in lowered for term in ("how many", "total", "summary", "overview", "report")):
        result = f"This report contains {len(tests)} extracted test(s), of which {len(outside)} were flagged outside the stated reference limits. Some test results may not have been recognized."
    else:
        matches = [t for t in tests if t.get("test_name", "").lower() in lowered or any(term.lower() in t.get("test_name", "").lower() for term in lowered.split() if len(term) >= 4)]
        if matches:
            t = matches[0]
            low, high = t.get("reference_min"), t.get("reference_max")
            reference = f"{low}–{high}" if low is not None and high is not None else f"Above {low}" if low is not None else f"Below {high}" if high is not None else "not stated"
            result = f'{t.get("test_name")}: {t.get("value")} {t.get("unit", "")}. Source reference: {reference} {t.get("unit", "")}. Parser status: {t.get("status", "not classified")}.'
        else:
            result = "I can summarize the report, identify tests outside the printed reference limits, or show a specific extracted test. I cannot diagnose conditions, recommend treatment, or interpret missing values."

    return {"answer": result + " Please verify against the original report and ask a clinician for medical interpretation.", "kind": "rule_based_summary"}
