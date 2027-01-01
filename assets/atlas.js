(() => {
  const box = document.querySelector('#atlas-search');
  if (!box) return;
  const entries = [...document.querySelectorAll('details.atlas-item')];
  const topic = document.querySelector('#artifact-topic');
  const route = document.querySelector('#artifact-route');
  const empty = document.querySelector('#artifact-empty');
  const normalize = value => value.toLowerCase().replace(/[-_/.]+/g,' ').replace(/\s+/g,' ').trim();
  const index = entries.map(entry => topic ? normalize(entry.textContent) : entry.textContent.toLowerCase());
  const count = document.querySelector('#atlas-count');
  function filter() {
    const terms = (topic ? normalize(box.value) : box.value.toLowerCase().trim()).split(/\s+/);
    let shown = 0;
    entries.forEach((entry, i) => {
      const category = (!topic?.value || entry.dataset.topic===topic.value) &&
                       (!route?.value || entry.dataset.route===route.value);
      entry.hidden = !category || !terms.every(term => index[i].includes(term));
      if (!entry.hidden) shown++;
    });
    count.textContent = shown + ' of ' + entries.length;
    if (empty) empty.hidden = shown !== 0;
  }
  function reset() {
    box.value = '';
    if (topic) topic.value = route.value = '';
    filter();
  }
  function reveal() {
    const id = location.hash.slice(1);
    const node = document.getElementById(id);
    if (!node) return;
    const item = node.closest('details.atlas-item');
    if (item) {
      if (!topic || item.hidden) reset();
      item.open = true;
      const section = node.closest('details.field-section');
      if (section) section.open = true;
      node.scrollIntoView({behavior:'instant', block:'start'});
    }
    if (node === box) box.focus();
  }
  topic?.addEventListener('change',filter);
  route?.addEventListener('change',filter);
  empty?.querySelector('button').addEventListener('click',()=>{reset();box.focus();});
  if (topic) {
    for (const entry of entries) entry.addEventListener('toggle',()=>{
      if (!entry.open || !box.value.trim()) return;
      const words = normalize(box.value).split(' ');
      for (const row of entry.querySelectorAll('dt')) {
        const field = normalize(row.textContent);
        if (words.every(w => field.includes(w) || normalize(entry.id).includes(w)) &&
            words.some(w => field.includes(w))) {
          const group = row.closest('.field-section');
          if (group) group.open=true;
        }
      }
    });
  }
  box.addEventListener('input', filter);
  box.addEventListener('keydown', event => {
    if (event.key !== 'Enter') return;
    event.preventDefault();
    const query = box.value.trim().toLowerCase().replace(/^mantra /, '');
    const visible = entries.filter(entry => !entry.hidden);
    if (topic && visible.length) {
      const exactDoc = visible.find(item => normalize(item.id.slice(4))===normalize(query));
      let target=exactDoc;
      const fields=visible.flatMap(item=>[...item.querySelectorAll('dt')]);
      const match=fields.find(row=>{
        const doc=normalize(row.closest('.artifact').id.slice(4));
        const field=normalize(row.textContent);
        return normalize(query)===field || normalize(query)===doc+' '+field;
      });
      target=target || match || visible[0];
      location.hash=target.id;
      reveal();
      return;
    }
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
