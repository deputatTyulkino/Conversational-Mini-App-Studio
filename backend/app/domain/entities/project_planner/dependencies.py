from collections import deque
from uuid import UUID

from app.domain.exceptions.project_planner import DependencyCycleError


def build_indegree(graph: dict[UUID, list[UUID]]) -> dict[UUID, int]:
    indegree = dict.fromkeys(graph, 0)
    for successors in graph.values():
        for successor in successors:
            indegree[successor] += 1
    return indegree


def kahn_topological_sort(graph: dict[UUID, list[UUID]]) -> list[UUID]:
    indegree = build_indegree(graph)
    queue = deque(node for node, degree in indegree.items() if degree == 0)
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for successor in graph[node]:
            indegree[successor] -= 1
            if indegree[successor] == 0:
                queue.append(successor)
    if len(order) != len(indegree):
        raise DependencyCycleError()
    return order
