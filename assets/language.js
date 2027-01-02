(() => {
  const index = document.querySelector('.language-index');
  if (!index) return;
  const search = index.querySelector('#language-search');
  const count = index.querySelector('#language-count');
  const empty = index.querySelector('#lang-empty');
  const groups = [...index.querySelectorAll('.lang-group')];
  const normalize = value => value.toLowerCase().replace(/[_.\s-]+/g,' ').trim();
  const entries = [...index.querySelectorAll('details.atlas-item')].map(node => ({
    node, title: normalize(node.querySelector('summary code').textContent),
    text: normalize(node.parentNode.querySelector('h3').textContent+' '+node.textContent)
  }));
  function filter() {
    const query = normalize(search.value);
    // Keep compound identifiers together. A search for log_positive should
    // skip entries where "log" and "positive" occur in unrelated fields.
    const terms = /[_.]/.test(search.value) ? [query] : query.split(' ');
    let n = 0;
    for (const entry of entries) {
      entry.node.hidden = !terms.every(term => entry.text.includes(term));
      if (!entry.node.hidden) ++n;
    }
    groups.forEach(g => g.hidden = !g.querySelector('details.atlas-item:not([hidden])'));
    count.textContent = n+' of '+entries.length;
    empty.hidden = n !== 0;
  }
  function reveal() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target || !index.contains(target)) return;
    if (target === search) { search.focus(); return; }
    if (target.hidden || target.closest('.lang-group')?.hidden || target.matches('h3')) {
      search.value = '';
      filter();
    }
    if (target.tagName === 'DETAILS') target.open = true;
    target.scrollIntoView({behavior:'instant',block:'start'});
  }
  empty.querySelector('button').addEventListener('click',() => {
    search.value=''; filter(); search.focus();
  });
  search.addEventListener('input', filter);
  search.addEventListener('keydown', event => {
    if (event.key !== 'Enter' || !search.value.trim()) return;
    event.preventDefault();
    const shown = entries.filter(e => !e.node.hidden);
    const query = normalize(search.value);
    const choice = shown.find(e=>e.title===query) || shown.find(e=>e.title.startsWith(query)) ||
      shown.find(e=>e.text.includes(query)) || shown[0];
    if (choice) {
      history.pushState(null, '', '#'+choice.node.id);
      reveal();
      choice.node.querySelector('summary').focus({preventScroll:true});
    }
  });
  index.querySelector('nav').addEventListener('click', () => { search.value=''; filter(); });
  window.addEventListener('hashchange',reveal);
  window.addEventListener('load',reveal);
  filter();
  reveal();
})();
