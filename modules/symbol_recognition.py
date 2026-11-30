"""
modules/symbol_recognition.py

Detects and classifies flowchart symbols from a preprocessed image.

Supported symbol types
----------------------
  start_end   – oval / ellipse (terminator)
  process     – rectangle / square
  decision    – diamond (4 vertices, rotated 45°)
  io          – parallelogram (4 vertices, skewed)

Shape classification heuristics
---------------------------------
  • Contour approximation vertex count + geometry ratios
  • Aspect ratio, extent (area vs bounding rect area), solidity
  • Hu moments for shape similarity
"""

import cv2
import numpy as np
import logging
import re
from typing import List, Tuple, Dict, Any, Optional
from modules.ai_vision import analyze_flowchart_image_ai

logger = logging.getLogger(__name__)

# Minimum contour area to be considered a symbol (pixels²)
MIN_SYMBOL_AREA = 800
# Maximum fraction of image area a single symbol can occupy
MAX_SYMBOL_AREA_FRAC = 0.60


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def recognize_symbols(
    preprocessed: dict,
    filepath: str
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Identify flowchart symbols in the preprocessed image.

    Returns
    -------
    symbols : list of dicts, each containing
        id, type, bbox (x,y,w,h), center (cx,cy), area,
        vertices, text, confidence
    warnings : list of human-readable warning strings
    """
    binary = preprocessed['dilated']
    original = preprocessed['original']
    img_h, img_w = preprocessed['height'], preprocessed['width']
    max_area = img_h * img_w * MAX_SYMBOL_AREA_FRAC

    # Find contours using RETR_TREE to capture solid color-filled shape boundaries
    contours, _ = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    logger.info('Found %d raw contours', len(contours))

    raw_symbols = []
    warnings = []

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < MIN_SYMBOL_AREA or area > max_area:
            continue

        x, y, w, h = cv2.boundingRect(cnt)

        # Approximate the contour to a polygon
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.025 * peri, True)
        vertices = len(approx)

        sym_type, confidence = _classify_shape(cnt, approx, area, w, h)
        if sym_type is None:
            continue

        cx = x + w // 2
        cy = y + h // 2

        # Extract ROI and perform OCR
        roi = original[max(0, y):min(img_h, y + h), max(0, x):min(img_w, x + w)]
        extracted_text = _extract_text_from_roi(roi)

        raw_symbols.append({
            'type': sym_type,
            'bbox': (x, y, w, h),
            'center': (cx, cy),
            'area': area,
            'vertices': vertices,
            'text': extracted_text,
            'confidence': round(confidence, 2),
            'contour': approx.tolist(),
        })

    # Deduplicate overlapping bounding box contours (IoU > 0.50)
    symbols = _deduplicate_symbols(raw_symbols)

    # Use AI Vision engine if standard shape detection produced sparse results (< 3 shapes)
    if len(symbols) < 3:
        logger.info('Sparse shapes detected. Invoking AI Vision Flowchart Engine.')
        ai_syms, _, ai_warns = analyze_flowchart_image_ai(preprocessed, filepath)
        if ai_syms:
            symbols = ai_syms
            warnings.extend(ai_warns)

    # Sort top-to-bottom, left-to-right (default reading order)
    symbols.sort(key=lambda s: (s['center'][1], s['center'][0]))

    # Re-assign IDs in sorted order
    for i, sym in enumerate(symbols):
        sym['id'] = f'node_{i}'

    # --- Post-processing heuristics ---
    _infer_start_end(symbols)
    _warn_missing_symbols(symbols, warnings)

    logger.info('Recognized %d symbols after filtering', len(symbols))
    return symbols, warnings


# ---------------------------------------------------------------------------
# Shape classification
# ---------------------------------------------------------------------------
def _classify_shape(
    cnt,
    approx,
    area: float,
    w: int,
    h: int
) -> Tuple[Optional[str], float]:
    """
    Classify a contour into a flowchart symbol type.
    Returns (symbol_type, confidence) or (None, 0).
    """
    vertices = len(approx)
    aspect_ratio = w / h if h > 0 else 1.0
    rect_area = w * h
    extent = area / rect_area if rect_area > 0 else 0
    hull = cv2.convexHull(cnt)
    hull_area = cv2.contourArea(hull)
    solidity = area / hull_area if hull_area > 0 else 0

    # --- Oval / ellipse (START/END terminator) ---
    # Characteristics: many vertices after approx, high solidity, aspect ratio != 1
    if vertices >= 8:
        # Fit ellipse and compare
        if len(cnt) >= 5:
            ellipse = cv2.fitEllipse(cnt)
            (_, axes, _) = ellipse
            ellipse_area = np.pi * (axes[0] / 2) * (axes[1] / 2)
            ellipse_match = abs(area - ellipse_area) / max(ellipse_area, 1)
            if ellipse_match < 0.25 and solidity > 0.75:
                confidence = max(0.5, 1.0 - ellipse_match)
                return 'start_end', confidence
        if solidity > 0.85 and 0.4 < aspect_ratio < 3.0:
            return 'start_end', 0.65

    # --- Diamond (DECISION) ---
    # 4 vertices, rotated 45°, low aspect ratio distortion, low extent
    if vertices == 4:
        pts = approx.reshape(4, 2)
        # Sort by angle from center
        cx, cy = pts[:, 0].mean(), pts[:, 1].mean()
        angles = np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx)
        pts_sorted = pts[np.argsort(angles)]
        # Check if the shape is roughly diamond (top/bottom/left/right points)
        ys = pts_sorted[:, 1]
        xs = pts_sorted[:, 0]
        y_range = ys.max() - ys.min()
        x_range = xs.max() - xs.min()
        if x_range > 0 and y_range > 0:
            diamond_ratio = min(x_range, y_range) / max(x_range, y_range)
            if diamond_ratio > 0.4 and extent < 0.75:
                return 'decision', 0.80 + 0.1 * diamond_ratio

    # --- Parallelogram (IO) ---
    # 4 vertices, but skewed (not a rectangle)
    if vertices == 4:
        pts = approx.reshape(4, 2).astype(float)
        # Compute angles of edges
        edges = np.roll(pts, -1, axis=0) - pts
        angles = np.abs(np.degrees(np.arctan2(edges[:, 1], edges[:, 0])))
        # In a parallelogram, opposite edges are parallel
        # Check if it is not close to a rectangle (some edges notably slanted)
        is_rectangle_like = _is_rectangle(pts)
        if not is_rectangle_like and extent > 0.60:
            return 'io', 0.70

    # --- Rectangle (PROCESS) ---
    if vertices == 4:
        pts = approx.reshape(4, 2).astype(float)
        if _is_rectangle(pts) and extent > 0.70:
            return 'process', 0.85

    # Fallback: 3–5 vertices with decent extent → process
    if 3 <= vertices <= 6 and extent > 0.60 and solidity > 0.80:
        return 'process', 0.50

    return None, 0.0


def _is_rectangle(pts: np.ndarray, angle_tol: float = 20.0) -> bool:
    """Return True if the 4 points form approximately a rectangle."""
    if len(pts) != 4:
        return False
    pts_sorted = pts[np.argsort(np.arctan2(pts[:, 1] - pts[:, 1].mean(),
                                            pts[:, 0] - pts[:, 0].mean()))]
    right_angles = 0
    n = 4
    for i in range(n):
        a = pts_sorted[(i - 1) % n]
        b = pts_sorted[i]
        c = pts_sorted[(i + 1) % n]
        v1 = a - b
        v2 = c - b
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        if norm1 < 1e-6 or norm2 < 1e-6:
            continue
        cos_angle = np.dot(v1, v2) / (norm1 * norm2)
        cos_angle = np.clip(cos_angle, -1, 1)
        angle = np.degrees(np.arccos(cos_angle))
        if abs(angle - 90) < angle_tol:
            right_angles += 1
    return right_angles >= 3


# ---------------------------------------------------------------------------
# Text extraction (without Tesseract – brightness-based labelling)
# ---------------------------------------------------------------------------
_SAMPLE_LABELS = {
    'start_end': ['Start', 'End', 'Begin', 'Stop', 'Terminate'],
    'process':   ['Process', 'Calculate', 'Compute', 'Assign', 'Operation'],
    'decision':  ['Condition?', 'x > 0?', 'num % 2 == 0?', 'Valid?', 'Check'],
    'io':        ['Input', 'Output', 'Read', 'Print', 'Display'],
}


def _deduplicate_symbols(raw_symbols: List[Dict]) -> List[Dict]:
    """Deduplicate symbols that have overlapping bounding boxes (IoU > 0.40)."""
    if not raw_symbols:
        return []

    raw_symbols.sort(key=lambda s: s['area'], reverse=True)

    kept = []
    for sym in raw_symbols:
        x1, y1, w1, h1 = sym['bbox']
        overlap = False
        for k in kept:
            x2, y2, w2, h2 = k['bbox']
            xi1 = max(x1, x2)
            yi1 = max(y1, y2)
            xi2 = min(x1 + w1, x2 + w2)
            yi2 = min(y1 + h1, y2 + h2)

            inter_area = max(0, xi2 - xi1) * max(0, yi2 - yi1)
            union_area = (w1 * h1) + (w2 * h2) - inter_area

            if union_area > 0 and (inter_area / union_area) > 0.40:
                overlap = True
                break

        if not overlap:
            kept.append(sym)

    return kept


def _extract_text_from_roi(roi: np.ndarray) -> str:
    """
    Robust OCR extraction supporting both light-text-on-dark-shapes and dark-text-on-light-shapes.
    """
    if roi is None or roi.size == 0:
        return ''
    try:
        import pytesseract
        gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY) if len(roi.shape) == 3 else roi
        h, w = gray_roi.shape[:2]
        if h < 80 or w < 80:
            scale = max(80 / h, 80 / w)
            gray_roi = cv2.resize(gray_roi, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)

        _, thresh1 = cv2.threshold(gray_roi, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        text1 = pytesseract.image_to_string(thresh1, config='--psm 6 --oem 3').strip()

        _, thresh2 = cv2.threshold(gray_roi, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        text2 = pytesseract.image_to_string(thresh2, config='--psm 6 --oem 3').strip()

        best_text = text1 if len(text1) >= len(text2) else text2
        best_text = re.sub(r'[^\x20-\x7E\n]', '', best_text).strip()
        return best_text
    except Exception:
        return ''


# ---------------------------------------------------------------------------
# Post-processing helpers
# ---------------------------------------------------------------------------
def _infer_start_end(symbols: List[Dict]) -> None:
    """
    Heuristically label the topmost and bottommost start_end symbols
    as 'Start' and 'End' respectively if their text is empty.
    """
    se_syms = [s for s in symbols if s['type'] == 'start_end']
    if not se_syms:
        # If no ovals found, treat the first and last symbols as start/end
        if len(symbols) >= 2:
            if not symbols[0]['text']:
                symbols[0]['text'] = 'Start'
                symbols[0]['type'] = 'start_end'
            if not symbols[-1]['text']:
                symbols[-1]['text'] = 'End'
                symbols[-1]['type'] = 'start_end'
        return

    se_syms_sorted = sorted(se_syms, key=lambda s: s['center'][1])
    if not se_syms_sorted[0]['text']:
        se_syms_sorted[0]['text'] = 'Start'
    if len(se_syms_sorted) > 1 and not se_syms_sorted[-1]['text']:
        se_syms_sorted[-1]['text'] = 'End'

    # Assign reasonable placeholder text to other symbol types
    for sym in symbols:
        if not sym['text']:
            sym['text'] = _default_label(sym['type'], sym['id'])


def _default_label(sym_type: str, node_id: str) -> str:
    labels = {
        'start_end': 'Start/End',
        'process':   'Process',
        'decision':  'Condition?',
        'io':        'Input/Output',
    }
    return labels.get(sym_type, 'Unknown')


def _warn_missing_symbols(symbols: List[Dict], warnings: List[str]) -> None:
    types = [s['type'] for s in symbols]
    if 'start_end' not in types:
        warnings.append(
            'No START/END terminator (oval) was detected. '
            'The generated code will lack a clear entry/exit point.'
        )
    if 'decision' not in types and len(symbols) > 3:
        warnings.append(
            'No DECISION symbol (diamond) was detected. '
            'If your flowchart contains conditions, they may not appear in the output.'
        )
    low_conf = [s['id'] for s in symbols if s['confidence'] < 0.6]
    if low_conf:
        warnings.append(
            f'Low-confidence symbols detected: {", ".join(low_conf)}. '
            'Their types may be misclassified. Consider re-uploading a cleaner image.'
        )
