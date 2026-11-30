"""
modules/image_preprocessing.py

OpenCV-based image preprocessing pipeline.
Converts an uploaded flowchart image into a cleaned, thresholded binary
representation ready for shape detection.
"""

import cv2
import numpy as np
import logging

logger = logging.getLogger(__name__)


def preprocess_image(filepath: str) -> dict:
    """
    Full preprocessing pipeline.

    Steps
    -----
    1. Read image
    2. Convert to grayscale
    3. Gaussian blur for noise reduction
    4. Adaptive + Otsu thresholding
    5. Morphological closing to connect broken lines
    6. Canny edge detection
    7. Dilation for robust contour detection

    Returns
    -------
    dict with keys:
        original        – original BGR image (numpy array)
        gray            – grayscale image
        blurred         – blur-denoised image
        binary          – binary (thresholded) image
        edges           – Canny edge image
        dilated         – dilated binary for contour finding
        height, width   – dimensions
    """
    # Robust image reading (handles Windows Unicode & special path characters)
    img = None
    try:
        with open(filepath, 'rb') as f:
            chunk = np.frombuffer(f.read(), dtype=np.uint8)
            img = cv2.imdecode(chunk, cv2.IMREAD_COLOR)
    except Exception:
        img = cv2.imread(filepath)

    if img is None:
        raise ValueError(
            f'Could not read image at "{filepath}". '
            'The file may be corrupted or in an unsupported format.'
        )

    h, w = img.shape[:2]
    logger.info('Image loaded: %dx%d pixels', w, h)

    # Resize very large images to keep processing fast
    max_dim = 1800
    if max(h, w) > max_dim:
        scale = max_dim / max(h, w)
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        h, w = img.shape[:2]
        logger.info('Resized to %dx%d', w, h)

    # Grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Noise reduction – Gaussian blur
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    # Otsu's global thresholding (works well for printed/scanned flowcharts)
    _, binary_otsu = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Adaptive thresholding (better for uneven lighting / hand-drawn)
    binary_adapt = cv2.adaptiveThreshold(
        blurred, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        blockSize=15,
        C=4
    )

    # Combine both thresholding results for robustness
    binary = cv2.bitwise_or(binary_otsu, binary_adapt)

    # Morphological closing – connect nearby broken strokes
    kernel_close = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel_close, iterations=2)

    # Remove very small noise specks (opening)
    kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel_open, iterations=1)

    # Canny edges (useful for line/arrow detection)
    edges = cv2.Canny(blurred, 50, 150)

    # Dilate binary for contour detection
    kernel_dilate = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    dilated = cv2.dilate(binary, kernel_dilate, iterations=1)

    return {
        'original': img,
        'gray': gray,
        'blurred': blurred,
        'binary': binary,
        'edges': edges,
        'dilated': dilated,
        'height': h,
        'width': w,
    }
