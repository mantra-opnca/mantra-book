(() => {
  const box = document.querySelector('#atlas-search');
  if (!box) return;
  const entries = [...document.querySelectorAll('details.atlas-item')];
  const index = entries.map(entry => entry.textContent.toLowerCase());
  const count = document.querySelector('#atlas-count');
  function filter() {
    const terms = box.value.toLowerCase().trim().split(/\s+/);
    let shown = 0;
    entries.forEach((entry, i) => {
      entry.hidden = !terms.every(term => index[i].includes(term));
      if (!entry.hidden) shown++;
    });
    count.textContent = shown + ' of ' + entries.length;
  }
  function reveal() {
    const id = location.hash.slice(1);
    const node = document.getElementById(id);
    if (!node) return;
    const item = node.closest('details.atlas-item');
    if (item) {
      box.value = '';
      filter();
      item.open = true;
      node.scrollIntoView({behavior:'instant', block:'start'});
    }
    if (node === box) box.focus();
  }
  box.addEventListener('input', filter);
  box.addEventListener('keydown', event => {
    if (event.key !== 'Enter') return;
    event.preventDefault();
    const query = box.value.trim().toLowerCase().replace(/^mantra /, '');
    const visible = entries.filter(entry => !entry.hidden);
    const exact = visible.find(x => x.id === 'cmd-'+query.replaceAll(' ','-') || x.id === 'doc-'+query);
    const flag = query.match(/--[a-z0-9-]+/);
    const match = flag && visible.flatMap(entry => [...entry.querySelectorAll('dt')])
      .find(node => node.id.endsWith(flag[0]));
    const target = exact || match || visible[0];
    if (target) {
      location.hash = target.id;
      reveal();
    }
  });
  window.addEventListener('hashchange', reveal);
  window.addEventListener('load', reveal);
  filter();
  reveal();
})();
