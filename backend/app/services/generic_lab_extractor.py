"""Format-flexible extraction of laboratory table rows.

No fixed test-name allowlist: accepts unfamiliar assays when a plausible
test label, result and unit or stated reference interval are present.
All values remain unverified OCR output, not clinical findings.
"""
import re

NUM = r"-?\d{1,7}(?:\.\d{1,5})?"
UNIT = r"(?:10[\^*]?\d{1,2}/[A-Za-zµμ]+|[A-Za-zµμ%°][A-Za-z0-9µμ%°/.*^()-]{0,24})"
LABEL = r"[A-Za-z][A-Za-z0-9µμ\s()+/.,%-]{1,89}?"
# Require a numeric value and either a unit or a reference range.
ROW_WITH_UNIT = re.compile(
    rf"^(?P<name>{LABEL})\s+(?P<value>{NUM})\s*(?P<unit>{UNIT})"
    rf"(?:\s+(?P<reference>.+))?$",
    re.IGNORECASE,
)
ROW_WITH_REFERENCE = re.compile(
    rf"^(?P<name>{LABEL})\s+(?P<value>{NUM})\s+(?P<reference>.+)$",
    re.IGNORECASE,
)
QUALITATIVE = re.compile(
    rf"^(?P<name>{LABEL})\s+(?P<value>Negative|Positive|Non-Reactive|Reactive|Trace|Absent|Present|Detected|Not Detected)$",
    re.IGNORECASE,
)
INTERVAL = re.compile(rf"^(?:Normal\s*[:=]?\s*)?(?P<low>{NUM})\s*(?:-|–|—|to)\s*(?P<high>{NUM})(?:\s+[A-Za-zµμ%/]+)?$", re.IGNORECASE)
ONE_SIDED = re.compile(
    rf"^(?P<bound>Below|Under|Less than|Above|Over|Greater than|<=|>=|<|>|≤|≥)\s*(?P<value>{NUM})(?:\s+[A-Za-zµμ%/]+)?$",
    re.IGNORECASE,
)
REFERENCE_MARKER = re.compile(r"^(?:reference|ref\.?|range|normal)\s*[:=]\s*", re.IGNORECASE)
IGNORED_LABELS = {
    "age", "patient", "patient id", "patient name", "report", "report id",
    "laboratory", "lab", "specimen", "status", "date", "collection date",
    "received date", "reported date", "page", "page no", "doctor", "gender",
    "sex", "phone", "contact", "sample", "collection time", "test", "result",
    "unit", "reference interval", "reference range", "total tests",
}
EXCLUDED_WORDS = ("patient ", "report ", "collected ", "contact ", "page ", "generated ", "note ", "fictional ", "sample ", "specimen ")
BAD_UNITS = {"years", "year", "months", "month", "days", "day", "pages", "page", "results"}


def _limits(ref):
    """Return (min, max, status-policy) or None if the range is unavailable."""
    if not ref:
        return None
    ref = REFERENCE_MARKER.sub("", ref.strip())
    interval = INTERVAL.fullmatch(ref)
    if interval:
        low, high = float(interval["low"]), float(interval["high"])
        if low > high:
            return None
        return low, high, "interval"
    bound = ONE_SIDED.fullmatch(ref)
    if bound:
        threshold = float(bound["value"])
        operator = bound["bound"].lower()
        if operator in ("below", "under", "less than", "<=", "<", "≤"):
            return None, threshold, "maximum"
        return threshold, None, "minimum"
    return None


def _status(value, limits):
    if limits is None:
        return None, None, "Reference range not stated"
    low, high, kind = limits
    if kind == "interval":
        return low, high, ("Below reference range" if value < low else
                           "Above reference range" if value > high else
                           "Within reference range")
    if kind == "maximum":
        return None, high, "Above reference range" if value > high else "Within stated limit"
    return low, None, "Below reference range" if value < low else "Within stated limit"


def _safe_label(name):
    name = re.sub(r"\s+", " ", name).strip(" :-")
    if not 2 <= len(name) <= 90 or not re.search(r"[A-Za-z]{2}", name):
        return None
    if name.lower() in IGNORED_LABELS or name.lower().startswith(EXCLUDED_WORDS):
        return None
    if name.count(" ") > 9:
        return None
    return name


def _canonical_label(name, known_patterns):
    """Map familiar alternate names to stable names without requiring that list."""
    cleaned = re.sub(r"\s*\([A-Za-z0-9 ]{2,12}\)$", "", name).strip()
    for test in known_patterns:
        if any(re.fullmatch(alias, cleaned, flags=re.IGNORECASE) for alias in test["aliases"]):
            return test["name"]
    return name


def extract_any_lab_tests(text, known_patterns=(), existing=()):
    """Extract unknown quantitative and qualitative assays without inventing ranges.

    Unrecognized rows with no credible unit/range are ignored rather than
    inventing a measurement. Those rows can require manual review.
    """
    normalized = text.replace("–", "-").replace("—", "-").replace("μ", "µ")
    lines = [re.sub(r"\s+", " ", s).strip() for s in normalized.splitlines() if s.strip()]
    has_table_header = any(
        re.search(r"\btest\b.*\bresult\b", line, re.IGNORECASE) for line in lines
    )
    results = []
    seen = {r["test_name"].casefold() for r in existing}
    for line in lines:
        if len(line) > 190:
            continue
        hit = ROW_WITH_UNIT.fullmatch(line)
        name, value, unit, reference = None, None, None, None
        if hit:
            name, value, unit, reference = (hit["name"], hit["value"], hit["unit"], hit["reference"])
            if unit.lower() in BAD_UNITS:
                continue
            if reference and _limits(reference) is None:
                # Could be a label with an embedded number, e.g. "Vitamin B12 450 pg/mL".
                # Do not promote a random paragraph to a lab row.
                continue
        else:
            hit = ROW_WITH_REFERENCE.fullmatch(line)
            if hit and _limits(hit["reference"]) is not None:
                name, value, reference = hit["name"], hit["value"], hit["reference"]
            else:
                hit = QUALITATIVE.fullmatch(line)
                if hit and has_table_header:
                    name = hit["name"]
                    value = hit["value"].capitalize()
                else:
                    continue

        name = _safe_label(name)
        if not name:
            continue
        canonical = _canonical_label(name, known_patterns)
        if canonical.casefold() in seen:
            continue
        if isinstance(value, str) and re.fullmatch(NUM, value):
            numeric = float(value)
            # Unbounded, unitless numerals in prose are not reliable lab findings.
            if unit is None and _limits(reference) is None:
                continue
            lower, upper, status = _status(numeric, _limits(reference))
            value = numeric
        else:
            lower, upper, status = None, None, "Reference range not stated"
        results.append({
            "test_name": canonical,
            "value": value,
            "unit": unit or "",
            "reference_min": lower,
            "reference_max": upper,
            "status": status,
        })
        seen.add(canonical.casefold())
    return results
