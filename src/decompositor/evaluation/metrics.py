import re
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from math import log1p
from statistics import mean

WEIGHTS = {"ifn": 0.20734, "icp": 0.18615, "ned": 0.27509, "chd": 0.33142}


def _terms(text: str) -> frozenset[str]:
    words = re.findall(r"[A-Z]+(?=[A-Z][a-z]|\b)|[A-Z]?[a-z]+|[0-9]+", text)
    return frozenset(word.lower() for word in words)


def _jaccard(left: frozenset, right: frozenset) -> float:
    union = left | right
    return len(left & right) / len(union) if union else 1.0


def make_scorer(extraction: dict):
    methods = {
        method["id"]: (_terms(method.get("domainText", method["name"])), frozenset(method["parameterTypes"]),
                       frozenset([method["returnType"]]))
        for entry in extraction["classes"] for method in entry["methods"]
    }
    dependencies = {(edge["source"], edge["target"]) for edge in extraction["edges"]}
    calls = {
        (edge["source"], edge["target"], edge.get("targetMethod"))
        for edge in extraction["edges"] if edge["kind"] == "CALL"
    }
    call_pairs = {(source, target) for source, target, _ in calls}

    @lru_cache(maxsize=65536)
    def operation_similarity(left: str, right: str) -> tuple[float, float]:
        left_terms, left_parameters, left_returns = methods[left]
        right_terms, right_parameters, right_returns = methods[right]
        return (
            _jaccard(left_terms, right_terms),
            (_jaccard(left_parameters, right_parameters) + _jaccard(left_returns, right_returns)) / 2,
        )

    def score(assignments: dict[str, int], min_size: int, max_size: int) -> dict:
        sizes = Counter(assignments.values())
        count = len(sizes)
        internal = Counter()
        crossing = Counter()
        for source, target in dependencies:
            left, right = assignments[source], assignments[target]
            if left == right:
                internal[left] += 1
            else:
                crossing[tuple(sorted((left, right)))] += 1

        interface_classes = {target for source, target in call_pairs if assignments[source] != assignments[target]}
        cross_calls = sum(assignments[source] != assignments[target] for source, target in call_pairs)
        operations = defaultdict(set)
        for source, target, method in calls:
            if assignments[source] != assignments[target] and method in methods:
                operations[assignments[target]].add(method)

        domain_scores, message_scores = [], []
        for service in sizes:
            domain_total = message_total = pair_count = 0
            for left, right in combinations(sorted(operations[service]), 2):
                domain, message = operation_similarity(left, right)
                domain_total += domain
                message_total += message
                pair_count += 1
            domain_scores.append(domain_total / pair_count if pair_count else 1.0)
            message_scores.append(message_total / pair_count if pair_count else 1.0)

        intra = mean(internal[service] / size**2 for service, size in sizes.items())
        inter = sum(
            edges / (2 * sizes[left] * sizes[right]) for (left, right), edges in crossing.items()
        ) / (count * (count - 1) / 2) if count > 1 else 0.0
        metrics = {
            "sm": intra - inter,
            "ifn": len(interface_classes) / count,
            "icp": cross_calls / len(call_pairs) if call_pairs else 0.0,
            "ned": sum(not min_size <= size <= max_size for size in sizes.values()) / count,
            "chd": mean(domain_scores),
            "chm": mean(message_scores),
            "bcp": None,
            "callPairCount": len(call_pairs),
        }
        utilities = {
            "ifn": 1 / (1 + log1p(metrics["ifn"])),
            "icp": 1 - metrics["icp"],
            "ned": 1 - metrics["ned"],
            "chd": metrics["chd"],
        }
        return {
            "metrics": metrics,
            "utilities": utilities,
            "cdq": sum(WEIGHTS[name] * utility for name, utility in utilities.items()),
        }

    return score
