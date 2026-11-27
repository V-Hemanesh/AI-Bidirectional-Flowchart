/**
 * main.js  –  Shared utilities for all pages
 */

'use strict';

// ── Utility helpers ──────────────────────────────────────────────
function show(el) {
  if (el) el.classList.remove('hidden');
}
function hide(el) {
  if (el) el.classList.add('hidden');
}
function el(id) {
  return document.getElementById(id);
}

/**
 * Render stage-tracker items into the given list container.
 * @param {HTMLElement} listEl
 * @param {Array<{stage:string, status:string}>} stages
 */
function renderStages(listEl, stages) {
  if (!listEl || !stages) return;
  listEl.innerHTML = '';
  stages.forEach(s => {
    const item = document.createElement('div');
    item.className = `stage-item stage-item--${s.status}`;

    const icon = document.createElement('span');
    icon.className = 'stage-item__icon';
    if (s.status === 'done') {
      icon.textContent = '✓';
    } else if (s.status === 'processing') {
      icon.textContent = '↻';
    } else {
      icon.textContent = '○';
    }

    const label = document.createElement('span');
    label.textContent = s.stage;

    item.appendChild(icon);
    item.appendChild(label);
    listEl.appendChild(item);
  });
}

/**
 * Escape HTML special characters for safe injection.
 */
function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/**
 * Apply basic Python syntax highlighting to a plain-text code string.
 * Returns an HTML string safe for innerHTML.
 */
function highlightPython(code) {
  const keywords = ['def', 'if', 'elif', 'else', 'for', 'while', 'return',
                    'import', 'from', 'in', 'not', 'and', 'or', 'True', 'False',
                    'None', 'break', 'continue', 'pass', 'class', 'lambda',
                    'try', 'except', 'finally', 'with', 'as', 'yield', 'raise',
                    'global', 'nonlocal', 'del', 'assert', 'is'];

  let escaped = escapeHtml(code);

  // Comments (must come before strings to avoid overlap)
  escaped = escaped.replace(/(#[^\n]*)/g, '<span class="cmt">$1</span>');

  // Strings (triple and single quoted)
  escaped = escaped.replace(/("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')/g,
    '<span class="str">$1</span>');

  // Numbers
  escaped = escaped.replace(/\b(\d+\.?\d*)\b/g, '<span class="num">$1</span>');

  // Keywords (word boundary match)
  keywords.forEach(kw => {
    const re = new RegExp(`\\b(${kw})\\b`, 'g');
    escaped = escaped.replace(re, '<span class="kw">$1</span>');
  });

  // Built-in functions
  ['print', 'input', 'range', 'len', 'int', 'float', 'str', 'list', 'dict',
   'set', 'tuple', 'type', 'isinstance', 'enumerate', 'zip', 'map', 'filter',
   'sorted', 'reversed', 'max', 'min', 'sum', 'abs', 'open', 'main'].forEach(fn => {
    const re = new RegExp(`\\b(${fn})\\b(?=\\()`, 'g');
    escaped = escaped.replace(re, '<span class="fn">$1</span>');
  });

  return escaped;
}

// Expose globally
window.FlowAI = {
  show, hide, el, renderStages, escapeHtml, highlightPython,
};
