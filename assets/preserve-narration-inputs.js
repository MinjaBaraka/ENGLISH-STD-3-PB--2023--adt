/* The compiled word highlighter replaces a translated element's children.
 * Keep the actual answer fields, their values and their event listeners when
 * a legacy sentence contains both translated text and hydrated blank inputs.
 */
(() => {
  'use strict';
  const owners = new Map();
  const activeAttribute = 'data-tts-original-html';

  function positions(owner) {
    const result = [];
    let offset = 0;
    function visit(node) {
      if (node.nodeType === Node.TEXT_NODE) { offset += node.textContent.length; return; }
      if (node.matches?.('input.fitb-inline-input')) {
        result.push({node, offset, key: node.getAttribute('data-aria-id'), item: node.getAttribute('data-activity-item')});
        return;
      }
      for (const child of node.childNodes) visit(child);
    }
    visit(owner);
    return result;
  }

  function putAtTextOffset(owner, field) {
    const walker = document.createTreeWalker(owner, NodeFilter.SHOW_TEXT);
    let cursor = 0;
    let node;
    while ((node = walker.nextNode())) {
      const end = cursor + node.textContent.length;
      if (field.offset <= end) {
        const tail = node.splitText(Math.max(0, field.offset - cursor));
        tail.parentNode.insertBefore(field.node, tail);
        return;
      }
      cursor = end;
    }
    owner.appendChild(field.node);
  }

  function restoreTranslatedBlanks(owner, state) {
    // Switching reading mode replaces the sentence with its translated text,
    // including the original blank markers. Reuse the initialized controls so
    // their answers and runtime event listeners survive that replacement.
    const matches = [...owner.textContent.matchAll(/\[\[blank:([^\]]+)\]\]/g)];
    function boundary(offset) {
      const walker = document.createTreeWalker(owner, NodeFilter.SHOW_TEXT);
      let node;
      while ((node = walker.nextNode())) {
        if (offset <= node.textContent.length) return {node, offset};
        offset -= node.textContent.length;
      }
      return null;
    }
    let restored = false;
    // A playing sentence may already have split the marker into word spans.
    // DOM ranges handle both plain text and those split markers.
    for (const match of matches.reverse()) {
      const field = state.fields.find(field => field.item === match[1]);
      if (!field) continue;
      const start = boundary(match.index);
      const end = boundary(match.index + match[0].length);
      if (!start || !end) continue;
      const range = document.createRange();
      range.setStart(start.node, start.offset);
      range.setEnd(end.node, end.offset);
      range.deleteContents();
      range.insertNode(field.node);
      restored = true;
    }
    if (!restored) return;
    for (const span of owner.querySelectorAll('[data-word-index]')) {
      if (!span.textContent.trim()) span.replaceWith(...span.childNodes);
    }
    [...owner.querySelectorAll('[data-word-index]')].forEach((span,index) => {
      span.setAttribute('data-word-index',String(index));
    });
    if (owner.hasAttribute(activeAttribute)) {
      const original = owner.cloneNode(true);
      for (const span of original.querySelectorAll('[data-word-index]')) span.replaceWith(...span.childNodes);
      owner.setAttribute(activeAttribute, original.innerHTML);
    }
    state.fields = positions(owner);
  }

  function reconcile() {
    for (const field of document.querySelectorAll('#content input.fitb-inline-input')) {
      const owner = field.closest('[data-id]');
      if (!owner || owner.hasAttribute(activeAttribute)) continue;
      const prior = owners.get(owner);
      if (!prior?.playing) owners.set(owner, {fields: positions(owner), playing: false});
    }
    for (const [owner, state] of owners) {
      if (!owner.isConnected) { owners.delete(owner); continue; }
      restoreTranslatedBlanks(owner, state);
      if (owner.hasAttribute(activeAttribute)) {
        state.playing = true;
        for (const field of state.fields) {
          if (!owner.contains(field.node)) putAtTextOffset(owner, field);
        }
      } else if (state.playing) {
        for (const field of state.fields) {
          const recreated = [...owner.querySelectorAll('input.fitb-inline-input')]
            .find(node => node.getAttribute('data-aria-id') === field.key);
          if (recreated && recreated !== field.node) recreated.replaceWith(field.node);
        }
        state.playing = false;
      }
    }
  }
  new MutationObserver(reconcile).observe(document.documentElement, {
    childList: true, subtree: true, attributes: true, attributeFilter: [activeAttribute]
  });
  document.addEventListener('DOMContentLoaded', reconcile);
})();
