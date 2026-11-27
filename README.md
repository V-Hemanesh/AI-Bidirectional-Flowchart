# AI-Powered Bidirectional Flowchart and Code Generator

**Department of Computer Science and Engineering**  
**New Horizon College of Engineering**

---

## Overview

This is a complete, full-stack academic mini-project that demonstrates two-way conversion between flowcharts and Python code:

| Direction | Input | Output |
|-----------|-------|--------|
| **Module A** | Hand-drawn / printed flowchart image (PNG/JPG) | Executable Python source code |
| **Module B** | Python source code | Interactive Graphviz flowchart (SVG/PNG) |

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.10+, Flask |
| Image Processing | OpenCV, NumPy |
| Code Analysis | Python AST (`ast` module) |
| Flowchart Rendering | Graphviz |
| OCR (optional) | Tesseract / pytesseract |
| Frontend | HTML5, CSS3, JavaScript (Vanilla) |
| Fonts | Inter, JetBrains Mono (Google Fonts) |

---

## Project Structure

```
AI_Bidirectional_Flowchart/
├── app.py                      # Flask application entry point
├── requirements.txt            # Python dependencies
├── README.md                   # This file
│
├── modules/
│   ├── __init__.py
│   ├── image_preprocessing.py  # OpenCV pipeline
│   ├── symbol_recognition.py   # Shape classification
│   ├── connector_detection.py  # Hough line / arrow detection
│   ├── flowchart_graph.py      # Directed graph construction
│   ├── code_generator.py       # Flowchart graph → Python code
│   ├── ast_parser.py           # Python AST → flowchart graph
│   └── flowchart_renderer.py   # Graphviz SVG/PNG renderer
│
├── templates/
│   ├── index.html              # Home page
│   ├── flowchart_to_code.html  # Module A workspace
│   └── code_to_flowchart.html  # Module B workspace
│
├── static/
│   ├── css/style.css
│   └── js/
│       ├── main.js             # Shared utilities
│       ├── image_to_code.js    # Module A frontend logic
│       └── code_to_flowchart.js # Module B frontend logic
│
├── uploads/                    # Temporary uploaded images (auto-cleaned)
└── generated/                  # Generated PNG flowcharts
```

---

## Installation and Setup (Windows)

### Prerequisites

1. **Python 3.10 or higher**  
   Download from https://www.python.org/downloads/  
   During installation, check **"Add Python to PATH"**

2. **Graphviz (system binaries)**  
   Download from https://graphviz.org/download/  
   Run the installer. When asked, choose **"Add Graphviz to the system PATH for all users"**  
   Verify: open a new Command Prompt and run `dot -V`

3. **Tesseract OCR** *(optional – improves text reading from flowchart images)*  
   Download from https://github.com/UB-Mannheim/tesseract/wiki  
   Install to `C:\Program Files\Tesseract-OCR\`  
   Add `C:\Program Files\Tesseract-OCR\` to your system PATH

---

### Step-by-Step Installation

Open **Command Prompt** or **PowerShell** in the project directory:

```bat
cd C:\path\to\AI_Bidirectional_Flowchart
```

**Step 1 – Create a virtual environment:**
```bat
python -m venv venv
```

**Step 2 – Activate the virtual environment:**
```bat
venv\Scripts\activate
```
You should see `(venv)` at the start of your prompt.

**Step 3 – Install Python dependencies:**
```bat
pip install -r requirements.txt
```

> If `opencv-python` has trouble, try:
> ```bat
> pip install opencv-python-headless
> ```

**Step 4 – (If using Tesseract) Set the path in `modules/symbol_recognition.py`:**
```python
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

---

### Running the Application

```bat
python app.py
```

Open your browser and go to: **http://127.0.0.1:5000**

---

## Usage

### Module A: Flowchart Image → Python Code

1. Click **"Image → Code"** in the navigation bar.
2. Drag and drop a flowchart image (PNG/JPG) into the upload area, or click **Browse File**.
3. Preview your image in the upload panel.
4. Click **"Analyze Flowchart"**.
5. Watch the real-time processing pipeline:
   - Uploading image → Preprocessing → Detecting symbols → Analyzing connectors → Building flow structure → Generating Python code
6. View the generated Python code with syntax highlighting.
7. Use **Copy**, **Download .py**, **Clear**, or **Regenerate** buttons.

**Tips for best results:**
- Use dark strokes on a white background
- Keep shapes clearly separated (ovals for start/end, rectangles for process, diamonds for decisions, parallelograms for input/output)
- Draw arrows between symbols
- Label decision diamonds with a condition (e.g., `x > 0?`)

### Module B: Python Code → Flowchart

1. Click **"Code → Flowchart"** in the navigation bar.
2. Paste Python code into the editor, or click **Load Sample** to try a pre-built example.
3. Click **"Generate Flowchart"**.
4. Watch the pipeline: Validating → Parsing AST → Identifying statements → Building structure → Rendering
5. View the interactive flowchart:
   - **Scroll** to zoom
   - **Click and drag** to pan
   - **Click nodes** to see the corresponding Python statement
   - Use **＋ / －** for zoom, **⊡** to fit
6. Download as **SVG** or **PNG**.

---

## Supported Python Constructs (Module B)

| Python Construct | Flowchart Symbol |
|-----------------|-----------------|
| `x = 5` (assignment) | PROCESS rectangle |
| `input(...)` call | INPUT parallelogram |
| `print(...)` call | OUTPUT parallelogram |
| `if / elif / else` | DECISION diamond |
| `for x in range(...)` | DECISION loop with back-edge |
| `while condition:` | DECISION loop with back-edge |
| `def function_name():` | PROCESS rectangle |
| `return value` | PROCESS rectangle |
| `break / continue` | PROCESS rectangle |

## Supported Flowchart Symbols (Module A)

| Symbol | Shape | Maps to |
|--------|-------|---------|
| START/END | Oval / Ellipse | Program entry/exit |
| PROCESS | Rectangle | Assignment or operation |
| DECISION | Diamond | `if/else` or `while` |
| INPUT/OUTPUT | Parallelogram | `input()` / `print()` |

---

## Known Limitations

### Module A (Flowchart → Code)

1. **Hand-drawn symbol accuracy**: Recognition accuracy depends on image quality. Heavily distorted or very small shapes may be misclassified.
2. **OCR**: Without Tesseract, text inside shapes is not read and placeholder labels are used. Install Tesseract for better results.
3. **Complex layouts**: Flowcharts with crossing arrows or non-standard layouts may produce incorrect connector detection.
4. **Loop detection**: Back-edge loops require visually clear backward arrows.
5. **Image quality**: Very low resolution or noisy images reduce accuracy.

### Module B (Code → Flowchart)

1. **Supported constructs**: Complex expressions (list comprehensions, decorators, `try/except`) are shown as generic PROCESS nodes.
2. **Large programs**: Flowcharts for programs with 50+ statements may become hard to read visually.
3. **Function bodies**: Function definitions are shown but their calls and returns are simplified.

---

## API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/` | Home page |
| GET | `/flowchart-to-code` | Module A workspace |
| GET | `/code-to-flowchart` | Module B workspace |
| POST | `/api/flowchart-to-code` | Process image → Python code |
| POST | `/api/code-to-flowchart` | Process Python code → flowchart SVG |
| GET | `/generated/<filename>` | Serve generated PNG files |

---

## Running Tests

```bat
# Start the server
python app.py

# In another terminal, run the included test script
python tests/test_pipeline.py
```

---

## Academic Information

- **Project Title**: AI-Powered Bidirectional Flowchart and Code Generator
- **Department**: Computer Science and Engineering
- **Institution**: New Horizon College of Engineering
- **Technologies Demonstrated**: Computer Vision, OpenCV, Python AST, Graph Theory, Graphviz, Flask Web Development
