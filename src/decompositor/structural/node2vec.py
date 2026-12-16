import random
from collections.abc import Iterable

import numpy as np
from gensim.models import Word2Vec


def embed_graph(
    class_ids: list[str],
    edges: Iterable[tuple[str, str]],
    *,
    dimensions: int,
    seed: int,
    walks_per_node: int = 10,
    walk_length: int = 20,
    p: float = 1.0,
    q: float = 1.0,
) -> np.ndarray:
    """Fit skip-gram vectors on second-order walks over undirected dependencies."""
    neighbors = {node: set() for node in class_ids}
    for source, target in edges:
        if source != target:
            neighbors[source].add(target)
            neighbors[target].add(source)
    ordered_neighbors = {node: sorted(adjacent) for node, adjacent in neighbors.items()}
    nodes = sorted(node for node in neighbors if neighbors[node])
    rng = random.Random(seed)
    walks = []
    for _ in range(walks_per_node):
        rng.shuffle(nodes)
        for node in nodes:
            walk = [node]
            for _ in range(walk_length - 1):
                adjacent = ordered_neighbors[walk[-1]]
                if len(walk) == 1 or (p == 1.0 and q == 1.0):
                    walk.append(rng.choice(adjacent))
                else:
                    previous = walk[-2]
                    weights = [
                        1 / p if neighbor == previous else
                        1.0 if neighbor in neighbors[previous] else 1 / q
                        for neighbor in adjacent
                    ]
                    walk.append(rng.choices(adjacent, weights=weights)[0])
            walks.append(walk)

    vectors = np.zeros((len(class_ids), dimensions), dtype=np.float32)
    if walks:
        model = Word2Vec(
            walks, vector_size=dimensions, window=5, min_count=1,
            workers=1, sg=1, seed=seed, epochs=5,
        )
        for index, node in enumerate(class_ids):
            if node in model.wv:
                vectors[index] = model.wv[node]
    return vectors
