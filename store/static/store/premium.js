(() => {
  'use strict';
  const root = document.documentElement;
  const toggle = document.getElementById('theme-toggle');
  function updateTheme() {
    const dark = root.dataset.theme === 'dark';
    if (toggle) {
      toggle.setAttribute('aria-pressed', String(dark));
      toggle.setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme');
      toggle.title = dark ? 'Switch to light theme' : 'Switch to dark theme';
    }
  }
  updateTheme();
  if (toggle) toggle.addEventListener('click', () => {
    const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem('shoport-theme', next); } catch (_) {}
    updateTheme();
  });

  const catalog = document.getElementById('catalog');
  const form = document.getElementById('catalog-filter');
  const results = document.getElementById('catalog-results');
  const status = document.getElementById('catalog-status');
  if (!catalog || !form || !results || !status || !window.fetch || !window.DOMParser) return;
  let controller = null, timer = null, sequence = 0;
  let committed = new URL(location.href);
  const category = form.elements.namedItem('category');
  const query = form.elements.namedItem('q');
  const sort = form.elements.namedItem('sort');
  const pills = Array.from(catalog.querySelectorAll('[data-category]'));
  const endpoint = new URL(form.action, location.href);
  endpoint.hash = '';
  endpoint.search = '';

  function getURL() {
    const url = new URL(endpoint);
    if (category.value) url.searchParams.set('category', category.value);
    if (query.value.trim()) url.searchParams.set('q', query.value.trim());
    if (sort.value) url.searchParams.set('sort', sort.value);
    url.hash = 'catalog';
    return url;
  }
  function sync(url, updateQuery = true) {
    category.value = url.searchParams.get('category') || '';
    if (updateQuery) query.value = url.searchParams.get('q') || '';
    sort.value = url.searchParams.get('sort') || '';
    pills.forEach(pill => {
      const selected = pill.dataset.category === category.value;
      pill.classList.toggle('selected', selected);
      if (selected) pill.setAttribute('aria-current', 'true'); else pill.removeAttribute('aria-current');
      const target = new URL(url);
      if (pill.dataset.category) target.searchParams.set('category', pill.dataset.category);
      else target.searchParams.delete('category');
      target.hash = 'catalog';
      pill.href = target.href;
    });
  }
  function cancelScheduled() { clearTimeout(timer); timer = null; }
  async function load(url, mode = 'push', preserveInput = false) {
    cancelScheduled();
    const id = ++sequence;
    if (controller) controller.abort();
    controller = new AbortController();
    sync(url, !preserveInput);
    catalog.classList.add('is-loading');
    results.setAttribute('aria-busy', 'true');
    status.textContent = 'Updating collection…';
    const target = new URL(url); target.hash = '';
    try {
      const response = await fetch(target.href, {
        signal: controller.signal, credentials: 'same-origin',
        headers: {'Accept': 'text/html'}, cache: 'no-store'
      });
      if (!response.ok) throw new Error('Request failed');
      const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      const next = doc.getElementById('catalog-results');
      const nextStatus = doc.getElementById('catalog-status');
      if (!next || !nextStatus) throw new Error('Collection unavailable');
      if (id !== sequence) return;
      // Keep header, hero, controls, focus and scroll intact. Only replace product results.
      results.replaceChildren(...Array.from(next.children).map(child => document.importNode(child, true)));
      status.textContent = nextStatus.textContent;
      committed = new URL(url);
      if (mode === 'push' && location.href !== url.href) history.pushState(null, '', url.href);
      if (mode === 'replace') history.replaceState(null, '', url.href);
      results.classList.remove('results-enter');
      void results.offsetWidth;
      results.classList.add('results-enter');
    } catch (error) {
      if (error.name === 'AbortError' || id !== sequence) return;
      sync(committed);
      if (mode === 'none') history.replaceState(null, '', committed.href);
      status.textContent = 'Could not update the collection. Please try again.';
    } finally {
      if (id === sequence) {
        results.setAttribute('aria-busy', 'false');
        catalog.classList.remove('is-loading');
      }
    }
  }
  function plainClick(event) {
    return !event.defaultPrevented && event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey;
  }
  catalog.addEventListener('click', event => {
    const link = event.target.closest('a[data-category], #catalog-clear, a[data-clear]');
    if (!link || !plainClick(event)) return;
    event.preventDefault();
    if (link.hasAttribute('data-category')) {
      category.value = link.dataset.category;
    } else {
      category.value = ''; query.value = ''; sort.value = '';
    }
    load(getURL());
  });
  form.addEventListener('submit', event => {event.preventDefault(); load(getURL());});
  sort.addEventListener('change', () => load(getURL()));
  query.addEventListener('input', () => {
    cancelScheduled();
    // Abort an in-flight search immediately so a stale result cannot replace newer input.
    ++sequence; if(controller) controller.abort();
    timer = setTimeout(() => load(getURL(), 'replace', true), 280);
  });
  window.addEventListener('popstate', () => {
    const url = new URL(location.href);
    if (url.pathname === endpoint.pathname) load(url, 'none');
  });
  sync(committed);
})();
