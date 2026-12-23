"""Simple dependency-graph stress test for essential service availability."""
from collections import deque

def reachable_services(edges: dict[str, list[str]], sources: list[str], failed: set[str] | None = None) -> set[str]:
    """Edges point from a functioning source/service to a service it can support."""
    failed = failed or set()
    seen = {node for node in sources if node not in failed}
    queue = deque(seen)
    while queue:
        node = queue.popleft()
        for nxt in edges.get(node, []):
            if nxt not in failed and nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen

def service_retention(edges: dict[str, list[str]], sources: list[str], critical: set[str], failed: set[str]) -> float:
    if not critical:
        raise ValueError("at least one critical service is required")
    available = reachable_services(edges, sources, failed)
    return len(critical & available) / len(critical)
