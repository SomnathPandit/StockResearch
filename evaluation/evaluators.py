# evaluation/evaluators.py

def _get_output(run):
    return (run.outputs or {}) if run else {}


def _get_reference(example):
    return (example.outputs or {}) if example else {}


def _text(value) -> str:
    if isinstance(value, str):
        return value

    if isinstance(value, (dict, list)):
        return str(value)

    return "" if value is None else str(value)


def evaluate_required_facts(run, example):
    output = _get_output(run)
    reference = _get_reference(example)

    response = _text(output.get("output")).lower()
    required = reference.get("required_facts", [])

    if not required:
        return {
            "key": "required_fact_coverage",
            "score": 1.0,
            "comment": "No required facts configured.",
        }

    missing = [
        fact for fact in required
        if str(fact).lower() not in response
    ]

    score = (len(required) - len(missing)) / len(required)

    return {
        "key": "required_fact_coverage",
        "score": score,
        "comment": f"Missing facts: {missing}",
    }


def evaluate_screening_results(run, example):
    output = _get_output(run)
    reference = _get_reference(example)

    expected = reference.get("expected_tickers")
    if expected is None:
        return {
            "key": "screening_correctness",
            "score": 1.0,
            "comment": "Not applicable to this dataset.",
        }

    actual = output.get("qualifying_tickers", [])

    passed = set(actual) == set(expected)

    return {
        "key": "screening_correctness",
        "score": float(passed),
        "comment": (
            f"Expected={expected}; actual={actual}"
        ),
    }


def evaluate_tool_selection(run, example):
    output = _get_output(run)
    reference = _get_reference(example)

    expected = reference.get("expected_tools")
    actual = output.get("tool_calls")

    if expected is None or actual is None:
        return {
            "key": "tool_selection",
            "score": 1.0,
            "comment": (
                "Not measured: configure expected_tools "
                "and instrument actual tool calls."
            ),
        }

    expected_set = set(expected)
    actual_set = set(actual)

    precision = (
        len(expected_set & actual_set) / len(actual_set)
        if actual_set else 0.0
    )

    recall = (
        len(expected_set & actual_set) / len(expected_set)
        if expected_set else 1.0
    )

    # Keep precision and recall separate in the result.
    return [
        {
            "key": "tool_precision",
            "score": precision,
        },
        {
            "key": "tool_recall",
            "score": recall,
        },
    ]