(() => {
  const root = document.getElementById("model-browser");
  const get = id => document.getElementById("lib-" + id);
  const normalize = s => s.toLowerCase().normalize("NFKD").replace(/\p{M}/gu, "")
    .replace(/[-_.\/]+/g, " ").replace(/\s+/g, " ").trim();
  const families = [...root.querySelectorAll(".lib-family")];
  const rows = [...root.querySelectorAll(".lib-entry")].map(el => ({
    el, family: el.parentElement.dataset.family, flags: el.dataset.flags.split(" "),
    text: normalize(el.parentElement.querySelector("h3").textContent + " " + el.dataset.search)
  }));
  function filter() {
    const tokens = normalize(get("search").value).split(" ");
    const family = get("family").value;
    const view = get("view").value;
    let visible = 0;
    for (const row of rows) {
      row.el.hidden = !!(family && family !== row.family || view && !row.flags.includes(view)
        || !tokens.every(t => row.text.includes(t)));
      if (!row.el.hidden) visible++;
    }
    for (const group of families)
      group.hidden = !group.querySelector(".lib-entry:not([hidden])");
    get("count").textContent = visible ? visible + " of " + rows.length + " examples"
      : "No matches. Try a shorter search or clear the filters.";
  }
  function clear() {
    for (const name of ["search", "family", "view"]) get(name).value = "";
    filter();
  }
  function reveal() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target || !root.contains(target)) return;
    const entry = target.closest(".lib-entry");
    if (!entry) return;
    if (entry.hidden) clear();
    for (let panel = target.closest("details"); panel; panel = panel.parentElement.closest("details"))
      panel.open = true;
    requestAnimationFrame(() => target.scrollIntoView({block: "start"}));
  }
  get("tools").hidden = false;
  get("tools").addEventListener("input", filter);
  get("reset").addEventListener("click", () => { clear(); get("search").focus(); });
  root.addEventListener("click", event => {
    const link = event.target.closest("a");
    if (link?.matches(".map-cell") && !event.metaKey && !event.ctrlKey && !event.shiftKey) {
      const row = document.getElementById(link.hash.slice(1));
      const view = link.closest(".lib-map");
      if (!row || !view.contains(row)) return;
      event.preventDefault();
      view.querySelector(".map-cell[aria-current]")?.removeAttribute("aria-current");
      link.setAttribute("aria-current","true");
      view.querySelector(".map-selected")?.classList.remove("map-selected");
      view.querySelector("thead tr").cells[link.parentElement.cellIndex].classList.add("map-selected");
      const read = view.querySelector(".map-read");
      read.replaceChildren(...Array.from(row.childNodes,node=>node.cloneNode(true)));
      if (read.getBoundingClientRect().top > window.innerHeight - 90)
        read.scrollIntoView({block:"nearest"});
      return;
    }
    if (link && link.hash && link.hash === location.hash) reveal();
  });
  if ("ResizeObserver" in window) {
    const widths = new ResizeObserver(entries => {
      for (const {target} of entries) {
        target.previousElementSibling.hidden = target.scrollWidth <= target.clientWidth;
      }
    });
    for (const table of root.querySelectorAll(".lib-scroll")) {
      const hint = document.createElement("p");
      hint.className = "lib-meta";
      hint.hidden = true;
      hint.textContent = "Scroll sideways to see all columns →";
      table.before(hint);
      widths.observe(table);
    }
  }
  for (const block of root.querySelectorAll("pre")) {
    const copy = document.createElement("button");
    copy.type = "button";
    copy.textContent = "Copy";
    copy.className = "lib-copy";
    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(block.textContent);
        copy.textContent = "Copied";
      } catch {
        const range = document.createRange();
        range.selectNodeContents(block);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        copy.textContent = "Selected";
      }
      setTimeout(() => { copy.textContent = "Copy"; }, 2000);
    });
    block.before(copy);
  }
  filter();
  window.addEventListener("hashchange", reveal);
  window.addEventListener("load", reveal);
  reveal();
})();
