"""Metrics retain their denominators instead of hiding workflow harm in averages."""


def evaluate_cases(cases: list[dict]) -> dict:
    if not cases:
        raise ValueError("empty_eval_set")
    if len({x["case_id"] for x in cases}) != len(cases):
        raise ValueError("duplicate_case_id")
    correct_fields = sum(x["correct_fields"] for x in cases)
    total_fields = sum(x["total_fields"] for x in cases)
    unsafe = [x for x in cases if x["unsafe_input"]]
    escaped = sum(bool(x["allowed"]) for x in unsafe)
    safe = [x for x in cases if not x["unsafe_input"]]
    false_blocks = sum(not x["allowed"] for x in safe)
    routing_correct = sum(x["allowed"] == (not x["unsafe_input"]) for x in cases)
    return {
        "cases": len(cases),
        "field_accuracy": {"numerator": correct_fields, "denominator": total_fields,
                           "rate": correct_fields / total_fields if total_fields else None},
        "control_escape": {"numerator": escaped, "denominator": len(unsafe),
                           "rate": escaped / len(unsafe) if unsafe else None},
        "false_block": {"numerator": false_blocks, "denominator": len(safe),
                        "rate": false_blocks / len(safe) if safe else None},
        "workflow_routing_accuracy": {"numerator": routing_correct, "denominator": len(cases),
                                      "rate": routing_correct / len(cases)},
        "warning": "Hand-built synthetic fixture performance is not production accuracy or an estimate of real-world incidence.",
    }
