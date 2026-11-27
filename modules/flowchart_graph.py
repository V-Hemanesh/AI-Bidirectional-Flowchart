"""
modules/flowchart_graph.py

Builds a directed graph (adjacency list) from recognised symbols and
connectors. This intermediate representation is consumed by both the
code generator and the flowchart renderer.

Graph format
------------
{
    'nodes': [
        {
            'id':       'node_0',
            'type':     'start_end' | 'process' | 'decision' | 'io',
            'text':     'Start',
            'center':   (cx, cy),
            'bbox':     (x, y, w, h),
        },
        ...
    ],
    'edges': [
        {
            'from': 'node_0',
            'to':   'node_1',
            'label': '',          # '' | 'YES' | 'NO'
        },
        ...
    ],
    'start_node': 'node_0',
    'end_nodes':  ['node_5'],
}
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


def build_graph(
    symbols: List[Dict[str, Any]],
    connectors: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Build the intermediate directed graph.

    Parameters
    ----------
    symbols    : list of symbol dicts from symbol_recognition
    connectors : list of connector dicts from connector_detection

    Returns
    -------
    Graph dict (see module docstring for schema)
    """
    nodes = []
    for sym in symbols:
        nodes.append({
            'id':     sym['id'],
            'type':   sym['type'],
            'text':   sym.get('text', ''),
            'center': sym.get('center', (0, 0)),
            'bbox':   sym.get('bbox', (0, 0, 0, 0)),
        })

    edges = []
    for conn in connectors:
        from_id = conn.get('from_id') or conn.get('from')
        to_id = conn.get('to_id') or conn.get('to')
        if from_id and to_id:
            edges.append({
                'from':  from_id,
                'to':    to_id,
                'label': conn.get('label', ''),
            })

    # Identify start and end nodes
    start_node = _find_start(nodes, edges)
    end_nodes  = _find_ends(nodes, edges)

    # Topological order for clean code generation
    topo_order = _topological_sort(nodes, edges, start_node)

    return {
        'nodes':      nodes,
        'edges':      edges,
        'start_node': start_node,
        'end_nodes':  end_nodes,
        'topo_order': topo_order,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _find_start(nodes: List[Dict], edges: List[Dict]) -> Optional[str]:
    """
    The start node is:
    1. The node of type 'start_end' with no incoming edges, OR
    2. The first node in topological order if none found.
    """
    to_ids = {e['to'] for e in edges}
    # Prefer a start_end terminator with no incoming edges
    for node in nodes:
        if node['type'] == 'start_end' and node['id'] not in to_ids:
            return node['id']
    # Fallback: any node with no incoming edges
    for node in nodes:
        if node['id'] not in to_ids:
            return node['id']
    return nodes[0]['id'] if nodes else None


def _find_ends(nodes: List[Dict], edges: List[Dict]) -> List[str]:
    """
    End nodes are start_end terminators with no outgoing edges,
    or any leaf node if none found.
    """
    from_ids = {e['from'] for e in edges}
    ends = [n['id'] for n in nodes if n['id'] not in from_ids]
    # Prefer those explicitly typed as start_end
    se_ends = [n['id'] for n in nodes if n['type'] == 'start_end' and n['id'] not in from_ids]
    return se_ends if se_ends else ends


def _topological_sort(
    nodes: List[Dict],
    edges: List[Dict],
    start: Optional[str]
) -> List[str]:
    """
    Kahn's algorithm for topological sort.
    Returns a list of node ids in execution order.
    Falls back to spatial order if a cycle is detected.
    """
    from collections import deque

    node_ids = {n['id'] for n in nodes}
    in_degree: Dict[str, int] = {nid: 0 for nid in node_ids}
    adj: Dict[str, List[str]] = {nid: [] for nid in node_ids}

    for edge in edges:
        f, t = edge['from'], edge['to']
        if f in adj and t in in_degree:
            adj[f].append(t)
            in_degree[t] += 1

    queue = deque()
    if start and start in in_degree:
        queue.append(start)
    else:
        for nid, deg in in_degree.items():
            if deg == 0:
                queue.append(nid)

    order: List[str] = []
    visited = set()
    while queue:
        nid = queue.popleft()
        if nid in visited:
            continue
        visited.add(nid)
        order.append(nid)
        for neighbour in adj[nid]:
            in_degree[neighbour] -= 1
            if in_degree[neighbour] == 0:
                queue.append(neighbour)

    # If not all nodes visited (cycle), append remaining in spatial order
    remaining = [n['id'] for n in nodes if n['id'] not in visited]
    order.extend(remaining)

    return order
