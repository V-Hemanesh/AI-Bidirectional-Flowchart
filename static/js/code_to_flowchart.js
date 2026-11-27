/**
 * code_to_flowchart.js  –  Module B: Python Code → Flowchart
 *
 * Handles:
 *   • Code editor with line numbers
 *   • Sample program loading
 *   • POST to /api/code-to-flowchart
 *   • Stage progress from real backend response
 *   • SVG flowchart rendering with zoom/pan
 *   • Node click tooltip showing Python statement
 *   • Download SVG / PNG
 *   • Clear / Regenerate
 */

'use strict';

const { show, hide, el, renderStages } = window.FlowAI;

// ── DOM References ─────────────────────────────────────────────
const codeEditor         = el('code-editor');
const editorGutter       = el('editor-gutter');
const generateBtn        = el('generate-btn');
const clearEditorBtn     = el('clear-editor-btn');
const sampleBtn          = el('sample-btn');
const sampleDropdown     = el('sample-dropdown');
const syntaxErrorBox     = el('syntax-error-box');

const chartStageTracker  = el('chart-stage-tracker');
const chartStageList     = el('chart-stage-list');
const chartActions       = el('chart-actions');
const chartWarnings      = el('chart-warnings');
const chartError         = el('chart-error');
const chartStats         = el('chart-stats');
const statNodes          = el('stat-nodes');
const statEdges          = el('stat-edges');
const chartEmptyState    = el('chart-empty-state');
const flowchartViewport  = el('flowchart-viewport');
const flowchartInner     = el('flowchart-inner');
const nodeTooltip        = el('node-tooltip');

const zoomInBtn          = el('zoom-in-btn');
const zoomOutBtn         = el('zoom-out-btn');
const fitBtn             = el('fit-btn');
const clearChartBtn      = el('clear-chart-btn');
const regenChartBtn      = el('regen-chart-btn');
const dlSvgBtn           = el('dl-svg-btn');
const dlPngBtn           = el('dl-png-btn');

// ── State ──────────────────────────────────────────────────────
let scale   = 1;
let offsetX = 0;
let offsetY = 0;
let isPanning = false;
let panStart  = { x: 0, y: 0 };
let currentSvg  = '';
let currentPngUrl = '';

// ── Line Numbers ───────────────────────────────────────────────
function updateGutter() {
  const lines = codeEditor.value.split('\n').length;
  let gutter = '';
  for (let i = 1; i <= lines; i++) {
    gutter += `<div style="padding:0 10px;">${i}</div>`;
  }
  editorGutter.innerHTML = gutter;
  // Sync scroll
  editorGutter.scrollTop = codeEditor.scrollTop;
}

codeEditor.addEventListener('input', updateGutter);
codeEditor.addEventListener('scroll', () => {
  editorGutter.scrollTop = codeEditor.scrollTop;
});

// Tab key → insert 4 spaces
codeEditor.addEventListener('keydown', e => {
  if (e.key === 'Tab') {
    e.preventDefault();
    const start = codeEditor.selectionStart;
    const end   = codeEditor.selectionEnd;
    codeEditor.value = codeEditor.value.slice(0, start) + '    ' + codeEditor.value.slice(end);
    codeEditor.selectionStart = codeEditor.selectionEnd = start + 4;
    updateGutter();
  }
});

// Initial gutter
updateGutter();

// ── Sample Programs ────────────────────────────────────────────
const SAMPLES = {
  simple_io: `# Simple Input / Output
name = input("Enter your name: ")
print("Hello,", name)
`,

  if_else: `# If / Else condition
num = int(input("Enter a number: "))
if num > 0:
    print("Positive number")
else:
    print("Non-positive number")
`,

  nested_if: `# Nested if statements
score = int(input("Enter your score: "))
if score >= 90:
    print("Grade: A")
elif score >= 75:
    print("Grade: B")
elif score >= 60:
    print("Grade: C")
else:
    print("Grade: F")
`,

  while_loop: `# While loop example
count = 1
while count <= 5:
    print("Count:", count)
    count = count + 1
print("Done")
`,

  for_loop: `# For loop example
total = 0
for i in range(1, 6):
    total = total + i
print("Sum from 1 to 5:", total)
`,

  nested_loops: `# Nested loops – multiplication table
for i in range(1, 4):
    for j in range(1, 4):
        print(i * j, end=" ")
    print()
`,

  function: `# Function definition
def calculate_area(length, width):
    area = length * width
    return area

l = float(input("Length: "))
w = float(input("Width: "))
result = calculate_area(l, w)
print("Area:", result)
`,
};

sampleBtn.addEventListener('click', e => {
  e.stopPropagation();
  sampleDropdown.classList.toggle('hidden');
});

document.addEventListener('click', e => {
  if (!sampleDropdown.contains(e.target) && e.target !== sampleBtn) {
    hide(sampleDropdown);
  }
});

sampleDropdown.querySelectorAll('.sample-item').forEach(btn => {
  btn.addEventListener('click', () => {
    const key = btn.dataset.sample;
    if (SAMPLES[key]) {
      codeEditor.value = SAMPLES[key];
      updateGutter();
      hide(syntaxErrorBox);
    }
    hide(sampleDropdown);
  });
});

clearEditorBtn.addEventListener('click', () => {
  codeEditor.value = '';
  updateGutter();
  hide(syntaxErrorBox);
});

// ── Generate Flowchart ─────────────────────────────────────────
generateBtn.addEventListener('click', runGenerate);

async function runGenerate() {
  const code = codeEditor.value.trim();
  if (!code) {
    show(syntaxErrorBox);
    syntaxErrorBox.textContent = 'Please enter or paste some Python code first.';
    return;
  }

  // Reset result area
  hide(chartActions);
  hide(chartWarnings);
  hide(chartError);
  hide(chartStats);
  hide(flowchartViewport);
  hide(syntaxErrorBox);
  show(chartEmptyState);
  chartEmptyState.querySelector('p').textContent = 'Processing…';
  show(chartStageTracker);
  chartStageList.innerHTML = '';

  generateBtn.disabled = true;
  generateBtn.classList.add('btn--loading');
  generateBtn.textContent = 'Generating…';

  try {
    const res = await fetch('/api/code-to-flowchart', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code }),
    });

    const data = await res.json();

    if (data.stages && data.stages.length) {
      renderStages(chartStageList, data.stages);
    }

    if (!data.success) {
      hide(chartEmptyState);
      show(chartError);
      chartError.textContent = data.error || 'An unknown error occurred.';
      return;
    }

    // Warnings
    if (data.warnings && data.warnings.length) {
      chartWarnings.innerHTML = data.warnings.map(w => `<div>⚠ ${w}</div>`).join('');
      show(chartWarnings);
    }

    // Stats
    if (data.node_count !== undefined) {
      statNodes.innerHTML = `<strong>${data.node_count}</strong> nodes`;
      statEdges.innerHTML = `<strong>${data.edge_count}</strong> edges`;
      show(chartStats);
    }

    // Render SVG
    if (data.svg) {
      currentSvg    = data.svg;
      currentPngUrl = data.png_url || '';
      renderSvg(data.svg);
    }

  } catch (err) {
    hide(chartEmptyState);
    show(chartError);
    chartError.textContent = `Network error: ${err.message}. Please check if the server is running.`;
  } finally {
    generateBtn.disabled = false;
    generateBtn.classList.remove('btn--loading');
    generateBtn.innerHTML = `
      <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true">
        <path d="M9 1l2.5 5.5L17 9l-5.5 2.5L9 17l-2.5-5.5L1 9l5.5-2.5z"
              stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
      </svg>
      Generate Flowchart`;
  }
}

// ── SVG Rendering ──────────────────────────────────────────────
function renderSvg(svgString) {
  flowchartInner.innerHTML = svgString;
  hide(chartEmptyState);
  show(flowchartViewport);
  show(chartActions);

  const svg = flowchartInner.querySelector('svg');
  if (svg) {
    let vbWidth = 600;
    let vbHeight = 500;

    if (svg.viewBox && svg.viewBox.baseVal && svg.viewBox.baseVal.width > 0) {
      vbWidth = svg.viewBox.baseVal.width;
      vbHeight = svg.viewBox.baseVal.height;
    } else {
      const attrVb = svg.getAttribute('viewBox');
      if (attrVb) {
        const parts = attrVb.split(/[\s,]+/).map(Number);
        if (parts.length >= 4 && parts[2] > 0 && parts[3] > 0) {
          vbWidth = parts[2];
          vbHeight = parts[3];
        }
      }
    }

    svg.setAttribute('width', vbWidth);
    svg.setAttribute('height', vbHeight);
    svg.style.width = vbWidth + 'px';
    svg.style.height = vbHeight + 'px';
    svg.style.display = 'block';
  }

  // Reset transform
  scale = 1; offsetX = 0; offsetY = 0;
  applyTransform();

  // Fit to viewport immediately and after render frames
  fitToScreen();
  setTimeout(fitToScreen, 50);
  setTimeout(fitToScreen, 200);

  // Attach node click tooltips
  attachNodeTooltips();
}

function applyTransform() {
  flowchartInner.style.transform = `translate(${offsetX}px, ${offsetY}px) scale(${scale})`;
}

function fitToScreen() {
  const svg = flowchartInner.querySelector('svg');
  if (!svg) return;

  const vw = flowchartViewport.clientWidth || 600;
  const vh = flowchartViewport.clientHeight || 450;

  let sw = 600;
  let sh = 500;

  if (svg.viewBox && svg.viewBox.baseVal && svg.viewBox.baseVal.width > 0) {
    sw = svg.viewBox.baseVal.width;
    sh = svg.viewBox.baseVal.height;
  } else {
    const attrVb = svg.getAttribute('viewBox');
    if (attrVb) {
      const parts = attrVb.split(/[\s,]+/).map(Number);
      if (parts.length >= 4 && parts[2] > 0 && parts[3] > 0) {
        sw = parts[2];
        sh = parts[3];
      }
    } else {
      sw = parseFloat(svg.getAttribute('width')) || 600;
      sh = parseFloat(svg.getAttribute('height')) || 500;
    }
  }

  if (sw <= 0 || sh <= 0) return;

  const newScale = Math.min(vw / sw, vh / sh, 1.5) * 0.88;
  scale   = Math.max(0.15, newScale);
  offsetX = Math.max(10, (vw - sw * scale) / 2);
  offsetY = Math.max(10, (vh - sh * scale) / 2);
  applyTransform();
}

// ── Zoom / Pan Controls ────────────────────────────────────────
zoomInBtn.addEventListener('click',  () => { scale = Math.min(scale * 1.2, 5);   applyTransform(); });
zoomOutBtn.addEventListener('click', () => { scale = Math.max(scale / 1.2, 0.1); applyTransform(); });
fitBtn.addEventListener('click', fitToScreen);

// Mouse wheel zoom
flowchartViewport.addEventListener('wheel', e => {
  e.preventDefault();
  const delta  = e.deltaY > 0 ? 0.9 : 1.1;
  const newScale = Math.max(0.1, Math.min(5, scale * delta));
  const rect   = flowchartViewport.getBoundingClientRect();
  const mx     = e.clientX - rect.left;
  const my     = e.clientY - rect.top;
  offsetX = mx - (mx - offsetX) * (newScale / scale);
  offsetY = my - (my - offsetY) * (newScale / scale);
  scale   = newScale;
  applyTransform();
}, { passive: false });

// Pan
flowchartViewport.addEventListener('mousedown', e => {
  if (e.button !== 0) return;
  isPanning = true;
  panStart  = { x: e.clientX - offsetX, y: e.clientY - offsetY };
  flowchartViewport.style.cursor = 'grabbing';
});
document.addEventListener('mousemove', e => {
  if (!isPanning) return;
  offsetX = e.clientX - panStart.x;
  offsetY = e.clientY - panStart.y;
  applyTransform();
});
document.addEventListener('mouseup', () => {
  isPanning = false;
  flowchartViewport.style.cursor = 'grab';
});

// ── Node Tooltips ──────────────────────────────────────────────
function attachNodeTooltips() {
  const svgEl = flowchartInner.querySelector('svg');
  if (!svgEl) return;

  svgEl.querySelectorAll('g[id^="node"], g.node, g[id^="n"]').forEach(g => {
    const titleEl = g.querySelector('title');
    const textEl  = g.querySelector('text');
    const tooltip = titleEl ? titleEl.textContent : (textEl ? textEl.textContent : '');

    g.style.cursor = 'pointer';

    g.addEventListener('mouseenter', e => {
      if (!tooltip || tooltip === g.id) return;
      nodeTooltip.innerHTML = `<strong>Node Info:</strong> ${FlowAI.escapeHtml(tooltip)}`;
      nodeTooltip.classList.remove('hidden');
      positionTooltip(e);
    });

    g.addEventListener('mousemove', e => {
      positionTooltip(e);
    });

    g.addEventListener('mouseleave', () => {
      hide(nodeTooltip);
    });
  });
}

function positionTooltip(e) {
  const tooltipW = nodeTooltip.offsetWidth;
  const tooltipH = nodeTooltip.offsetHeight;
  let x = e.clientX + 14;
  let y = e.clientY + 14;
  if (x + tooltipW > window.innerWidth)  x = e.clientX - tooltipW - 14;
  if (y + tooltipH > window.innerHeight) y = e.clientY - tooltipH - 14;
  nodeTooltip.style.left = x + 'px';
  nodeTooltip.style.top  = y + 'px';
}

// ── Toolbar Actions ────────────────────────────────────────────
clearChartBtn.addEventListener('click', () => {
  flowchartInner.innerHTML = '';
  currentSvg    = '';
  currentPngUrl = '';
  hide(flowchartViewport);
  hide(chartActions);
  hide(chartWarnings);
  hide(chartError);
  hide(chartStats);
  hide(chartStageTracker);
  show(chartEmptyState);
  chartEmptyState.querySelector('p').textContent =
    'Enter Python code and click Generate Flowchart to see the diagram here.';
});

regenChartBtn.addEventListener('click', () => {
  if (codeEditor.value.trim()) runGenerate();
});

dlSvgBtn.addEventListener('click', () => {
  if (!currentSvg) return;
  const blob = new Blob([currentSvg], { type: 'image/svg+xml' });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href     = url;
  a.download = 'flowchart.svg';
  a.click();
  URL.revokeObjectURL(url);
});

dlPngBtn.addEventListener('click', () => {
  if (currentPngUrl) {
    // Server-generated PNG
    const a   = document.createElement('a');
    a.href    = currentPngUrl;
    a.download = 'flowchart.png';
    a.click();
  } else if (currentSvg) {
    // Client-side SVG → canvas → PNG fallback
    svgToPng(currentSvg).then(url => {
      const a   = document.createElement('a');
      a.href    = url;
      a.download = 'flowchart.png';
      a.click();
    }).catch(() => alert('PNG export failed. Please try downloading SVG instead.'));
  }
});

function svgToPng(svgString) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const blob = new Blob([svgString], { type: 'image/svg+xml;charset=utf-8' });
    const url  = URL.createObjectURL(blob);
    img.onload = () => {
      const canvas = document.createElement('canvas');
      canvas.width  = img.naturalWidth  || 800;
      canvas.height = img.naturalHeight || 600;
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#0F172A';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0);
      URL.revokeObjectURL(url);
      resolve(canvas.toDataURL('image/png'));
    };
    img.onerror = reject;
    img.src = url;
  });
}
