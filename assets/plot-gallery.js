(() => {
  const query = document.querySelector('#plot-filter');
  if (!query) return;
  const chooser = document.querySelector('#plot-geom');
  const count = document.querySelector('#plot-count');
  const cards = [...document.querySelectorAll('section.plot-entry')].map(section => {
    const layers = [...section.querySelectorAll(':scope > p:first-of-type code')].map(e => e.textContent);
    const text = (section.id + ' ' + section.textContent).toLowerCase().replace(/\s+/g, ' ');
    return {section, layers, text};
  });
  const options = [...new Set(cards.flatMap(c => c.layers))].sort();
  for (const value of options) chooser.add(new Option(value, value));
  function filter() {
    const tokens = query.value.trim().toLowerCase().split(/\s+/);
    let found = 0;
    for (const card of cards) {
      card.section.hidden = !(tokens.every(t => card.text.includes(t)) &&
        (!chooser.value || card.layers.includes(chooser.value)));
      if (!card.section.hidden) found++;
    }
    count.textContent = found === 0 ? 'No matches. Try another layer or clear the search.' :
      found + ' of ' + cards.length + ' figures';
  }
  function clear() { query.value = ''; chooser.value = ''; filter(); }
  query.addEventListener('input', filter);
  chooser.addEventListener('change', filter);
  document.querySelector('#plot-clear').addEventListener('click', () => { clear(); query.focus(); });
  window.addEventListener('hashchange', () => {
    const target = document.getElementById(location.hash.slice(1));
    if (target && target.hidden) { clear(); target.scrollIntoView(); }
  });
  filter();
})();
