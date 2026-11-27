/**
 * image_to_code.js  –  Module A: Flowchart Image → Python Code
 *
 * Handles:
 *   • Drag-and-drop / file browse upload
 *   • Image preview
 *   • POST to /api/flowchart-to-code
 *   • Stage progress display (real backend stages)
 *   • Generated code display with syntax highlighting
 *   • Copy / Download / Clear / Regenerate actions
 */

'use strict';

const { show, hide, el, renderStages, highlightPython } = window.FlowAI;

// ── DOM References ─────────────────────────────────────────────
const dropzone          = el('dropzone');
const dropzoneContent   = el('dropzone-content');
const previewContainer  = el('preview-container');
const previewImg        = el('preview-img');
const previewName       = el('preview-name');
const fileInput         = el('fileInput');
const analyzeBtn        = el('analyze-btn');
const clearImageBtn     = el('clear-image-btn');
const uploadError       = el('upload-error');

const stageTracker      = el('stage-tracker');
const stageList         = el('stage-list');

const codeActions       = el('code-actions');
const codeContainer     = el('code-container');
const codeOutput        = el('code-output');
const codeEmptyState    = el('code-empty-state');
const codeWarnings      = el('code-warnings');
const codeError         = el('code-error');
const syntaxStatus      = el('syntax-status');

const copyCodeBtn       = el('copy-code-btn');
const downloadCodeBtn   = el('download-code-btn');
const clearCodeBtn      = el('clear-code-btn');
const regenBtn          = el('regen-btn');

const recognizedSvgContainer = el('recognized-svg-container');
const recognizedSvg     = el('recognized-svg');

// ── State ──────────────────────────────────────────────────────
let selectedFile = null;
let generatedCode = '';

// ── Drag & Drop ────────────────────────────────────────────────
dropzone.addEventListener('dragover', e => {
  e.preventDefault();
  dropzone.classList.add('dropzone--drag-over');
});
dropzone.addEventListener('dragleave', () => {
  dropzone.classList.remove('dropzone--drag-over');
});
dropzone.addEventListener('drop', e => {
  e.preventDefault();
  dropzone.classList.remove('dropzone--drag-over');
  const file = e.dataTransfer.files[0];
  if (file) handleFileSelected(file);
});
dropzone.addEventListener('click', e => {
  // Don't trigger when clicking the remove button
  if (e.target.closest('#clear-image-btn')) return;
  if (!selectedFile) fileInput.click();
});
dropzone.addEventListener('keydown', e => {
  if ((e.key === 'Enter' || e.key === ' ') && !selectedFile) fileInput.click();
});

fileInput.addEventListener('change', () => {
  if (fileInput.files[0]) handleFileSelected(fileInput.files[0]);
});

clearImageBtn.addEventListener('click', e => {
  e.stopPropagation();
  resetUpload();
});

// ── File Handling ──────────────────────────────────────────────
function handleFileSelected(file) {
  hideError(uploadError);
  const allowed = ['image/png', 'image/jpeg', 'image/jpg'];
  if (!allowed.includes(file.type)) {
    showError(uploadError, `Unsupported file type "${file.name}". Please upload a PNG, JPG, or JPEG image.`);
    return;
  }
  const maxBytes = 16 * 1024 * 1024;
  if (file.size > maxBytes) {
    showError(uploadError, `File "${file.name}" is too large (${(file.size / 1024 / 1024).toFixed(1)} MB). Maximum allowed size is 16 MB.`);
    return;
  }

  selectedFile = file;
  const reader = new FileReader();
  reader.onload = ev => {
    previewImg.src = ev.target.result;
    previewName.textContent = file.name;
    hide(dropzoneContent);
    show(previewContainer);
    analyzeBtn.disabled = false;
    dropzone.style.padding = '12px';
  };
  reader.readAsDataURL(file);
}

function resetUpload() {
  selectedFile = null;
  fileInput.value = '';
  previewImg.src = '';
  previewName.textContent = '';
  show(dropzoneContent);
  hide(previewContainer);
  analyzeBtn.disabled = true;
  dropzone.style.padding = '';
  hideError(uploadError);
}

// ── Analyze ────────────────────────────────────────────────────
analyzeBtn.addEventListener('click', runAnalysis);

async function runAnalysis() {
  if (!selectedFile) return;

  // Reset result area
  hide(codeContainer);
  hide(codeActions);
  hide(codeWarnings);
  hide(codeError);
  hide(recognizedSvgContainer);
  show(codeEmptyState);
  codeEmptyState.querySelector('p').textContent = 'Processing…';

  show(stageTracker);
  stageList.innerHTML = '';

  // Set button to loading state
  analyzeBtn.disabled = true;
  analyzeBtn.classList.add('btn--loading');
  analyzeBtn.textContent = 'Analyzing…';

  const formData = new FormData();
  formData.append('image', selectedFile);

  try {
    const res = await fetch('/api/flowchart-to-code', {
      method: 'POST',
      body: formData,
    });

    const data = await res.json();

    // Show stages from server
    if (data.stages && data.stages.length) {
      renderStages(stageList, data.stages);
    }

    if (!data.success) {
      hide(codeEmptyState);
      showError(codeError, data.error || 'An unknown error occurred.');
      return;
    }

    // Success
    generatedCode = data.code || '';

    // Warnings
    if (data.warnings && data.warnings.length) {
      showWarning(codeWarnings, data.warnings);
    }

    // Syntax validity badge
    if (data.syntax_valid === false) {
      syntaxStatus.textContent = '⚠ Syntax issues detected';
      syntaxStatus.className = 'code-syntax-status code-syntax-status--invalid';
    } else {
      syntaxStatus.textContent = '✓ Valid Python';
      syntaxStatus.className = 'code-syntax-status code-syntax-status--valid';
    }

    // Render code with syntax highlighting
    codeOutput.innerHTML = highlightPython(generatedCode);

    hide(codeEmptyState);
    show(codeContainer);
    show(codeActions);

    // Show recognized SVG if provided
    if (data.svg) {
      recognizedSvg.innerHTML = data.svg;
      show(recognizedSvgContainer);
    }

  } catch (err) {
    hide(codeEmptyState);
    showError(codeError, `Network error: ${err.message}. Please check if the server is running.`);
  } finally {
    analyzeBtn.disabled = false;
    analyzeBtn.classList.remove('btn--loading');
    analyzeBtn.innerHTML = `
      <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true">
        <circle cx="9" cy="9" r="7" stroke="currentColor" stroke-width="1.5"/>
        <path d="M6 9l2 2 4-4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
      Analyze Flowchart`;
  }
}

// ── Code Action Buttons ────────────────────────────────────────
copyCodeBtn.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(generatedCode);
    const original = copyCodeBtn.textContent;
    copyCodeBtn.textContent = '✓ Copied!';
    setTimeout(() => { copyCodeBtn.textContent = original; }, 1500);
  } catch {
    // Fallback
    const ta = document.createElement('textarea');
    ta.value = generatedCode;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    document.body.removeChild(ta);
  }
});

downloadCodeBtn.addEventListener('click', () => {
  if (!generatedCode) return;
  const blob = new Blob([generatedCode], { type: 'text/x-python' });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href     = url;
  a.download = 'flowchart_generated.py';
  a.click();
  URL.revokeObjectURL(url);
});

clearCodeBtn.addEventListener('click', () => {
  hide(codeContainer);
  hide(codeActions);
  hide(codeWarnings);
  hide(codeError);
  hide(stageTracker);
  hide(recognizedSvgContainer);
  show(codeEmptyState);
  codeEmptyState.querySelector('p').textContent =
    'Upload a flowchart image and click Analyze Flowchart to see the generated Python code here.';
  generatedCode = '';
  syntaxStatus.textContent = '';
});

regenBtn.addEventListener('click', () => {
  if (selectedFile) runAnalysis();
});

// ── Helpers ────────────────────────────────────────────────────
function showError(el, msg) {
  el.textContent = msg;
  show(el);
}
function hideError(el) {
  el.textContent = '';
  hide(el);
}
function showWarning(el, msgs) {
  el.innerHTML = Array.isArray(msgs)
    ? msgs.map(m => `<div>⚠ ${m}</div>`).join('')
    : `<div>⚠ ${msgs}</div>`;
  show(el);
}
