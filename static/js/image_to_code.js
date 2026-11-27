/**
 * image_to_code.js  –  Module A: Flowchart Image → Python Code
 */

'use strict';

let selectedFile = null;
let generatedCode = '';

// Helper DOM functions
function getEl(id) {
  return document.getElementById(id);
}

function showEl(el) {
  if (el) el.classList.remove('hidden');
}

function hideEl(el) {
  if (el) el.classList.add('hidden');
}

// Global execution function (accessible via window.FlowAI.runAnalysis)
async function runAnalysis() {
  const analyzeBtn = getEl('analyze-btn');
  const fileInput = getEl('fileInput');

  const fileToUpload = selectedFile || (fileInput && fileInput.files && fileInput.files[0]);

  if (!fileToUpload) {
    const uploadError = getEl('upload-error');
    if (uploadError) {
      uploadError.textContent = 'Please select a flowchart image file first.';
      showEl(uploadError);
    }
    return;
  }

  const codeContainer = getEl('code-container');
  const codeActions = getEl('code-actions');
  const codeWarnings = getEl('code-warnings');
  const codeError = getEl('code-error');
  const recognizedSvgContainer = getEl('recognized-svg-container');
  const codeEmptyState = getEl('code-empty-state');
  const stageTracker = getEl('stage-tracker');
  const stageList = getEl('stage-list');
  const codeOutput = getEl('code-output');
  const syntaxStatus = getEl('syntax-status');
  const aiCard = getEl('ai-insights-card');

  hideEl(codeContainer);
  hideEl(codeActions);
  hideEl(codeWarnings);
  hideEl(codeError);
  hideEl(recognizedSvgContainer);
  hideEl(aiCard);
  showEl(codeEmptyState);

  if (codeEmptyState && codeEmptyState.querySelector('p')) {
    codeEmptyState.querySelector('p').textContent = 'Processing flowchart image…';
  }

  showEl(stageTracker);
  if (stageList) stageList.innerHTML = '';

  if (analyzeBtn) {
    analyzeBtn.disabled = true;
    analyzeBtn.classList.add('btn--loading');
    analyzeBtn.textContent = 'Analyzing…';
  }

  const formData = new FormData();
  formData.append('image', fileToUpload);

  try {
    const res = await fetch('/api/flowchart-to-code', {
      method: 'POST',
      body: formData,
    });

    const data = await res.json();

    if (data.stages && data.stages.length && window.FlowAI && window.FlowAI.renderStages) {
      window.FlowAI.renderStages(stageList, data.stages);
    }

    if (!data.success) {
      hideEl(codeEmptyState);
      if (codeError) {
        codeError.textContent = data.error || 'An unknown error occurred.';
        showEl(codeError);
      }
      return;
    }

    generatedCode = data.code || '';

    if (data.warnings && data.warnings.length && codeWarnings) {
      codeWarnings.innerHTML = data.warnings.map(w => `<div>⚠ ${w}</div>`).join('');
      showEl(codeWarnings);
    }

    if (syntaxStatus) {
      if (data.syntax_valid === false) {
        syntaxStatus.textContent = '⚠ Syntax issues detected';
        syntaxStatus.className = 'code-syntax-status code-syntax-status--invalid';
      } else {
        syntaxStatus.textContent = '✓ Valid Python';
        syntaxStatus.className = 'code-syntax-status code-syntax-status--valid';
      }
    }

    if (codeOutput && window.FlowAI && window.FlowAI.highlightPython) {
      codeOutput.innerHTML = window.FlowAI.highlightPython(generatedCode);
    } else if (codeOutput) {
      codeOutput.textContent = generatedCode;
    }

    hideEl(codeEmptyState);
    showEl(codeContainer);
    showEl(codeActions);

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

    const recognizedSvg = getEl('recognized-svg');
    if (data.svg && recognizedSvg) {
      recognizedSvg.innerHTML = data.svg;
      showEl(recognizedSvgContainer);
    }

  } catch (err) {
    hideEl(codeEmptyState);
    if (codeError) {
      codeError.textContent = `Network error: ${err.message}. Please check if the server is running.`;
      showEl(codeError);
    }
  } finally {
    if (analyzeBtn) {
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
}

// Bind window.FlowAI global object
if (!window.FlowAI) window.FlowAI = {};
window.FlowAI.runAnalysis = runAnalysis;

// File handling functions
function handleFileSelected(file) {
  const uploadError = getEl('upload-error');
  if (uploadError) hideEl(uploadError);

  const isImage = (file.type && file.type.startsWith('image/')) ||
                  /\.(png|jpg|jpeg|webp)$/i.test(file.name);

  if (!isImage) {
    if (uploadError) {
      uploadError.textContent = `Unsupported file type "${file.name}". Please upload a PNG, JPG, or JPEG image.`;
      showEl(uploadError);
    }
    return;
  }

  const maxBytes = 16 * 1024 * 1024;
  if (file.size > maxBytes) {
    if (uploadError) {
      uploadError.textContent = `File "${file.name}" is too large (${(file.size / 1024 / 1024).toFixed(1)} MB). Maximum allowed size is 16 MB.`;
      showEl(uploadError);
    }
    return;
  }

  selectedFile = file;

  const previewImg = getEl('preview-img');
  const previewName = getEl('preview-name');
  const dropzoneContent = getEl('dropzone-content');
  const previewContainer = getEl('preview-container');
  const analyzeBtn = getEl('analyze-btn');

  const reader = new FileReader();
  reader.onload = ev => {
    if (previewImg) previewImg.src = ev.target.result;
    if (previewName) previewName.textContent = file.name;
    hideEl(dropzoneContent);
    showEl(previewContainer);
    if (analyzeBtn) analyzeBtn.disabled = false;
  };
  reader.readAsDataURL(file);
}

function resetUpload() {
  selectedFile = null;
  const fileInput = getEl('fileInput');
  const previewImg = getEl('preview-img');
  const previewName = getEl('preview-name');
  const dropzoneContent = getEl('dropzone-content');
  const previewContainer = getEl('preview-container');
  const analyzeBtn = getEl('analyze-btn');
  const uploadError = getEl('upload-error');

  if (fileInput) fileInput.value = '';
  if (previewImg) previewImg.src = '';
  if (previewName) previewName.textContent = '';
  showEl(dropzoneContent);
  hideEl(previewContainer);
  if (analyzeBtn) analyzeBtn.disabled = true;
  if (uploadError) hideEl(uploadError);
}

// DOMContentLoaded safe event binding
document.addEventListener('DOMContentLoaded', () => {
  const dropzone = getEl('dropzone');
  const fileInput = getEl('fileInput');
  const clearImageBtn = getEl('clear-image-btn');
  const analyzeBtn = getEl('analyze-btn');
  const copyCodeBtn = getEl('copy-code-btn');
  const downloadCodeBtn = getEl('download-code-btn');
  const clearCodeBtn = getEl('clear-code-btn');
  const regenBtn = getEl('regen-btn');

  if (dropzone) {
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
      if (e.target.closest('#clear-image-btn')) return;
      if (e.target.closest('#browse-btn') || e.target.id === 'fileInput') return;
      if (!selectedFile && fileInput) fileInput.click();
    });
  }

  if (fileInput) {
    fileInput.addEventListener('change', () => {
      if (fileInput.files && fileInput.files[0]) {
        handleFileSelected(fileInput.files[0]);
      }
    });
  }

  if (clearImageBtn) {
    clearImageBtn.addEventListener('click', e => {
      e.stopPropagation();
      resetUpload();
    });
  }

  if (analyzeBtn) {
    analyzeBtn.addEventListener('click', runAnalysis);
  }

  if (copyCodeBtn) {
    copyCodeBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(generatedCode);
        const original = copyCodeBtn.textContent;
        copyCodeBtn.textContent = '✓ Copied!';
        setTimeout(() => { copyCodeBtn.textContent = original; }, 1500);
      } catch {
        const ta = document.createElement('textarea');
        ta.value = generatedCode;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
      }
    });
  }

  if (downloadCodeBtn) {
    downloadCodeBtn.addEventListener('click', () => {
      if (!generatedCode) return;
      const blob = new Blob([generatedCode], { type: 'text/x-python' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'flowchart_generated.py';
      a.click();
      URL.revokeObjectURL(url);
    });
  }

  if (clearCodeBtn) {
    clearCodeBtn.addEventListener('click', () => {
      hideEl(getEl('code-container'));
      hideEl(getEl('code-actions'));
      hideEl(getEl('code-warnings'));
      hideEl(getEl('code-error'));
      hideEl(getEl('stage-tracker'));
      hideEl(getEl('recognized-svg-container'));
      hideEl(getEl('ai-insights-card'));
      const codeEmptyState = getEl('code-empty-state');
      showEl(codeEmptyState);
      if (codeEmptyState && codeEmptyState.querySelector('p')) {
        codeEmptyState.querySelector('p').textContent =
          'Upload a flowchart image and click Analyze Flowchart to see the generated Python code here.';
      }
      generatedCode = '';
    });
  }

  if (regenBtn) {
    regenBtn.addEventListener('click', () => {
      if (selectedFile || (fileInput && fileInput.files[0])) runAnalysis();
    });
  }
});
