"""
modules/connector_detection.py

Detect directed connections (arrows) between recognised flowchart symbols.

Strategy
--------
1. Erode away the symbol blobs from the binary image, leaving only
   lines / arrows.
2. Use Probabilistic Hough Transform to find line segments.
3. For each line segment, test which two symbols its endpoints are
   closest to → that is an edge from symbol A to symbol B.
4. Direction is estimated from the endpoint that is *further* from any
   symbol centroid (arrowhead end points away from origin symbol).
5. For decision nodes, label outgoing edges YES/NO based on spatial
   position (e.g. downward → YES, sideways → NO).
"""

import cv2
import numpy as np
import logging
from typing import List, Dict, Any, Tuple, Optional

logger = logging.getLogger(__name__)

# Hough transform parameters
HOUGH_RHO         = 1
HOUGH_THETA       = np.pi / 180
HOUGH_THRESHOLD   = 30
HOUGH_MIN_LINE_LEN = 25
HOUGH_MAX_LINE_GAP = 20

# How close (pixels) an endpoint must be to a symbol to count as connected
CONNECTION_RADIUS_FRAC = 0.35   # fraction of symbol diagonal


def detect_connectors(
    preprocessed: dict,
    symbols: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Detect directed edges between symbols.

    Returns
    -------
    List of connector dicts, each with:
        from_id  – source symbol id (or None)
        to_id    – target symbol id (or None)
        label    – 'YES' / 'NO' / '' for decision branches
        line     – ((x1,y1),(x2,y2)) pixel coordinates
    """
    if not symbols:
        return []

    binary   = preprocessed['binary']
    img_h    = preprocessed['height']
    img_w    = preprocessed['width']

    # Build a mask of symbol bounding boxes and erode them from the binary
    symbol_mask = _build_symbol_mask(binary.shape, symbols)
    lines_only  = cv2.bitwise_and(binary, cv2.bitwise_not(symbol_mask))

    # Probabilistic Hough on the line image
    hough_lines = cv2.HoughLinesP(
        lines_only,
        HOUGH_RHO, HOUGH_THETA,
        HOUGH_THRESHOLD,
        minLineLength=HOUGH_MIN_LINE_LEN,
        maxLineGap=HOUGH_MAX_LINE_GAP,
    )

    connectors: List[Dict[str, Any]] = []

    if hough_lines is None:
        logger.warning('No connector lines found via Hough transform – falling back to proximity-based linking')
        return _proximity_fallback(symbols)

    for line in hough_lines:
        pts = np.asarray(line).ravel()
        if len(pts) < 4:
            continue
        x1, y1, x2, y2 = map(int, pts[:4])
        p1, p2 = (x1, y1), (x2, y2)

        src_id, dst_id = _assign_endpoints(p1, p2, symbols)
        if src_id is None or dst_id is None or src_id == dst_id:
            continue

        # Avoid duplicate connectors
        if any(c['from_id'] == src_id and c['to_id'] == dst_id for c in connectors):
            continue

        label = _branch_label(src_id, dst_id, symbols, (x1, y1, x2, y2))

        connectors.append({
            'from_id': src_id,
            'to_id':   dst_id,
            'label':   label,
            'line':    (p1, p2),
        })

    logger.info('Detected %d connectors from Hough lines', len(connectors))

    # If we got very few connectors, supplement with proximity fallback
    if len(connectors) < len(symbols) - 1:
        fallback = _proximity_fallback(symbols, existing=connectors)
        connectors.extend(fallback)
        logger.info('Added %d proximity-based connectors', len(fallback))

    return connectors


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _build_symbol_mask(shape: Tuple[int, int], symbols: List[Dict]) -> np.ndarray:
    """Create a binary mask covering all symbol bounding boxes."""
    mask = np.zeros(shape, dtype=np.uint8)
    for sym in symbols:
        x, y, w, h = sym['bbox']
        pad = 5
        x1 = max(0, x - pad)
        y1 = max(0, y - pad)
        x2 = min(shape[1], x + w + pad)
        y2 = min(shape[0], y + h + pad)
        mask[y1:y2, x1:x2] = 255
    return mask


def _assign_endpoints(
    p1: Tuple[int, int],
    p2: Tuple[int, int],
    symbols: List[Dict]
) -> Tuple[Optional[str], Optional[str]]:
    """
    Assign the two line endpoints to source and destination symbols.

    The endpoint closest to a symbol's center is considered the connection
    point. The direction of the line determines which is source and which
    is destination.
    """
    def nearest_symbol(pt):
        best_id, best_dist = None, float('inf')
        px, py = pt
        for sym in symbols:
            x, y, w, h = sym['bbox']
            cx, cy = sym['center']
            # Use bounding box proximity (not just center)
            radius = CONNECTION_RADIUS_FRAC * np.sqrt(w * w + h * h)
            dist = np.hypot(px - cx, py - cy)
            if dist < radius and dist < best_dist:
                best_dist = dist
                best_id   = sym['id']
        return best_id

    id1 = nearest_symbol(p1)
    id2 = nearest_symbol(p2)

    if id1 is None or id2 is None:
        return None, None

    # Direction: p1→p2.  Map to symbols by topological order
    # (from = symbol with smaller y centroid generally = higher up = source)
    sym1 = next(s for s in symbols if s['id'] == id1)
    sym2 = next(s for s in symbols if s['id'] == id2)

    if sym1['center'][1] <= sym2['center'][1]:
        return id1, id2
    else:
        return id2, id1


def _branch_label(
    src_id: str,
    dst_id: str,
    symbols: List[Dict],
    line_coords: Tuple[int, int, int, int],
) -> str:
    """
    If the source is a DECISION node, label the branch YES or NO.
    Convention:
      • The branch going downward (larger y) is YES (true branch).
      • The branch going sideways (similar y) is NO (false branch).
    """
    src = next((s for s in symbols if s['id'] == src_id), None)
    dst = next((s for s in symbols if s['id'] == dst_id), None)
    if src is None or dst is None or src['type'] != 'decision':
        return ''

    dy = dst['center'][1] - src['center'][1]
    dx = abs(dst['center'][0] - src['center'][0])

    # Downward → YES; horizontal → NO
    if dy > 0 and dy > dx:
        return 'YES'
    return 'NO'


def _proximity_fallback(
    symbols: List[Dict],
    existing: Optional[List[Dict]] = None
) -> List[Dict]:
    """
    When Hough line detection fails, link symbols by proximity in top-to-bottom
    reading order. This is a last-resort heuristic.
    """
    existing = existing or []
    existing_pairs = {(c['from_id'], c['to_id']) for c in existing}

    result: List[Dict] = []
    sorted_syms = sorted(symbols, key=lambda s: (s['center'][1], s['center'][0]))

    for i in range(len(sorted_syms) - 1):
        src = sorted_syms[i]
        dst = sorted_syms[i + 1]
        if (src['id'], dst['id']) not in existing_pairs:
            label = _branch_label(src['id'], dst['id'], symbols, (0, 0, 0, 0))
            result.append({
                'from_id': src['id'],
                'to_id':   dst['id'],
                'label':   label,
                'line':    (src['center'], dst['center']),
            })
    return result
