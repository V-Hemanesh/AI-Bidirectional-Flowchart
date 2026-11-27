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
 * Uses a single-pass tokenizing regex to prevent nested HTML attribute replacement bugs.
 */
function highlightPython(code) {
  if (!code) return '';

  const keywords = new Set([
    'def', 'if', 'elif', 'else', 'for', 'while', 'return', 'import', 'from',
    'in', 'not', 'and', 'or', 'True', 'False', 'None', 'break', 'continue',
    'pass', 'class', 'lambda', 'try', 'except', 'finally', 'with', 'as', 'yield',
    'raise', 'global', 'nonlocal', 'del', 'assert', 'is'
  ]);

  const builtins = new Set([
    'print', 'input', 'range', 'len', 'int', 'float', 'str', 'list', 'dict',
    'set', 'tuple', 'type', 'isinstance', 'enumerate', 'zip', 'map', 'filter',
    'sorted', 'reversed', 'max', 'min', 'sum', 'abs', 'open', 'main'
  ]);

  const tokenRegex = /(#[^\n]*)|("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|\b([a-zA-Z_][a-zA-Z0-9_]*)\b|\b(\d+\.?\d*)\b|([^\s\w'"]+|\s+)/g;

  let result = '';
  let match;

  while ((match = tokenRegex.exec(code)) !== null) {
    const [full, comment, str, word, num] = match;
    if (comment !== undefined) {
      result += `<span class="cmt">${escapeHtml(comment)}</span>`;
    } else if (str !== undefined) {
      result += `<span class="str">${escapeHtml(str)}</span>`;
    } else if (word !== undefined) {
      if (keywords.has(word)) {
        result += `<span class="kw">${word}</span>`;
      } else if (builtins.has(word)) {
        result += `<span class="fn">${word}</span>`;
      } else {
        result += escapeHtml(word);
      }
    } else if (num !== undefined) {
      result += `<span class="num">${num}</span>`;
    } else {
      result += escapeHtml(full);
    }
  }

  return result;
}

// Expose globally
window.FlowAI = {
  show, hide, el, renderStages, escapeHtml, highlightPython,
};
