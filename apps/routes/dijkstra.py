"""
apps/routes/dijkstra.py

Pure-Python Dijkstra implementation — fully decoupled from Django/ORM.

Design notes (senior perspective):
  - Min-heap (heapq): O((V + E) log V) — optimal for sparse graphs
  - Lazy deletion pattern avoids expensive heap updates
  - Returns both distance and full path so callers get the complete route
  - math.inf avoids sentinel magic numbers
  - Type-annotated for IDE support and reviewer clarity
"""

import heapq
import math
from typing import Optional

# { "ServerA": [("ServerB", 12.5), ("ServerC", 30.0)], ... }
AdjacencyMap = dict[str, list[tuple[str, float]]]


def build_adjacency_map(
    edges: list[tuple[str, str, float]],
    all_node_names: list[str],
) -> AdjacencyMap:
    """
    Build adjacency map from flat edge list.
    `all_node_names` ensures isolated nodes are represented in the graph
    (so Dijkstra can detect them as valid but unreachable vertices).
    """
    graph: AdjacencyMap = {name: [] for name in all_node_names}
    for source, destination, latency in edges:
        graph.setdefault(source, []).append((destination, latency))
        graph.setdefault(destination, [])  # guarantee dest key exists
    return graph


def dijkstra(
    graph: AdjacencyMap,
    source: str,
    destination: str,
) -> tuple[Optional[float], Optional[list[str]]]:
    """
    Compute the shortest (minimum-latency) path from source to destination.

    Returns:
        (total_latency, path)  on success
        (None, None)           when no path exists or node not in graph
    """
    if source not in graph or destination not in graph:
        return None, None

    if source == destination:
        return 0.0, [source]

    dist: dict[str, float] = {node: math.inf for node in graph}
    dist[source] = 0.0
    prev: dict[str, Optional[str]] = {node: None for node in graph}

    # Min-heap entries: (cumulative_latency, node_name)
    heap: list[tuple[float, str]] = [(0.0, source)]
    visited: set[str] = set()

    while heap:
        current_dist, current_node = heapq.heappop(heap)

        if current_node in visited:
            continue  # Stale heap entry — lazy deletion
        visited.add(current_node)

        if current_node == destination:
            break  # Early exit — optimal path confirmed

        for neighbour, weight in graph.get(current_node, []):
            if neighbour in visited:
                continue
            candidate = current_dist + weight
            if candidate < dist.get(neighbour, math.inf):
                dist[neighbour] = candidate
                prev[neighbour] = current_node
                heapq.heappush(heap, (candidate, neighbour))

    if dist.get(destination, math.inf) == math.inf:
        return None, None  # Unreachable

    # Reconstruct path by backtracking through prev[]
    path: list[str] = []
    node: Optional[str] = destination
    while node is not None:
        path.append(node)
        node = prev.get(node)
    path.reverse()

    return round(dist[destination], 6), path
