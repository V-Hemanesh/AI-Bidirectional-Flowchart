"""
AI-Powered Bidirectional Flowchart and Code Generator
Department of Computer Science and Engineering
New Horizon College of Engineering

Main Flask Application Entry Point
"""

import os
import sys
import logging
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App configuration
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
GENERATED_FOLDER = os.path.join(BASE_DIR, 'generated')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

for folder in (UPLOAD_FOLDER, GENERATED_FOLDER):
    os.makedirs(folder, exist_ok=True)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['GENERATED_FOLDER'] = GENERATED_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
app.secret_key = 'nhce-flowchart-ai-2024'

# ---------------------------------------------------------------------------
# Import modules (after path is set)
# ---------------------------------------------------------------------------
sys.path.insert(0, BASE_DIR)

from modules.image_preprocessing import preprocess_image
from modules.symbol_recognition import recognize_symbols
from modules.connector_detection import detect_connectors
from modules.flowchart_graph import build_graph
from modules.code_generator import generate_python_code
from modules.ast_parser import parse_python_code
from modules.flowchart_renderer import render_flowchart


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------
def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/flowchart-to-code')
def flowchart_to_code_page():
    return render_template('flowchart_to_code.html')


@app.route('/code-to-flowchart')
def code_to_flowchart_page():
    return render_template('code_to_flowchart.html')


@app.route('/generated/<path:filename>')
def serve_generated(filename):
    return send_from_directory(app.config['GENERATED_FOLDER'], filename)


# ---------------------------------------------------------------------------
# API: Flowchart Image → Python Code
# ---------------------------------------------------------------------------
@app.route('/api/flowchart-to-code', methods=['POST'])
def api_flowchart_to_code():
    stages = []

    # --- 1. Receive and validate upload ---
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image file received. Please upload a flowchart image.'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected. Please choose a PNG, JPG, or JPEG image.'}), 400

    if not allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': f'Unsupported file type "{file.filename}". Only PNG, JPG, and JPEG are accepted.'
        }), 400

    stages.append({'stage': 'Uploading image', 'status': 'done'})

    # Save the file securely
    filename = secure_filename(file.filename)
    # Prefix with a timestamp to avoid collisions
    import time
    unique_filename = f"{int(time.time())}_{filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    try:
        file.save(filepath)
    except Exception as exc:
        logger.error('Failed to save upload: %s', exc)
        return jsonify({'success': False, 'error': 'Failed to save uploaded file. Please try again.'}), 500

    try:
        # --- 2. Image preprocessing ---
        stages.append({'stage': 'Preprocessing image', 'status': 'processing'})
        preprocessed = preprocess_image(filepath)
        stages[-1]['status'] = 'done'
        logger.info('Preprocessing done for %s', filepath)

        # --- 3. Symbol recognition ---
        stages.append({'stage': 'Detecting symbols', 'status': 'processing'})
        symbols, warnings = recognize_symbols(preprocessed, filepath)
        stages[-1]['status'] = 'done'
        logger.info('Recognized %d symbols', len(symbols))

        if not symbols:
            return jsonify({
                'success': False,
                'error': 'No flowchart symbols were detected in the image. '
                         'Please ensure the image contains clear flowchart shapes (rectangles, diamonds, ovals, parallelograms) '
                         'with connecting arrows.',
                'stages': stages,
                'warnings': warnings
            }), 422

        # --- 4. Connector detection ---
        stages.append({'stage': 'Analyzing connectors', 'status': 'processing'})
        connectors = detect_connectors(preprocessed, symbols)
        stages[-1]['status'] = 'done'
        logger.info('Detected %d connectors', len(connectors))

        # --- 5. Graph construction ---
        stages.append({'stage': 'Building flow structure', 'status': 'processing'})
        graph = build_graph(symbols, connectors)
        stages[-1]['status'] = 'done'

        # --- 6. Code generation ---
        stages.append({'stage': 'Generating Python code', 'status': 'processing'})
        result = generate_python_code(graph)
        stages[-1]['status'] = 'done'

        # Render recognized flowchart as SVG for side-by-side display
        try:
            svg_data, _ = render_flowchart(graph, output_format='svg', output_dir=GENERATED_FOLDER)
        except Exception:
            svg_data = None

        return jsonify({
            'success': True,
            'code': result['code'],
            'warnings': warnings + result.get('warnings', []),
            'nodes': result.get('nodes', []),
            'stages': stages,
            'svg': svg_data,
            'syntax_valid': result.get('syntax_valid', True)
        })

    except Exception as exc:
        logger.exception('Flowchart-to-code pipeline error')
        return jsonify({
            'success': False,
            'error': f'Processing failed: {str(exc)}',
            'stages': stages
        }), 500
    finally:
        # Clean up uploaded file
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# API: Python Code → Flowchart
# ---------------------------------------------------------------------------
@app.route('/api/code-to-flowchart', methods=['POST'])
def api_code_to_flowchart():
    stages = []
    data = request.get_json(silent=True) or {}
    code = data.get('code', '').strip()

    if not code:
        return jsonify({'success': False, 'error': 'No Python code provided. Please enter or paste some code.'}), 400

    if len(code) > 50000:
        return jsonify({'success': False, 'error': 'Code is too large (>50 KB). Please reduce the input size.'}), 400

    try:
        # --- 1. Syntax validation ---
        stages.append({'stage': 'Validating Python syntax', 'status': 'processing'})
        ast_result = parse_python_code(code)
        stages[-1]['status'] = 'done'

        if not ast_result['valid']:
            return jsonify({
                'success': False,
                'error': f"Python syntax error: {ast_result['error']}",
                'stages': stages
            }), 422

        # --- 2. AST analysis ---
        stages.append({'stage': 'Parsing AST', 'status': 'processing'})
        # Already done inside parse_python_code; we have the tree
        stages[-1]['status'] = 'done'

        # --- 3. Build flowchart graph from AST ---
        stages.append({'stage': 'Identifying statements', 'status': 'processing'})
        graph = ast_result['graph']
        stages[-1]['status'] = 'done'

        # --- 4. Build Graphviz representation ---
        stages.append({'stage': 'Building flowchart structure', 'status': 'processing'})
        stages[-1]['status'] = 'done'

        # --- 5. Render ---
        stages.append({'stage': 'Rendering diagram', 'status': 'processing'})
        svg_data, png_path = render_flowchart(graph, output_format='both', output_dir=GENERATED_FOLDER)
        stages[-1]['status'] = 'done'

        # Compute PNG URL relative to /generated/
        png_url = None
        if png_path:
            png_url = '/generated/' + os.path.basename(png_path)

        return jsonify({
            'success': True,
            'svg': svg_data,
            'png_url': png_url,
            'node_count': len(graph.get('nodes', [])),
            'edge_count': len(graph.get('edges', [])),
            'warnings': ast_result.get('warnings', []),
            'stages': stages
        })

    except Exception as exc:
        logger.exception('Code-to-flowchart pipeline error')
        return jsonify({
            'success': False,
            'error': f'Processing failed: {str(exc)}',
            'stages': stages
        }), 500


# ---------------------------------------------------------------------------
# API: Download generated SVG
# ---------------------------------------------------------------------------
@app.route('/api/download-svg', methods=['POST'])
def api_download_svg():
    data = request.get_json(silent=True) or {}
    code = data.get('code', '').strip()
    if not code:
        return jsonify({'success': False, 'error': 'No code provided'}), 400
    try:
        ast_result = parse_python_code(code)
        if not ast_result['valid']:
            return jsonify({'success': False, 'error': ast_result['error']}), 422
        graph = ast_result['graph']
        svg_data, _ = render_flowchart(graph, output_format='svg', output_dir=GENERATED_FOLDER)
        return jsonify({'success': True, 'svg': svg_data})
    except Exception as exc:
        return jsonify({'success': False, 'error': str(exc)}), 500


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------
@app.errorhandler(413)
def file_too_large(e):
    return jsonify({'success': False, 'error': 'File is too large. Maximum allowed size is 16 MB.'}), 413


@app.errorhandler(404)
def not_found(e):
    return render_template('index.html'), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({'success': False, 'error': 'An internal server error occurred.'}), 500


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    logger.info('Starting AI Bidirectional Flowchart application...')
    logger.info('Visit http://127.0.0.1:5000 to use the application')
    app.run(debug=True, host='0.0.0.0', port=5000)
