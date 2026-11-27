"""
modules/ast_parser.py

Parse Python source code using the built-in `ast` module and build
an intermediate flowchart graph representation.

Supported AST node types
-------------------------
  ast.Assign           → PROCESS
  ast.AugAssign        → PROCESS
  ast.Expr (call)
      input()          → IO (input)
      print()          → IO (output)
      other calls      → PROCESS
  ast.If               → DECISION + branches
  ast.For              → DECISION (loop) + body
  ast.While            → DECISION (loop) + body
  ast.FunctionDef      → PROCESS (function header)
  ast.Return           → PROCESS
  ast.Break            → PROCESS
  ast.Continue         → PROCESS
  ast.Pass             → (skipped)
"""

import ast
import logging
from typing import Dict, Any, List, Tuple, Optional

logger = logging.getLogger(__name__)

_node_counter = 0


def _new_id() -> str:
    global _node_counter
    _node_counter += 1
    return f'n{_node_counter}'


def parse_python_code(code: str) -> Dict[str, Any]:
    """
    Parse Python source code and build a flowchart graph.

    Parameters
    ----------
    code : str  Python source code

    Returns
    -------
    dict:
        valid    – bool
        error    – error string (if not valid)
        graph    – flowchart graph dict (nodes + edges)
        warnings – list of warning strings
    """
    global _node_counter
    _node_counter = 0  # Reset per call

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {
            'valid': False,
            'error': f'Line {exc.lineno}: {exc.msg}',
            'graph': None,
            'warnings': [],
        }

    warnings: List[str] = []
    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []

    # Build graph
    start_id = _new_id()
    end_id   = _new_id()
    nodes.append({'id': start_id, 'type': 'start_end', 'text': 'Start', 'source': ''})

    # Traverse the module body
    last_ids = [start_id]  # list of "current tail" nodes
    _process_stmts(tree.body, nodes, edges, last_ids, warnings)

    # Connect remaining tails to END
    end_node = {'id': end_id, 'type': 'start_end', 'text': 'End', 'source': ''}
    nodes.append(end_node)
    for lid in last_ids:
        edges.append({'from': lid, 'to': end_id, 'label': ''})

    graph = {
        'nodes':      nodes,
        'edges':      edges,
        'start_node': start_id,
        'end_nodes':  [end_id],
        'topo_order': [n['id'] for n in nodes],
    }

    return {
        'valid':    True,
        'error':    None,
        'graph':    graph,
        'warnings': warnings,
    }


# ---------------------------------------------------------------------------
# Statement processing
# ---------------------------------------------------------------------------
def _process_stmts(
    stmts: List[ast.stmt],
    nodes: List[Dict],
    edges: List[Dict],
    tail: List[str],
    warnings: List[str],
) -> None:
    """
    Process a list of statements, threading 'tail' through each one.
    'tail' is updated in-place: it always holds the ids of the nodes
    that need to be connected to the next statement.
    """
    for stmt in stmts:
        _process_stmt(stmt, nodes, edges, tail, warnings)


def _process_stmt(
    stmt: ast.stmt,
    nodes: List[Dict],
    edges: List[Dict],
    tail: List[str],
    warnings: List[str],
) -> None:
    """Dispatch a single AST statement to the appropriate handler."""

    # ---- Assignment ----
    if isinstance(stmt, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
        text = ast.unparse(stmt) if hasattr(ast, 'unparse') else _safe_unparse(stmt)
        nid = _new_id()
        nodes.append({'id': nid, 'type': 'process', 'text': text, 'source': text})
        _connect_tails(tail, nid, edges)
        tail[:] = [nid]
        return

    # ---- Expr statement (function calls) ----
    if isinstance(stmt, ast.Expr):
        if isinstance(stmt.value, ast.Call):
            call = stmt.value
            func_name = _get_func_name(call)
            text = ast.unparse(stmt) if hasattr(ast, 'unparse') else _safe_unparse(stmt)
            if func_name == 'print':
                nid = _new_id()
                nodes.append({'id': nid, 'type': 'io', 'text': f'Output: {text}', 'source': text})
                _connect_tails(tail, nid, edges)
                tail[:] = [nid]
            elif func_name == 'input':
                nid = _new_id()
                nodes.append({'id': nid, 'type': 'io', 'text': f'Input: {text}', 'source': text})
                _connect_tails(tail, nid, edges)
                tail[:] = [nid]
            else:
                nid = _new_id()
                nodes.append({'id': nid, 'type': 'process', 'text': text, 'source': text})
                _connect_tails(tail, nid, edges)
                tail[:] = [nid]
        return

    # ---- If statement ----
    if isinstance(stmt, ast.If):
        _process_if(stmt, nodes, edges, tail, warnings)
        return

    # ---- For loop ----
    if isinstance(stmt, ast.For):
        _process_for(stmt, nodes, edges, tail, warnings)
        return

    # ---- While loop ----
    if isinstance(stmt, ast.While):
        _process_while(stmt, nodes, edges, tail, warnings)
        return

    # ---- Function definition ----
    if isinstance(stmt, ast.FunctionDef):
        func_text = f'def {stmt.name}(...)'
        nid = _new_id()
        nodes.append({'id': nid, 'type': 'process', 'text': func_text, 'source': func_text})
        _connect_tails(tail, nid, edges)
        tail[:] = [nid]
        # Process function body
        _process_stmts(stmt.body, nodes, edges, tail, warnings)
        return

    # ---- Return ----
    if isinstance(stmt, ast.Return):
        text = ast.unparse(stmt) if hasattr(ast, 'unparse') else 'return'
        nid = _new_id()
        nodes.append({'id': nid, 'type': 'process', 'text': text, 'source': text})
        _connect_tails(tail, nid, edges)
        tail[:] = [nid]
        return

    # ---- Break / Continue ----
    if isinstance(stmt, (ast.Break, ast.Continue)):
        text = 'break' if isinstance(stmt, ast.Break) else 'continue'
        nid = _new_id()
        nodes.append({'id': nid, 'type': 'process', 'text': text, 'source': text})
        _connect_tails(tail, nid, edges)
        tail[:] = [nid]
        return

    # ---- Pass ----
    if isinstance(stmt, ast.Pass):
        return  # Skip pass statements in the flowchart

    # ---- Fallback ----
    try:
        text = ast.unparse(stmt) if hasattr(ast, 'unparse') else str(type(stmt).__name__)
        warnings.append(f'Statement "{text[:60]}" mapped to a generic PROCESS node.')
        nid = _new_id()
        nodes.append({'id': nid, 'type': 'process', 'text': text, 'source': text})
        _connect_tails(tail, nid, edges)
        tail[:] = [nid]
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Control flow handlers
# ---------------------------------------------------------------------------
def _process_if(stmt: ast.If, nodes, edges, tail, warnings):
    cond = ast.unparse(stmt.test) if hasattr(ast, 'unparse') else 'condition'
    dec_id = _new_id()
    nodes.append({'id': dec_id, 'type': 'decision', 'text': cond, 'source': cond})
    _connect_tails(tail, dec_id, edges)

    # TRUE branch
    true_tail = [dec_id]
    _process_stmts(stmt.body, nodes, edges, true_tail, warnings)
    # Mark last edge from decision as YES
    _label_outgoing_edge(edges, dec_id, true_tail[0] if true_tail != [dec_id] else None, 'YES')

    # FALSE / elif / else branch
    false_tail = [dec_id]
    if stmt.orelse:
        _process_stmts(stmt.orelse, nodes, edges, false_tail, warnings)
    _label_outgoing_edge(edges, dec_id, false_tail[0] if false_tail != [dec_id] else None, 'NO')

    # Merge tails
    merge_tail = list(set(true_tail + false_tail))
    tail[:] = merge_tail


def _process_for(stmt: ast.For, nodes, edges, tail, warnings):
    iter_text = (
        f'for {ast.unparse(stmt.target)} in {ast.unparse(stmt.iter)}'
        if hasattr(ast, 'unparse')
        else 'for loop'
    )
    cond = f'{ast.unparse(stmt.target)} in {ast.unparse(stmt.iter)}' if hasattr(ast, 'unparse') else 'for item in iterable'
    dec_id = _new_id()
    nodes.append({'id': dec_id, 'type': 'decision', 'text': cond, 'source': iter_text})
    _connect_tails(tail, dec_id, edges)

    # Loop body
    body_tail = [dec_id]
    _process_stmts(stmt.body, nodes, edges, body_tail, warnings)
    # Back-edge: last body node → decision
    for bt in body_tail:
        edges.append({'from': bt, 'to': dec_id, 'label': 'YES'})

    # After loop (orelse or continue)
    if stmt.orelse:
        _process_stmts(stmt.orelse, nodes, edges, body_tail, warnings)

    tail[:] = [dec_id]  # Exit from decision (NO branch)
    _label_outgoing_edge(edges, dec_id, None, 'NO')


def _process_while(stmt: ast.While, nodes, edges, tail, warnings):
    cond = ast.unparse(stmt.test) if hasattr(ast, 'unparse') else 'condition'
    dec_id = _new_id()
    nodes.append({'id': dec_id, 'type': 'decision', 'text': cond, 'source': cond})
    _connect_tails(tail, dec_id, edges)

    # Loop body
    body_tail = [dec_id]
    _process_stmts(stmt.body, nodes, edges, body_tail, warnings)
    # Back-edge
    for bt in body_tail:
        edges.append({'from': bt, 'to': dec_id, 'label': 'YES'})

    tail[:] = [dec_id]
    _label_outgoing_edge(edges, dec_id, None, 'NO')


# ---------------------------------------------------------------------------
# Edge helpers
# ---------------------------------------------------------------------------
def _connect_tails(tail_ids: List[str], target_id: str, edges: List[Dict]) -> None:
    for tid in tail_ids:
        edges.append({'from': tid, 'to': target_id, 'label': ''})


def _label_outgoing_edge(edges, from_id, to_id, label):
    """Find the most recently added edge from from_id and label it."""
    for edge in reversed(edges):
        if edge['from'] == from_id and edge.get('label', '') == '':
            edge['label'] = label
            return


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------
def _get_func_name(call: ast.Call) -> str:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return ''


def _safe_unparse(node) -> str:
    """Fallback for Python < 3.9 that lacks ast.unparse."""
    try:
        import astor
        return astor.to_source(node).strip()
    except ImportError:
        return type(node).__name__
