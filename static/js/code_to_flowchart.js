/**
 * code_to_flowchart.js  –  Module B: Python Code → Flowchart
 */

'use strict';

let scale = 1;
let offsetX = 0;
let offsetY = 0;
let isPanning = false;
let panStart = { x: 0, y: 0 };
let currentSvg = '';
let currentPngUrl = '';

function getEl(id) {
  return document.getElementById(id);
}

function showEl(el) {
  if (el) el.classList.remove('hidden');
}

function hideEl(el) {
  if (el) el.classList.add('hidden');
}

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

function updateGutter() {
  const codeEditor = getEl('code-editor');
  const editorGutter = getEl('editor-gutter');
  if (!codeEditor || !editorGutter) return;

  const lines = codeEditor.value.split('\n').length;
  let gutter = '';
  for (let i = 1; i <= lines; i++) {
    gutter += `<div style="padding:0 10px;">${i}</div>`;
  }
  editorGutter.innerHTML = gutter;
  editorGutter.scrollTop = codeEditor.scrollTop;
}

function applyTransform() {
  const flowchartInner = getEl('flowchart-inner');
  if (flowchartInner) {
    flowchartInner.style.transform = `translate(${offsetX}px, ${offsetY}px) scale(${scale})`;
  }
}

function fitToScreen() {
  const flowchartInner = getEl('flowchart-inner');
  const flowchartViewport = getEl('flowchart-viewport');
  if (!flowchartInner || !flowchartViewport) return;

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
  scale = Math.max(0.15, newScale);
  offsetX = Math.max(10, (vw - sw * scale) / 2);
  offsetY = Math.max(10, (vh - sh * scale) / 2);
  applyTransform();
}

function positionTooltip(e) {
  const nodeTooltip = getEl('node-tooltip');
  if (!nodeTooltip) return;
  const tooltipW = nodeTooltip.offsetWidth;
  const tooltipH = nodeTooltip.offsetHeight;
  let x = e.clientX + 14;
  let y = e.clientY + 14;
  if (x + tooltipW > window.innerWidth) x = e.clientX - tooltipW - 14;
  if (y + tooltipH > window.innerHeight) y = e.clientY - tooltipH - 14;
  nodeTooltip.style.left = x + 'px';
  nodeTooltip.style.top = y + 'px';
}

function attachNodeTooltips() {
  const flowchartInner = getEl('flowchart-inner');
  const nodeTooltip = getEl('node-tooltip');
  if (!flowchartInner || !nodeTooltip) return;

  const svgEl = flowchartInner.querySelector('svg');
  if (!svgEl) return;

  svgEl.querySelectorAll('g[id^="node"], g.node, g[id^="n"]').forEach(g => {
    const titleEl = g.querySelector('title');
    const textEl = g.querySelector('text');
    const tooltip = titleEl ? titleEl.textContent : (textEl ? textEl.textContent : '');

    g.style.cursor = 'pointer';

    g.addEventListener('mouseenter', e => {
      if (!tooltip || tooltip === g.id) return;
      if (window.FlowAI && window.FlowAI.escapeHtml) {
        nodeTooltip.innerHTML = `<strong>Node Info:</strong> ${window.FlowAI.escapeHtml(tooltip)}`;
      } else {
        nodeTooltip.innerHTML = `<strong>Node Info:</strong> ${tooltip}`;
      }
      nodeTooltip.classList.remove('hidden');
      positionTooltip(e);
    });

    g.addEventListener('mousemove', e => {
      positionTooltip(e);
    });

    g.addEventListener('mouseleave', () => {
      hideEl(nodeTooltip);
    });
  });
}

function renderSvg(svgString) {
  const flowchartInner = getEl('flowchart-inner');
  const flowchartViewport = getEl('flowchart-viewport');
  const chartEmptyState = getEl('chart-empty-state');
  const chartActions = getEl('chart-actions');

  if (flowchartInner) flowchartInner.innerHTML = svgString;

  hideEl(chartEmptyState);
  showEl(flowchartViewport);
  showEl(chartActions);

  if (flowchartInner) {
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
  }

  scale = 1; offsetX = 0; offsetY = 0;
  applyTransform();

  fitToScreen();
  setTimeout(fitToScreen, 50);
  setTimeout(fitToScreen, 200);

  attachNodeTooltips();
}

async function runGenerate() {
  const codeEditor = getEl('code-editor');
  const generateBtn = getEl('generate-btn');
  const syntaxErrorBox = getEl('syntax-error-box');

  const code = codeEditor ? codeEditor.value.trim() : '';

  if (!code) {
    if (syntaxErrorBox) {
      syntaxErrorBox.textContent = 'Please enter or paste some Python code first.';
      showEl(syntaxErrorBox);
    }
    return;
  }

  const chartActions = getEl('chart-actions');
  const chartWarnings = getEl('chart-warnings');
  const chartError = getEl('chart-error');
  const chartStats = getEl('chart-stats');
  const flowchartViewport = getEl('flowchart-viewport');
  const chartEmptyState = getEl('chart-empty-state');
  const chartStageTracker = getEl('chart-stage-tracker');
  const chartStageList = getEl('chart-stage-list');
  const statNodes = getEl('stat-nodes');
  const statEdges = getEl('stat-edges');
  const aiCard = getEl('ai-insights-card');

  hideEl(chartActions);
  hideEl(chartWarnings);
  hideEl(chartError);
  hideEl(chartStats);
  hideEl(flowchartViewport);
  hideEl(syntaxErrorBox);
  hideEl(aiCard);

  showEl(chartEmptyState);
  if (chartEmptyState && chartEmptyState.querySelector('p')) {
    chartEmptyState.querySelector('p').textContent = 'Processing Python AST…';
  }

  showEl(chartStageTracker);
  if (chartStageList) chartStageList.innerHTML = '';

  if (generateBtn) {
    generateBtn.disabled = true;
    generateBtn.classList.add('btn--loading');
    generateBtn.textContent = 'Generating…';
  }

  try {
    const res = await fetch('/api/code-to-flowchart', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code }),
    });

    const data = await res.json();

    if (data.stages && data.stages.length && window.FlowAI && window.FlowAI.renderStages) {
      window.FlowAI.renderStages(chartStageList, data.stages);
    }

    if (!data.success) {
      hideEl(chartEmptyState);
      if (chartError) {
        chartError.textContent = data.error || 'An unknown error occurred.';
        showEl(chartError);
      }
      return;
    }

    if (data.warnings && data.warnings.length && chartWarnings) {
      chartWarnings.innerHTML = data.warnings.map(w => `<div>⚠ ${w}</div>`).join('');
      showEl(chartWarnings);
    }

    if (data.node_count !== undefined && statNodes && statEdges) {
      statNodes.innerHTML = `<strong>${data.node_count}</strong> nodes`;
      statEdges.innerHTML = `<strong>${data.edge_count}</strong> edges`;
      showEl(chartStats);
    }

    if (data.svg) {
      currentSvg = data.svg;
      currentPngUrl = data.png_url || '';
      renderSvg(data.svg);
    }

    if (data.ai_insights && aiCard) {
      const timeComp = getEl('ai-time-comp');
      const spaceComp = getEl('ai-space-comp');
      const summary = getEl('ai-summary');
      const list = getEl('ai-insights-list');

      if (timeComp) timeComp.textContent = `Time: ${data.ai_insights.time_complexity || 'O(1)'}`;
      if (spaceComp) spaceComp.textContent = `Space: ${data.ai_insights.space_complexity || 'O(1)'}`;
      if (summary) summary.textContent = data.ai_insights.summary || '';
      if (list && window.FlowAI && window.FlowAI.escapeHtml) {
        list.innerHTML = (data.ai_insights.insights || []).map(i => `<li>${window.FlowAI.escapeHtml(i)}</li>`).join('');
      }
      showEl(aiCard);
    }

  } catch (err) {
    hideEl(chartEmptyState);
    if (chartError) {
      chartError.textContent = `Network error: ${err.message}. Please check if the server is running.`;
      showEl(chartError);
    }
  } finally {
    if (generateBtn) {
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
}

// Global window assignment
if (!window.FlowAI) window.FlowAI = {};
window.FlowAI.runGenerate = runGenerate;

function svgToPng(svgString) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const blob = new Blob([svgString], { type: 'image/svg+xml;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    img.onload = () => {
      const canvas = document.createElement('canvas');
      canvas.width = img.naturalWidth || 800;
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

// DOMContentLoaded Event Listeners Binding
document.addEventListener('DOMContentLoaded', () => {
  const codeEditor = getEl('code-editor');
  const generateBtn = getEl('generate-btn');
  const clearEditorBtn = getEl('clear-editor-btn');
  const sampleBtn = getEl('sample-btn');
  const sampleDropdown = getEl('sample-dropdown');
  const themeToggleBtn = getEl('theme-toggle-btn');
  const fullscreenBtn = getEl('fullscreen-btn');
  const zoomInBtn = getEl('zoom-in-btn');
  const zoomOutBtn = getEl('zoom-out-btn');
  const fitBtn = getEl('fit-btn');
  const clearChartBtn = getEl('clear-chart-btn');
  const regenChartBtn = getEl('regen-chart-btn');
  const dlSvgBtn = getEl('dl-svg-btn');
  const dlPngBtn = getEl('dl-png-btn');
  const flowchartViewport = getEl('flowchart-viewport');

  if (themeToggleBtn && flowchartViewport) {
    let isDarkTheme = false;
    themeToggleBtn.addEventListener('click', () => {
      isDarkTheme = !isDarkTheme;
      flowchartViewport.style.backgroundColor = isDarkTheme ? '#0F172A' : '#FFFFFF';
      const svg = flowchartViewport.querySelector('svg');
      if (svg) svg.style.backgroundColor = isDarkTheme ? '#0F172A' : '#FFFFFF';
      themeToggleBtn.textContent = isDarkTheme ? '🌙 Theme' : '☀️ Theme';
    });
  }

  if (fullscreenBtn && flowchartViewport) {
    fullscreenBtn.addEventListener('click', () => {
      flowchartViewport.classList.toggle('viewport--fullscreen');
      const isFull = flowchartViewport.classList.contains('viewport--fullscreen');
      fullscreenBtn.textContent = isFull ? '✕ Exit Fullscreen' : '⛶ Expand';
      setTimeout(fitToScreen, 100);
    });
  }

  if (codeEditor) {
    codeEditor.addEventListener('input', updateGutter);
    codeEditor.addEventListener('scroll', updateGutter);
    codeEditor.addEventListener('keydown', e => {
      if (e.key === 'Tab') {
        e.preventDefault();
        const start = codeEditor.selectionStart;
        const end = codeEditor.selectionEnd;
        codeEditor.value = codeEditor.value.slice(0, start) + '    ' + codeEditor.value.slice(end);
        codeEditor.selectionStart = codeEditor.selectionEnd = start + 4;
        updateGutter();
      }
    });
    updateGutter();
  }

  if (sampleBtn && sampleDropdown) {
    sampleBtn.addEventListener('click', e => {
      e.stopPropagation();
      sampleDropdown.classList.toggle('hidden');
    });

    document.addEventListener('click', e => {
      if (!sampleDropdown.contains(e.target) && e.target !== sampleBtn) {
        hideEl(sampleDropdown);
      }
    });

    sampleDropdown.querySelectorAll('.sample-item').forEach(btn => {
      btn.addEventListener('click', () => {
        const key = btn.dataset.sample;
        if (SAMPLES[key] && codeEditor) {
          codeEditor.value = SAMPLES[key];
          updateGutter();
          hideEl(getEl('syntax-error-box'));
        }
        hideEl(sampleDropdown);
      });
    });
  }

  if (clearEditorBtn && codeEditor) {
    clearEditorBtn.addEventListener('click', () => {
      codeEditor.value = '';
      updateGutter();
      hideEl(getEl('syntax-error-box'));
    });
  }

  if (generateBtn) {
    generateBtn.addEventListener('click', runGenerate);
  }

  if (zoomInBtn) zoomInBtn.addEventListener('click', () => { scale = Math.min(scale * 1.2, 5); applyTransform(); });
  if (zoomOutBtn) zoomOutBtn.addEventListener('click', () => { scale = Math.max(scale / 1.2, 0.1); applyTransform(); });
  if (fitBtn) fitBtn.addEventListener('click', fitToScreen);

  if (flowchartViewport) {
    flowchartViewport.addEventListener('wheel', e => {
      e.preventDefault();
      const delta = e.deltaY > 0 ? 0.9 : 1.1;
      const newScale = Math.max(0.1, Math.min(5, scale * delta));
      const rect = flowchartViewport.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      offsetX = mx - (mx - offsetX) * (newScale / scale);
      offsetY = my - (my - offsetY) * (newScale / scale);
      scale = newScale;
      applyTransform();
    }, { passive: false });

    flowchartViewport.addEventListener('mousedown', e => {
      if (e.button !== 0) return;
      isPanning = true;
      panStart = { x: e.clientX - offsetX, y: e.clientY - offsetY };
      flowchartViewport.style.cursor = 'grabbing';
    });
  }

  document.addEventListener('mousemove', e => {
    if (!isPanning) return;
    offsetX = e.clientX - panStart.x;
    offsetY = e.clientY - panStart.y;
    applyTransform();
  });

  document.addEventListener('mouseup', () => {
    isPanning = false;
    if (flowchartViewport) flowchartViewport.style.cursor = 'grab';
  });

  if (clearChartBtn) {
    clearChartBtn.addEventListener('click', () => {
      const flowchartInner = getEl('flowchart-inner');
      if (flowchartInner) flowchartInner.innerHTML = '';
      currentSvg = '';
      currentPngUrl = '';
      hideEl(flowchartViewport);
      hideEl(getEl('chart-actions'));
      hideEl(getEl('chart-warnings'));
      hideEl(getEl('chart-error'));
      hideEl(getEl('chart-stats'));
      hideEl(getEl('chart-stage-tracker'));
      hideEl(getEl('ai-insights-card'));
      const chartEmptyState = getEl('chart-empty-state');
      showEl(chartEmptyState);
      if (chartEmptyState && chartEmptyState.querySelector('p')) {
        chartEmptyState.querySelector('p').textContent =
          'Enter Python code and click Generate Flowchart to see the diagram here.';
      }
    });
  }

  if (regenChartBtn) {
    regenChartBtn.addEventListener('click', () => {
      if (codeEditor && codeEditor.value.trim()) runGenerate();
    });
  }

  if (dlSvgBtn) {
    dlSvgBtn.addEventListener('click', () => {
      if (!currentSvg) return;
      const blob = new Blob([currentSvg], { type: 'image/svg+xml' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'flowchart.svg';
      a.click();
      URL.revokeObjectURL(url);
    });
  }

  if (dlPngBtn) {
    dlPngBtn.addEventListener('click', () => {
      if (currentPngUrl) {
        const a = document.createElement('a');
        a.href = currentPngUrl;
        a.download = 'flowchart.png';
        a.click();
      } else if (currentSvg) {
        svgToPng(currentSvg).then(url => {
          const a = document.createElement('a');
          a.href = url;
          a.download = 'flowchart.png';
          a.click();
        }).catch(() => alert('PNG export failed. Please try downloading SVG instead.'));
      }
    });
  }
});
