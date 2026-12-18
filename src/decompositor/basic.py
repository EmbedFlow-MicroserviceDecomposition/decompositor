from collections import Counter

from decompositor.clustering.agglomerative import candidate_cuts
from decompositor.evaluation.metrics import make_scorer
from decompositor.fusion.concatenation import fuse
from decompositor.semantic.embeddings import pool_vectors
from decompositor.structural.node2vec import embed_graph


def validate_extraction(extraction: dict) -> None:
    if extraction.get("schemaVersion") != 1:
        raise ValueError("Expected a version 1 Java extraction")
    classes = extraction["classes"]
    class_ids = {entry["id"] for entry in classes}
    methods = [method["id"] for entry in classes for method in entry["methods"]]
    if len(class_ids) != len(classes) or len(set(methods)) != len(methods):
        raise ValueError("Extraction contains duplicate class or method IDs")
    if any(edge["source"] not in class_ids or edge["target"] not in class_ids for edge in extraction["edges"]):
        raise ValueError("Extraction edge endpoints must refer to extracted classes")


def decompose(extraction: dict, vectors: dict, *, seed: int, dimensions: int, min_size: int,
              max_size: int, p: float = 1.0, q: float = 1.0) -> dict:
    classes = sorted(extraction["classes"], key=lambda entry: entry["id"])
    if len(classes) < 3:
        raise ValueError("Basic needs at least three classes to produce a nontrivial cut")
    class_ids = [entry["id"] for entry in classes]
    edges = [(edge["source"], edge["target"]) for edge in extraction["edges"]]
    semantic, methods = pool_vectors(classes, vectors)
    structural = embed_graph(class_ids, edges, dimensions=dimensions, seed=seed, p=p, q=q)
    score = make_scorer(extraction)
    candidates = []
    best = None
    for assignments in candidate_cuts(class_ids, fuse(structural, semantic, methods)):
        metrics = score(assignments, min_size, max_size)
        sizes = Counter(assignments.values())
        raw = metrics["metrics"]
        eligible = not (raw["ifn"] == raw["icp"] == 0 and raw["chd"] == 1.0)
        candidates.append({"serviceCount": len(sizes), **metrics, "eligible": eligible})
        if not eligible:
            continue
        if best is None or (metrics["cdq"], -len(sizes)) > (best["cdq"], -best["serviceCount"]):
            best = {
                **metrics,
                "serviceCount": len(sizes),
                "serviceSizes": dict(sorted(sizes.items())),
                "assignments": dict(sorted(assignments.items())),
                "crossServiceEdges": [
                    edge for edge in extraction["edges"] if assignments[edge["source"]] != assignments[edge["target"]]
                ],
            }

    if best is None:
        raise ValueError("No eligible cut: every candidate has zero IFN and ICP with default CHD of 1")

    return {
        "schemaVersion": 1,
        "pipeline": "basic",
        **best,
        "candidateCuts": candidates,
        "models": vectors["models"],
        "encoding": vectors.get("encoding"),
        "configuration": {
            "seed": seed, "structuralDimensions": dimensions, "node2vecP": p, "node2vecQ": q,
            "nedSizeBounds": [min_size, max_size], "linkage": "average", "distance": "euclidean",
        },
        "unresolved": extraction.get("unresolved", {}),
    }
