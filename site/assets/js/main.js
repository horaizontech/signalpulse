/* ═══════════════════════════════════════════════════════════════
   SIGNALPULSE — main.js
   Search, category filters, live timestamps, keyboard nav
═══════════════════════════════════════════════════════════════ */

(function () {
  'use strict';

  /* ── Live "Updated X ago" timestamps ──────────────────────── */
  function timeAgo(isoString) {
    if (!isoString) return '';
    const diff = Math.floor((Date.now() - new Date(isoString)) / 1000);
    if (diff < 60)   return `${diff}s ago`;
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400)return `${Math.floor(diff / 3600)}h ago`;
    return `${Math.floor(diff / 86400)}d ago`;
  }

  function updateTimestamps() {
    document.querySelectorAll('[data-timestamp]').forEach(el => {
      el.textContent = timeAgo(el.dataset.timestamp);
    });
  }

  updateTimestamps();
  setInterval(updateTimestamps, 30000);

  /* ── Category Filter (homepage) ───────────────────────────── */
  const filterBtns = document.querySelectorAll('.filter-btn');
  const signalCards = document.querySelectorAll('.signal-card[data-category]');

  filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const cat = btn.dataset.filter;

      filterBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      signalCards.forEach(card => {
        if (cat === 'all' || card.dataset.category === cat) {
          card.style.display = '';
        } else {
          card.style.display = 'none';
        }
      });
    });
  });

  /* ── Search Overlay ───────────────────────────────────────── */
  const overlay  = document.getElementById('search-overlay');
  const input    = document.getElementById('search-input');
  const results  = document.getElementById('search-results');
  const trigger  = document.querySelector('.search-trigger');

  let signalIndex = [];
  let selectedIdx = -1;

  // Load signal index
  fetch('/signals_index.json')
    .then(r => r.json())
    .then(data => { signalIndex = data; })
    .catch(() => { /* no index yet, search disabled */ });

  function openSearch() {
    if (!overlay) return;
    overlay.classList.add('open');
    if (input) { input.value = ''; input.focus(); }
    if (results) results.innerHTML = '';
    selectedIdx = -1;
  }

  function closeSearch() {
    if (!overlay) return;
    overlay.classList.remove('open');
  }

  if (trigger)  trigger.addEventListener('click', openSearch);
  if (overlay)  overlay.addEventListener('click', e => { if (e.target === overlay) closeSearch(); });

  // Keyboard shortcut: CMD+K / CTRL+K
  document.addEventListener('keydown', e => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'k') { e.preventDefault(); openSearch(); return; }
    if (e.key === 'Escape') { closeSearch(); return; }

    if (!overlay || !overlay.classList.contains('open')) return;

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      const items = results ? results.querySelectorAll('.search-result-item') : [];
      selectedIdx = Math.min(selectedIdx + 1, items.length - 1);
      items.forEach((el, i) => el.classList.toggle('selected', i === selectedIdx));
    }
    if (e.key === 'ArrowUp') {
      e.preventDefault();
      const items = results ? results.querySelectorAll('.search-result-item') : [];
      selectedIdx = Math.max(selectedIdx - 1, 0);
      items.forEach((el, i) => el.classList.toggle('selected', i === selectedIdx));
    }
    if (e.key === 'Enter') {
      const selected = results ? results.querySelector('.search-result-item.selected') : null;
      if (selected) selected.click();
    }
  });

  // Live search
  if (input) {
    input.addEventListener('input', () => {
      const q = input.value.trim().toLowerCase();
      if (!results) return;

      if (!q) { results.innerHTML = ''; return; }

      const hits = signalIndex
        .filter(s => s.title.toLowerCase().includes(q) || (s.category || '').toLowerCase().includes(q))
        .slice(0, 8);

      if (!hits.length) {
        results.innerHTML = '<div class="search-empty">No signals found</div>';
        return;
      }

      results.innerHTML = hits.map(s => `
        <div class="search-result-item" onclick="window.location='/signals/${s.id}/'">
          <span class="sr-score ${s.color}">${s.score}</span>
          <span class="sr-title">${s.title}</span>
          <span class="sr-cat">${s.category}</span>
        </div>
      `).join('');
    });
  }

  /* ── Signal card click navigation ────────────────────────── */
  document.querySelectorAll('.signal-card[data-slug]').forEach(card => {
    card.addEventListener('click', () => {
      window.location = `/signals/${card.dataset.slug}/`;
    });
  });

  /* ── Live signal count in header ─────────────────────────── */
  const countEl = document.getElementById('live-count');
  if (countEl && signalCards.length) {
    countEl.textContent = signalCards.length;
  }

})();
