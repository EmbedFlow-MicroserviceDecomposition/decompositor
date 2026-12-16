from collections.abc import Iterator

import numpy as np
from scipy.cluster.hierarchy import linkage


def candidate_cuts(class_ids: list[str], vectors: np.ndarray) -> Iterator[dict[str, int]]:
    """Yield each nontrivial cut from one average-linkage dendrogram."""
    count = len(class_ids)
    if count < 3:
        raise ValueError("Basic needs at least three classes to produce a nontrivial cut")
    # Euclidean distance is defined even when every view for a class is zero.
    hierarchy = linkage(vectors, method="average", metric="euclidean")
    active = {i: [i] for i in range(count)}
    for step, (left, right, _, _) in enumerate(hierarchy[:-1]):
        active[count + step] = active.pop(int(left)) + active.pop(int(right))
        yield {
            class_ids[index]: service
            for service, group in enumerate(sorted(active.values(), key=min), start=1)
            for index in group
        }
