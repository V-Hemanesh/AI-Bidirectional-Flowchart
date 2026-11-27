"""
modules/flowchart_renderer.py

Render a flowchart graph using Graphviz.

Supported output formats: 'svg', 'png', 'both'

Node shape mapping
------------------
  start_end → ellipse   (terminator)
  process   → box       (rectangle)
  decision  → diamond
  io        → parallelogram  (via shape=parallelogram or polygon sides=4 skewed)

The SVG is returned as a string for embedding directly in HTML.
PNG is saved to the generated/ directory and its path returned.
"""

import os
import logging
import uuid
from typing import Dict, Any, Tuple, Optional

logger = logging.getLogger(__name__)

# Graphviz node styles per symbol type
NODE_STYLES = {
    'start_end': {
        'shape':     'ellipse',
        'style':     'filled',
        'fillcolor': '#6C63FF',
        'fontcolor': '#FFFFFF',
        'color':     '#4A43C8',
        'fontsize':  '12',
        'fontname':  'Arial Bold',
        'width':     '1.6',
        'height':    '0.6',
    },
    'process': {
        'shape':     'box',
        'style':     'filled,rounded',
        'fillcolor': '#1E293B',
        'fontcolor': '#E2E8F0',
        'color':     '#3B82F6',
        'fontsize':  '11',
        'fontname':  'Arial',
        'width':     '2.0',
        'height':    '0.6',
    },
    'decision': {
        'shape':     'diamond',
        'style':     'filled',
        'fillcolor': '#0F172A',
        'fontcolor': '#FCD34D',
        'color':     '#F59E0B',
        'fontsize':  '10',
        'fontname':  'Arial',
        'width':     '2.2',
        'height':    '1.0',
    },
    'io': {
        'shape':     'parallelogram',
        'style':     'filled',
        'fillcolor': '#064E3B',
        'fontcolor': '#6EE7B7',
        'color':     '#10B981',
        'fontsize':  '11',
        'fontname':  'Arial',
        'width':     '2.0',
        'height':    '0.6',
    },
}

EDGE_STYLE = {
    'color':     '#64748B',
    'fontcolor': '#94A3B8',
    'fontsize':  '10',
    'fontname':  'Arial',
    'arrowsize': '0.8',
}

GRAPH_ATTRS = """
    graph [
        bgcolor="#0F172A"
        rankdir=TB
        splines=ortho
        nodesep=0.6
        ranksep=0.8
        pad="0.5"
        fontname="Arial"
        fontcolor="#94A3B8"
        fontsize="12"
    ]
    node [
        fontname="Arial"
        fontsize="11"
    ]
    edge [
        color="#64748B"
        fontcolor="#94A3B8"
        fontsize="10"
        fontname="Arial"
        arrowsize="0.8"
    ]
"""


def render_flowchart(
    graph: Dict[str, Any],
    output_format: str = 'svg',
    output_dir: str = '.',
) -> Tuple[Optional[str], Optional[str]]:
    """
    Render a flowchart graph using Graphviz.

    Parameters
    ----------
    graph         : flowchart graph dict
    output_format : 'svg' | 'png' | 'both'
    output_dir    : directory to save output files

    Returns
    -------
    (svg_string, png_path)
    Either may be None if that format was not requested or failed.
    """
    try:
        import graphviz as gv
    except ImportError:
        raise RuntimeError(
            'Graphviz Python package is not installed. '
            'Run: pip install graphviz   AND   install the Graphviz system binaries.'
        )

    nodes = graph.get('nodes', [])
    edges = graph.get('edges', [])

    if not nodes:
        raise ValueError('Graph has no nodes to render.')

    dot = gv.Digraph(
        name='Flowchart',
        format='svg',
        graph_attr={
            'bgcolor':   '#0F172A',
            'rankdir':   'TB',
            'splines':   'ortho',
            'nodesep':   '0.6',
            'ranksep':   '0.8',
            'pad':       '0.5',
            'fontname':  'Arial',
            'fontcolor': '#94A3B8',
            'fontsize':  '12',
        },
        node_attr={
            'fontname': 'Arial',
            'fontsize': '11',
        },
        edge_attr={
            'color':     '#64748B',
            'fontcolor': '#94A3B8',
            'fontsize':  '10',
            'fontname':  'Arial',
            'arrowsize': '0.8',
        },
    )

    # Add nodes
    for node in nodes:
        nid   = node['id']
        ntype = node.get('type', 'process')
        label = _escape_label(node.get('text', nid))
        style = NODE_STYLES.get(ntype, NODE_STYLES['process']).copy()

        # Parallelogram workaround: Graphviz doesn't have a built-in
        # parallelogram shape in older versions; use polygon with skew.
        if ntype == 'io':
            dot.node(
                nid, label=label,
                shape='polygon',
                sides='4',
                skew='0.4',
                style=style['style'],
                fillcolor=style['fillcolor'],
                fontcolor=style['fontcolor'],
                color=style['color'],
                fontsize=style['fontsize'],
                fontname=style['fontname'],
                width=style['width'],
                height=style['height'],
                tooltip=node.get('source', label),
            )
        else:
            attrs = {
                'shape':     style['shape'],
                'style':     style['style'],
                'fillcolor': style['fillcolor'],
                'fontcolor': style['fontcolor'],
                'color':     style['color'],
                'fontsize':  style['fontsize'],
                'fontname':  style['fontname'],
                'width':     style.get('width', '1.5'),
                'height':    style.get('height', '0.5'),
                'tooltip':   node.get('source', label),
            }
            dot.node(nid, label=label, **attrs)

    # Add edges
    added_edges = set()
    for edge in edges:
        f = edge.get('from', '')
        t = edge.get('to', '')
        label = edge.get('label', '')
        key = (f, t, label)
        if key in added_edges or not f or not t:
            continue
        added_edges.add(key)

        edge_color = '#94A3B8'
        if label == 'YES':
            edge_color = '#10B981'
        elif label == 'NO':
            edge_color = '#EF4444'

        dot.edge(f, t, label=label, color=edge_color)

    # --- Render ---
    unique = uuid.uuid4().hex[:8]
    svg_string: Optional[str] = None
    png_path:   Optional[str] = None

    if output_format in ('svg', 'both'):
        try:
            svg_bytes  = dot.pipe(format='svg')
            svg_string = svg_bytes.decode('utf-8')
        except Exception as exc:
            logger.warning('Graphviz system binary error: %s. Using built-in SVG renderer fallback.', exc)
            svg_string = _render_fallback_svg(graph)

    if output_format in ('png', 'both'):
        try:
            dot.format = 'png'
            png_name = f'flowchart_{unique}.png'
            out_base = os.path.join(output_dir, png_name)
            dot.render(out_base, cleanup=True)
            png_path = out_base + '.png' if not os.path.exists(out_base) else out_base
            # graphviz appends the format extension to the filename
            candidate = out_base + '.png'
            if os.path.exists(candidate):
                png_path = candidate
            elif os.path.exists(out_base):
                png_path = out_base
        except Exception as exc:
            logger.error('PNG render failed: %s', exc)
            png_path = None

    return svg_string, png_path


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _escape_label(text: str) -> str:
    """Escape special characters for Graphviz labels."""
    if not text:
        return ''
    # Limit label length
    if len(text) > 60:
        text = text[:57] + '...'
    # Escape angle brackets and quotes
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    # Newline wrapping for long text
    words = text.split()
    lines = []
    current = ''
    for w in words:
        if len(current) + len(w) + 1 > 25:
            lines.append(current)
            current = w
        else:
            current = (current + ' ' + w).strip()
    if current:
        lines.append(current)
    return '\\n'.join(lines)


def _render_fallback_svg(graph: Dict[str, Any]) -> str:
    """Pure-Python standalone SVG flowchart renderer used as fallback."""
    nodes = graph.get('nodes', [])
    edges = graph.get('edges', [])

    if not nodes:
        return '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="100"><text x="10" y="50" fill="#fff">Empty flowchart</text></svg>'

    node_coords = {}
    canvas_width = 600
    row_height = 90
    canvas_height = max(300, len(nodes) * row_height + 100)
    cx = canvas_width // 2

    for idx, node in enumerate(nodes):
        cy = 60 + idx * row_height
        node_coords[node['id']] = (cx, cy)

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {canvas_width} {canvas_height}" width="100%" height="100%" style="background-color: #0F172A;">',
        '<defs>',
        '  <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '    <path d="M 0 0 L 10 5 L 0 10 z" fill="#94A3B8" />',
        '  </marker>',
        '  <marker id="arrow-yes" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '    <path d="M 0 0 L 10 5 L 0 10 z" fill="#10B981" />',
        '  </marker>',
        '  <marker id="arrow-no" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '    <path d="M 0 0 L 10 5 L 0 10 z" fill="#EF4444" />',
        '  </marker>',
        '</defs>'
    ]

    for edge in edges:
        f_id = edge.get('from') or edge.get('from_id')
        t_id = edge.get('to') or edge.get('to_id')
        lbl = edge.get('label', '')
        if f_id in node_coords and t_id in node_coords:
            x1, y1 = node_coords[f_id]
            x2, y2 = node_coords[t_id]

            color = '#94A3B8'
            marker = 'url(#arrow)'
            if lbl == 'YES':
                color = '#10B981'
                marker = 'url(#arrow-yes)'
            elif lbl == 'NO':
                color = '#EF4444'
                marker = 'url(#arrow-no)'

            if y2 <= y1:
                svg_parts.append(
                    f'<path d="M {x1} {y1} C {x1 + 140} {y1}, {x2 + 140} {y2}, {x2 + 30} {y2}" '
                    f'stroke="{color}" stroke-width="2" fill="none" marker-end="{marker}" />'
                )
            else:
                svg_parts.append(
                    f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                    f'stroke="{color}" stroke-width="2" marker-end="{marker}" />'
                )

            if lbl:
                mid_x = (x1 + x2) // 2 + 15
                mid_y = (y1 + y2) // 2
                svg_parts.append(
                    f'<text x="{mid_x}" y="{mid_y}" fill="{color}" font-family="Arial" font-size="12" font-weight="bold">{lbl}</text>'
                )

    for node in nodes:
        nid = node['id']
        ntype = node.get('type', 'process')
        text = node.get('text', nid)
        x, y = node_coords[nid]

        svg_parts.append(f'<g id="{nid}" class="node">')
        if ntype == 'start_end':
            svg_parts.append(
                f'<ellipse cx="{x}" cy="{y}" rx="70" ry="25" fill="#6C63FF" stroke="#4A43C8" stroke-width="2" />'
            )
            font_color = "#FFFFFF"
        elif ntype == 'decision':
            path_d = f"M {x} {y-30} L {x+80} {y} L {x} {y+30} L {x-80} {y} Z"
            svg_parts.append(
                f'<path d="{path_d}" fill="#0F172A" stroke="#F59E0B" stroke-width="2" />'
            )
            font_color = "#FCD34D"
        elif ntype == 'io':
            path_d = f"M {x-70} {y+22} L {x-50} {y-22} L {x+70} {y-22} L {x+50} {y+22} Z"
            svg_parts.append(
                f'<path d="{path_d}" fill="#064E3B" stroke="#10B981" stroke-width="2" />'
            )
            font_color = "#6EE7B7"
        else:
            svg_parts.append(
                f'<rect x="{x-80}" y="{y-22}" width="160" height="44" rx="8" fill="#1E293B" stroke="#3B82F6" stroke-width="2" />'
            )
            font_color = "#E2E8F0"

        escaped_text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        if len(escaped_text) > 24:
            escaped_text = escaped_text[:21] + '...'
        svg_parts.append(
            f'<text x="{x}" y="{y+4}" text-anchor="middle" fill="{font_color}" font-family="Arial" font-size="12" font-weight="bold">{escaped_text}</text>'
        )
        svg_parts.append('</g>')

    svg_parts.append('</svg>')
    return '\n'.join(svg_parts)
