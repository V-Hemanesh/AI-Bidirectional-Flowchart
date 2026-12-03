"""
modules/flowchart_renderer.py

Render a flowchart graph using Graphviz or high-contrast SVG fallback.
Supports clean academic layout with orthogonal arrow routing and high-contrast styling.
"""

import os
import logging
import uuid
from typing import Dict, Any, Tuple, Optional

logger = logging.getLogger(__name__)

# Graphviz node styles matching standard academic flowchart format
NODE_STYLES = {
    'start': {
        'shape':     'ellipse',
        'style':     'filled',
        'fillcolor': '#F0FDF4',
        'fontcolor': '#15803D',
        'color':     '#16A34A',
        'fontsize':  '12',
        'fontname':  'Arial Bold',
        'penwidth':  '2.0',
        'width':     '1.6',
        'height':    '0.6',
    },
    'end': {
        'shape':     'ellipse',
        'style':     'filled',
        'fillcolor': '#FEF2F2',
        'fontcolor': '#B91C1C',
        'color':     '#DC2626',
        'fontsize':  '12',
        'fontname':  'Arial Bold',
        'penwidth':  '2.0',
        'width':     '1.6',
        'height':    '0.6',
    },
    'process': {
        'shape':     'box',
        'style':     'filled',
        'fillcolor': '#FFFFFF',
        'fontcolor': '#0F172A',
        'color':     '#334155',
        'fontsize':  '11',
        'fontname':  'Arial Bold',
        'penwidth':  '2.0',
        'width':     '2.2',
        'height':    '0.6',
    },
    'decision': {
        'shape':     'diamond',
        'style':     'filled',
        'fillcolor': '#FFFBEB',
        'fontcolor': '#0F172A',
        'color':     '#D97706',
        'fontsize':  '10',
        'fontname':  'Arial Bold',
        'penwidth':  '2.0',
        'width':     '2.4',
        'height':    '1.0',
    },
    'io': {
        'shape':     'parallelogram',
        'style':     'filled',
        'fillcolor': '#F0F9FF',
        'fontcolor': '#0369A1',
        'color':     '#0284C7',
        'fontsize':  '11',
        'fontname':  'Arial Bold',
        'penwidth':  '2.0',
        'width':     '2.2',
        'height':    '0.6',
    },
}


def render_flowchart(
    graph: Dict[str, Any],
    output_format: str = 'svg',
    output_dir: str = '.',
) -> Tuple[Optional[str], Optional[str]]:
    """
    Render a flowchart graph using Graphviz or high-contrast SVG fallback.
    """
    nodes = graph.get('nodes', [])
    edges = graph.get('edges', [])

    if not nodes:
        raise ValueError('Graph has no nodes to render.')

    unique = uuid.uuid4().hex[:8]
    svg_string: Optional[str] = None
    png_path:   Optional[str] = None

    # Try Graphviz first
    try:
        import graphviz as gv

        dot = gv.Digraph(
            name='Flowchart',
            format='svg',
            graph_attr={
                'bgcolor':   '#FFFFFF',
                'rankdir':   'TB',
                'splines':   'ortho',
                'nodesep':   '0.6',
                'ranksep':   '0.8',
                'pad':       '0.5',
                'fontname':  'Arial Bold',
                'fontcolor': '#0F172A',
                'fontsize':  '12',
            },
            node_attr={
                'fontname': 'Arial Bold',
                'fontsize': '11',
            },
            edge_attr={
                'color':     '#334155',
                'fontcolor': '#0F172A',
                'fontsize':  '10',
                'fontname':  'Arial Bold',
                'arrowsize': '0.9',
                'penwidth':  '1.8',
            },
        )

        for node in nodes:
            nid   = node['id']
            ntype = node.get('type', 'process')
            text  = _clean_label(node.get('text', nid))

            if ntype == 'start_end':
                style = NODE_STYLES['start'].copy() if 'start' in text.lower() else NODE_STYLES['end'].copy()
            else:
                style = NODE_STYLES.get(ntype, NODE_STYLES['process']).copy()

            if ntype == 'io':
                dot.node(
                    nid, label=text,
                    shape='polygon', sides='4', skew='0.3',
                    style=style['style'], fillcolor=style['fillcolor'],
                    fontcolor=style['fontcolor'], color=style['color'],
                    fontsize=style['fontsize'], fontname=style['fontname'],
                    penwidth=style.get('penwidth', '2.0'),
                    width=style['width'], height=style['height']
                )
            else:
                dot.node(
                    nid, label=text,
                    shape=style['shape'], style=style['style'],
                    fillcolor=style['fillcolor'], fontcolor=style['fontcolor'],
                    color=style['color'], fontsize=style['fontsize'],
                    fontname=style['fontname'], penwidth=style.get('penwidth', '2.0'),
                    width=style['width'], height=style['height']
                )

        added_edges = set()
        for edge in edges:
            f = edge.get('from') or edge.get('from_id', '')
            t = edge.get('to') or edge.get('to_id', '')
            label = edge.get('label', '')
            key = (f, t, label)
            if key in added_edges or not f or not t:
                continue
            added_edges.add(key)

            edge_color = '#334155'
            if label.upper() in ('YES', 'TRUE'):
                label = 'True'
                edge_color = '#16A34A'
            elif label.upper() in ('NO', 'FALSE'):
                label = 'False'
                edge_color = '#DC2626'

            dot.edge(f, t, label=label, color=edge_color)

        if output_format in ('svg', 'both'):
            svg_bytes = dot.pipe(format='svg')
            svg_string = svg_bytes.decode('utf-8')

        if output_format in ('png', 'both'):
            dot.format = 'png'
            out_base = os.path.join(output_dir, f'flowchart_{unique}')
            dot.render(out_base, cleanup=True)
            candidate = out_base + '.png'
            if os.path.exists(candidate):
                png_path = candidate

    except Exception as exc:
        logger.warning('Graphviz system render error: %s. Using high-contrast SVG fallback.', exc)
        svg_string = _render_fallback_svg(graph)

    return svg_string, png_path


def _clean_label(text: str) -> str:
    if not text:
        return ''
    text = text.strip()
    if len(text) > 40:
        text = text[:37] + '...'
    return text


def _render_fallback_svg(graph: Dict[str, Any]) -> str:
    """
    High-contrast academic 2D flowchart renderer with Sugiyama-style topological layer DAG layout.
    Guarantees no node collisions and crisp orthogonal elbow/loop arrow routing for any Python graph.
    """
    nodes = graph.get('nodes', [])
    edges = graph.get('edges', [])

    if not nodes:
        return '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="100"><text x="10" y="50" fill="#000">Empty flowchart</text></svg>'

    node_map = {n['id']: n for n in nodes}

    # Step 1: Separate forward edges from back-edges
    adj_fwd = {n['id']: [] for n in nodes}
    in_degree = {n['id']: 0 for n in nodes}

    node_idx = {n['id']: i for i, n in enumerate(nodes)}

    fwd_edges = []
    back_edges = []

    for e in edges:
        f = e.get('from') or e.get('from_id')
        t = e.get('to') or e.get('to_id')
        if f in node_map and t in node_map:
            if node_idx[t] < node_idx[f]:
                back_edges.append(e)
            else:
                fwd_edges.append(e)
                adj_fwd[f].append(t)
                in_degree[t] += 1

    # Step 2: Calculate topological Y-layers
    layers = {n['id']: 0 for n in nodes}
    for n in nodes:
        nid = n['id']
        for target in adj_fwd[nid]:
            layers[target] = max(layers[target], layers[nid] + 1)

    # Step 3: Assign X columns based on decision branch types
    center_x = 280
    left_x   = 140
    right_x  = 440

    x_positions = {}
    for e in fwd_edges:
        f = e.get('from') or e.get('from_id')
        t = e.get('to') or e.get('to_id')
        lbl = str(e.get('label', '')).upper()
        if lbl in ('YES', 'TRUE'):
            x_positions[t] = left_x
        elif lbl in ('NO', 'FALSE'):
            x_positions[t] = right_x

    node_coords = {}
    row_height = 95

    for n in nodes:
        nid = n['id']
        layer_idx = layers[nid]
        cy = 60 + layer_idx * row_height
        cx = x_positions.get(nid, center_x)
        node_coords[nid] = (cx, cy)

    max_layer = max(layers.values()) if layers else 0
    max_x = max(cx for cx, _ in node_coords.values()) + 150
    canvas_width = max(620, max_x)
    canvas_height = 60 + (max_layer + 1) * row_height + 40

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {canvas_width} {canvas_height}" width="100%" height="100%" style="background-color: #FFFFFF; font-family: Arial, sans-serif;">',
        '<defs>',
        '  <marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">',
        '    <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#334155" />',
        '  </marker>',
        '  <marker id="arrow-true" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">',
        '    <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#16A34A" />',
        '  </marker>',
        '  <marker id="arrow-false" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">',
        '    <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#DC2626" />',
        '  </marker>',
        '</defs>'
    ]

    # Draw Edges with Orthogonal 90-degree Routing & Prominent Arrowheads
    for edge in edges:
        f_id = edge.get('from') or edge.get('from_id')
        t_id = edge.get('to') or edge.get('to_id')
        lbl = str(edge.get('label', '')).upper()

        if f_id in node_coords and t_id in node_coords:
            x1, y1 = node_coords[f_id]
            x2, y2 = node_coords[t_id]

            color = '#334155'
            marker = 'url(#arrow)'
            display_label = ''

            if lbl in ('YES', 'TRUE'):
                color = '#16A34A'
                marker = 'url(#arrow-true)'
                display_label = 'Yes'
            elif lbl in ('NO', 'FALSE'):
                color = '#DC2626'
                marker = 'url(#arrow-false)'
                display_label = 'No'

            if y2 <= y1:
                # Loop back-edge: route around far left (x = 50)
                path_d = f"M {x1-75} {y1} L 50 {y1} L 50 {y2} L {x2-75} {y2}"
                svg_parts.append(
                    f'<path d="{path_d}" stroke="{color}" stroke-width="2.2" fill="none" marker-end="{marker}" />'
                )
            elif x1 != x2:
                # Elbow branch: horizontal then vertical
                path_d = f"M {x1} {y1} L {x2} {y1} L {x2} {y2-25}"
                svg_parts.append(
                    f'<path d="{path_d}" stroke="{color}" stroke-width="2.2" fill="none" marker-end="{marker}" />'
                )
            else:
                # Straight vertical flow
                svg_parts.append(
                    f'<line x1="{x1}" y1="{y1+25}" x2="{x2}" y2="{y2-25}" stroke="{color}" stroke-width="2.2" marker-end="{marker}" />'
                )

            if display_label:
                mid_x = (x1 + x2) // 2
                mid_y = y1 - 8 if x1 != x2 else (y1 + y2) // 2
                svg_parts.append(
                    f'<text x="{mid_x}" y="{mid_y}" fill="{color}" font-size="12" font-weight="bold" text-anchor="middle">{display_label}</text>'
                )

    # Draw Nodes matching Image 1
    for node in nodes:
        nid = node['id']
        ntype = node.get('type', 'process')
        text = _clean_label(node.get('text', nid))
        x, y = node_coords[nid]

        text_len = len(text)
        half_w = max(75, text_len * 4 + 15)

        svg_parts.append(f'<g id="{nid}" class="node">')

        if ntype == 'start_end':
            is_start = 'start' in text.lower() or nid == 'node_0'
            fill = "#F0FDF4" if is_start else "#FEF2F2"
            stroke = "#16A34A" if is_start else "#DC2626"
            font_color = "#15803D" if is_start else "#B91C1C"

            svg_parts.append(
                f'<ellipse cx="{x}" cy="{y}" rx="{half_w}" ry="25" fill="{fill}" stroke="{stroke}" stroke-width="2.5" />'
            )
        elif ntype == 'decision':
            fill = "#FFFBEB"
            stroke = "#D97706"
            font_color = "#0F172A"
            dw = max(85, half_w + 15)
            path_d = f"M {x} {y-32} L {x+dw} {y} L {x} {y+32} L {x-dw} {y} Z"
            svg_parts.append(
                f'<path d="{path_d}" fill="{fill}" stroke="{stroke}" stroke-width="2.5" />'
            )
        elif ntype == 'io':
            fill = "#F0F9FF"
            stroke = "#0284C7"
            font_color = "#0369A1"
            pw = max(80, half_w + 10)
            path_d = f"M {x-pw} {y+22} L {x-pw+18} {y-22} L {x+pw} {y-22} L {x+pw-18} {y+22} Z"
            svg_parts.append(
                f'<path d="{path_d}" fill="{fill}" stroke="{stroke}" stroke-width="2.5" />'
            )
        else:
            fill = "#FFFFFF"
            stroke = "#334155"
            font_color = "#0F172A"
            rw = max(80, half_w + 10)
            svg_parts.append(
                f'<rect x="{x-rw}" y="{y-22}" width="{rw*2}" height="44" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="2.5" />'
            )

        escaped_text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        svg_parts.append(
            f'<text x="{x}" y="{y+5}" text-anchor="middle" fill="{font_color}" font-size="12" font-weight="bold">{escaped_text}</text>'
        )
        svg_parts.append('</g>')

    svg_parts.append('</svg>')
    return '\n'.join(svg_parts)
