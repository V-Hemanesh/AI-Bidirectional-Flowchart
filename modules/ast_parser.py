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

Edge label rules
----------------
  Decision → YES branch   : 'YES'   (green)
  Decision → NO exit      : 'NO'    (red)
  Loop back-edge          : ''      (default grey)
  All other edges         : ''
"""

import ast
import logging
from typing import Dict, Any, List, Optional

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

    if not code.strip():
        # Empty code — return minimal Start→End graph
        s_id = _new_id()
        e_id = _new_id()
        return {
            'valid': True,
            'error': None,
            'graph': {
                'nodes': [
                    {'id': s_id, 'type': 'start_end', 'text': 'Start', 'source': ''},
                    {'id': e_id, 'type': 'start_end', 'text': 'End',   'source': ''},
                ],
                'edges': [{'from': s_id, 'to': e_id, 'label': ''}],
                'start_node': s_id,
                'end_nodes': [e_id],
            },
            'warnings': [],
        }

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
    nodes.append({'id': start_id, 'type': 'start_end', 'text': 'Start', 'source': ''})

    # Traverse the module body
    tail = [start_id]
    _process_stmts(tree.body, nodes, edges, tail, warnings)

    # Connect remaining tails to END
    end_id = _new_id()
    nodes.append({'id': end_id, 'type': 'start_end', 'text': 'End', 'source': ''})
    for tid in tail:
        edges.append({'from': tid, 'to': end_id, 'label': ''})

    # Post-process: label unlabeled outgoing edges from decision nodes as 'NO'
    _post_label_no_edges(nodes, edges)

    graph = {
        'nodes':      nodes,
        'edges':      edges,
        'start_node': start_id,
        'end_nodes':  [end_id],
    }

    return {
        'valid':    True,
        'error':    None,
        'graph':    graph,
        'warnings': warnings,
    }


# ---------------------------------------------------------------------------
# Post-processing: label decision exits
# ---------------------------------------------------------------------------
def _post_label_no_edges(nodes: List[Dict], edges: List[Dict]) -> None:
    """
    After the full graph is built, any unlabeled outgoing edge from a
    decision node that also has a YES edge should be labeled 'NO'.
    This handles implicit NO exits (if-without-else, loop exits).
    """
    decision_ids = {n['id'] for n in nodes if n['type'] == 'decision'}

    for dec_id in decision_ids:
        outgoing = [e for e in edges if e['from'] == dec_id]
        yes_edges      = [e for e in outgoing if e.get('label') == 'YES']
        unlabeled_fwd  = [e for e in outgoing if e.get('label', '') == '']

        # Only label if we have at least one YES edge and an unlabeled exit
        if yes_edges and unlabeled_fwd:
            # Label only the FIRST unlabeled forward edge as NO
            # (further unlabeled edges remain empty — they are merge-point connectors)
            unlabeled_fwd[0]['label'] = 'NO'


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
        full_text = _unparse(stmt)
        # Check if assignment involves input()
        if 'input(' in full_text:
            target_text = _unparse(stmt.targets[0]) if hasattr(stmt, 'targets') and stmt.targets else 'x'
            text = f'Input {target_text}'
            ntype = 'io'
        else:
            text = full_text
            ntype = 'process'

        nid = _new_id()
        nodes.append({'id': nid, 'type': ntype, 'text': text, 'source': full_text})
        _connect_tails(tail, nid, edges)
        tail[:] = [nid]
        return

    # ---- Expr statement (function calls) ----
    if isinstance(stmt, ast.Expr):
        if isinstance(stmt.value, ast.Call):
            call = stmt.value
            func_name = _get_func_name(call)
            full_text = _unparse(stmt)

            if func_name == 'print':
                args_text = ", ".join(_unparse(a) for a in call.args) if call.args else 'Output'
                text = f'Print {args_text}'
                nid = _new_id()
                nodes.append({'id': nid, 'type': 'io', 'text': text, 'source': full_text})
                _connect_tails(tail, nid, edges)
                tail[:] = [nid]
            elif func_name == 'input':
                args_text = ", ".join(_unparse(a) for a in call.args) if call.args else ''
                text = f'Input {args_text}' if args_text else 'Input x'
                nid = _new_id()
                nodes.append({'id': nid, 'type': 'io', 'text': text, 'source': full_text})
                _connect_tails(tail, nid, edges)
                tail[:] = [nid]
            else:
                nid = _new_id()
                nodes.append({'id': nid, 'type': 'process', 'text': full_text, 'source': full_text})
                _connect_tails(tail, nid, edges)
                tail[:] = [nid]
        return

    # ---- If statement ----
    if isinstance(stmt, ast.If):
        # Skip if __name__ == '__main__': boilerplate wrapper
        if '__name__' in _unparse(stmt.test):
            return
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

    # ---- Function definition (unwrap main / entrypoint functions) ----
    if isinstance(stmt, ast.FunctionDef):
        if stmt.name in ('main', 'run', 'app', 'execute'):
            # Directly process inner function statements without creating wrapper node
            _process_stmts(stmt.body, nodes, edges, tail, warnings)
            return
        else:
            func_text = f'def {stmt.name}(...)'
            nid = _new_id()
            nodes.append({'id': nid, 'type': 'process', 'text': func_text, 'source': func_text})
            _connect_tails(tail, nid, edges)
            func_tail = [nid]
            _process_stmts(stmt.body, nodes, edges, func_tail, warnings)
            tail[:] = func_tail
            return

    # ---- Return ----
    if isinstance(stmt, ast.Return):
        text = _unparse(stmt)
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
        text = _unparse(stmt)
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
def _process_if(stmt: ast.If, nodes: List[Dict], edges: List[Dict],
                tail: List[str], warnings: List[str]) -> None:
    """
    Build the sub-graph for an if / elif / else statement.

    Graph structure:
      [previous] → [decision: condition?]
                       YES → [if-body stmts] ─┐
                       NO  → [else-body stmts]─┤
                                               ↓
                                          [next stmt]

    When there is no else clause the decision node itself stays in the
    merge tail so its implicit NO exit connects to the next statement
    (and _post_label_no_edges will label it 'NO').
    """
    cond = _format_cond(_unparse(stmt.test))
    dec_id = _new_id()
    nodes.append({'id': dec_id, 'type': 'decision', 'text': cond, 'source': cond})
    _connect_tails(tail, dec_id, edges)

    # ── YES branch ──────────────────────────────────────────────
    edge_count_before_yes = len(edges)
    yes_tail = [dec_id]
    _process_stmts(stmt.body, nodes, edges, yes_tail, warnings)

    # Label the FIRST edge added from dec_id as YES
    for edge in edges[edge_count_before_yes:]:
        if edge['from'] == dec_id and edge.get('label', '') == '':
            edge['label'] = 'YES'
            break

    # ── NO / else branch ────────────────────────────────────────
    if stmt.orelse:
        edge_count_before_no = len(edges)
        no_tail = [dec_id]
        _process_stmts(stmt.orelse, nodes, edges, no_tail, warnings)

        # Label the FIRST edge added from dec_id in this batch as NO
        for edge in edges[edge_count_before_no:]:
            if edge['from'] == dec_id and edge.get('label', '') == '':
                edge['label'] = 'NO'
                break

        # Merge tails: last nodes of both branches (excluding dec_id itself)
        merge = []
        for nid in yes_tail + no_tail:
            if nid not in merge:
                merge.append(nid)
        tail[:] = merge
    else:
        # No else — keep dec_id in tail so next statement gets a NO exit
        # _post_label_no_edges will label that edge 'NO' at the end
        merge = []
        for nid in yes_tail + [dec_id]:
            if nid not in merge:
                merge.append(nid)
        tail[:] = merge


def _process_for(stmt: ast.For, nodes: List[Dict], edges: List[Dict],
                 tail: List[str], warnings: List[str]) -> None:
    """
    Build the sub-graph for a for loop.

    Graph structure:
      [previous] → [decision: target in iter?]
                       YES → [loop body] ──→ (back to decision)
                       NO  → [next stmt]
    """
    iter_text = (
        f'for {_unparse(stmt.target)} in {_unparse(stmt.iter)}'
        if hasattr(ast, 'unparse')
        else 'for loop'
    )
    cond = (
        f'{_unparse(stmt.target)} in {_unparse(stmt.iter)}'
        if hasattr(ast, 'unparse')
        else 'for item in iterable'
    )
    dec_id = _new_id()
    nodes.append({'id': dec_id, 'type': 'decision', 'text': cond, 'source': iter_text})
    _connect_tails(tail, dec_id, edges)

    # ── Loop body (YES branch) ───────────────────────────────────
    edge_count_before = len(edges)
    body_tail = [dec_id]
    _process_stmts(stmt.body, nodes, edges, body_tail, warnings)

    # Label the first edge from dec_id into the body as YES
    for edge in edges[edge_count_before:]:
        if edge['from'] == dec_id and edge.get('label', '') == '':
            edge['label'] = 'YES'
            break

    # Back-edges: last body nodes → decision (loop back, unlabeled)
    for bt in body_tail:
        if bt != dec_id:
            edges.append({'from': bt, 'to': dec_id, 'label': ''})

    # Handle for-else clause (rare)
    if stmt.orelse:
        orelse_tail = [dec_id]
        _process_stmts(stmt.orelse, nodes, edges, orelse_tail, warnings)
        tail[:] = orelse_tail
    else:
        # dec_id stays in tail; _post_label_no_edges will add 'NO' on next connect
        tail[:] = [dec_id]


def _process_while(stmt: ast.While, nodes: List[Dict], edges: List[Dict],
                   tail: List[str], warnings: List[str]) -> None:
    """
    Build the sub-graph for a while loop.
    """
    cond = _format_cond(_unparse(stmt.test))
    dec_id = _new_id()
    nodes.append({'id': dec_id, 'type': 'decision', 'text': cond, 'source': cond})
    _connect_tails(tail, dec_id, edges)

    # ── Loop body (YES branch) ───────────────────────────────────
    edge_count_before = len(edges)
    body_tail = [dec_id]
    _process_stmts(stmt.body, nodes, edges, body_tail, warnings)

    # Label the first edge from dec_id into the body as YES
    for edge in edges[edge_count_before:]:
        if edge['from'] == dec_id and edge.get('label', '') == '':
            edge['label'] = 'YES'
            break

    # Back-edges: last body nodes → decision (loop back, unlabeled)
    for bt in body_tail:
        if bt != dec_id:
            edges.append({'from': bt, 'to': dec_id, 'label': ''})

    # Handle while-else clause (rare)
    if stmt.orelse:
        orelse_tail = [dec_id]
        _process_stmts(stmt.orelse, nodes, edges, orelse_tail, warnings)
        tail[:] = orelse_tail
    else:
        # dec_id stays in tail; _post_label_no_edges will add 'NO' on next connect
        tail[:] = [dec_id]


# ---------------------------------------------------------------------------
# Edge helpers
# ---------------------------------------------------------------------------
def _connect_tails(tail_ids: List[str], target_id: str, edges: List[Dict]) -> None:
    """Add an unlabeled edge from every tail node to target_id."""
    for tid in tail_ids:
        # Avoid duplicate edges (can happen on degenerate graphs)
        already = any(e['from'] == tid and e['to'] == target_id for e in edges)
        if not already:
            edges.append({'from': tid, 'to': target_id, 'label': ''})


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------
def _unparse(node) -> str:
    """Safe wrapper around ast.unparse (Python 3.9+) with fallback."""
    if hasattr(ast, 'unparse'):
        try:
            return ast.unparse(node)
        except Exception:
            pass
    # Fallback: try astor, else use node type name
    try:
        import astor  # type: ignore
        return astor.to_source(node).strip()
    except Exception:
        return type(node).__name__


def _get_func_name(call: ast.Call) -> str:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return ''


def _format_cond(cond: str) -> str:
    c = cond.strip().rstrip('?')
    if not c.lower().startswith(('is ', 'if ', 'check ')):
        return f'is {c}?'
    return f'{c}?' if not c.endswith('?') else c
