{
  const every = selector => [...document.querySelectorAll(selector)];
  const buttons = every("[data-toggle]"), all = [...new Set(buttons.map(button => button.dataset.toggle))], showAll = document.querySelector(".all");
  for (const server of hidden) if (!all.includes(server)) hidden.delete(server);
  if (all.every(server => hidden.has(server))) hidden.clear();

  // The links back to the list keep the choice too.
  const home = every(".back, .bar-top nav a, .tools .button");
  for (const link of home) link.dataset.to = link.getAttribute("href");

  /** Shows the servers that are on, with every bar as long as it is beside those. */
  function show() {
    press(buttons, all);
    showAll.hidden = !hidden.size;
    for (const part of every("[data-server]")) part.hidden = hidden.has(part.dataset.server);
    for (const note of every("[data-servers]")) note.hidden = note.dataset.servers.split(" ").every(server => hidden.has(server));
    for (const chart of every("[data-chart]")) {
      const lines = [...chart.querySelectorAll("[data-figures]")].map(line => [line, line.dataset.figures.split(" ").map(Number)]);
      const most = Number(chart.dataset.full) || Math.max(...lines.filter(([line]) => !line.hidden).map(([, figures]) => figures[2])) || 1;
      for (const [line, figures] of lines) ["--low", "--at", "--high"].forEach((name, at) => line.style.setProperty(name, figures[at] / most));
    }
    // The best figure of a row is the best of those that are shown.
    for (const row of every("tbody tr")) {
      const cells = [...row.querySelectorAll("[data-place]")].filter(cell => !cell.hidden), places = cells.map(cell => Number(cell.dataset.place));
      const best = Math.min(...places), differ = Math.max(...places) > best;
      for (const cell of cells) cell.classList.toggle("best", differ && Number(cell.dataset.place) === best);
    }
    for (const link of home) link.href = link.dataset.to.replace("#", `${query()}#`);
    draw();
  }
  for (const button of buttons) button.addEventListener("click", () => toggle(button.dataset.toggle, all) && show());
  showAll.addEventListener("click", () => {
    hidden.clear();
    keep();
    show();
  });

  for (const row of every(".tabs, .filter, .scroll")) edges(row);
  for (const list of every(".tabs")) {
    const tabs = [...list.children];
    const pick = tab => {
      for (const other of tabs) {
        other.ariaSelected = String(other === tab);
        other.tabIndex = other === tab ? 0 : -1;
        document.getElementById(other.getAttribute("aria-controls")).classList.toggle("on", other === tab);
      }
      bring(list, tab);
    };
    list.addEventListener("click", event => event.target.role === "tab" && pick(event.target));
    list.addEventListener("keydown", event => {
      const step = {ArrowRight: 1, ArrowLeft: -1}[event.key];
      if (!step) return;
      const next = tabs[(tabs.indexOf(event.target) + step + tabs.length) % tabs.length];
      pick(next);
      next.focus();
    });
  }

  // Where the reader is.
  const links = every(".rail nav a"), jump = document.querySelector(".jump select");
  const parts = links.map(link => document.getElementById(link.hash.slice(1)));
  let waiting = 0;
  const read = () => {
    waiting = 0;
    const end = innerHeight + scrollY >= document.documentElement.scrollHeight - 4;
    const at = end ? parts.length - 1 : Math.max(0, parts.findLastIndex(part => part.getBoundingClientRect().top < innerHeight * .35));
    links.forEach((link, number) => number === at ? link.setAttribute("aria-current", "true") : link.removeAttribute("aria-current"));
    jump.selectedIndex = at;
  };
  addEventListener("scroll", () => waiting ||= requestAnimationFrame(read), {passive: true});
  jump.addEventListener("change", () => location.hash = links[jump.selectedIndex].hash);

  // How the library fills: drawn for the width that there is, and for the servers that are on.
  const box = document.querySelector(".curve"), said = box && JSON.parse(document.getElementById("curve-data").textContent);
  const STEPS = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1200, 1800, 3600, 7200, 1e9];
  let drawn = null;
  function draw() {
    if (!box) return;
    const on = said.filter(server => !hidden.has(server.key)), wide = Math.max(280, box.clientWidth), high = wide < 560 ? 230 : 320;
    const end = Math.max(...on.map(server => server.points.at(-1)[0])) || 1, most = Math.max(...said.map(server => server.points.at(-1)[1])) || 1;
    const [left, right, top, bottom] = [48, 10, 12, 30];
    const x = seconds => left + seconds / end * (wide - left - right), y = count => high - bottom - count / most * (high - top - bottom);
    const step = STEPS.find(step => end / step <= wide / 80), svg = [];
    for (const share of [0, .25, .5, .75, 1]) {
      const at = y(most * share).toFixed(1);
      svg.push(`<line class="grid" x1="${left}" x2="${wide - right}" y1="${at}" y2="${at}"/><text x="${left - 9}" y="${Number(at) + 4}" text-anchor="end">${Math.round(most * share).toLocaleString("en")}</text>`);
    }
    for (let at = 0; at <= end; at += step) {
      svg.push(`<text x="${Math.min(x(at), wide - right - 12).toFixed(1)}" y="${high - 7}" text-anchor="middle">${step < 60 ? `${at} s` : `${at / 60} min`}</text>`);
    }
    for (const server of on) {
      let path = `M${x(0)},${y(0)}`;
      for (const [at, count] of server.points) path += `H${x(at).toFixed(1)}V${y(count).toFixed(1)}`;
      const [at, count] = server.points.at(-1), color = `var(--e${Number(server.color)})`;
      svg.push(`<path class="line" d="${path}" style="stroke:${color}"/><circle class="dot" cx="${x(at).toFixed(1)}" cy="${y(count).toFixed(1)}" r="4.5" style="fill:${color}"/>`);
    }
    const picture = box.querySelector("svg");
    picture.setAttribute("viewBox", `0 0 ${wide} ${high}`);
    picture.innerHTML = `${svg.join("")}<line id="cursor" y1="${top}" y2="${high - bottom}" visibility="hidden"/>`;
    drawn = {on, end, left, right, wide};
  }
  if (box) {
    const tip = document.getElementById("tip");
    box.addEventListener("pointermove", event => {
      const at = event.clientX - box.getBoundingClientRect().left, {on, end, left, right, wide} = drawn;
      const seconds = Math.max(0, Math.min(end, (at - left) / (wide - left - right) * end)), cursor = document.getElementById("cursor");
      cursor.setAttribute("x1", at);
      cursor.setAttribute("x2", at);
      cursor.setAttribute("visibility", "visible");
      tip.textContent = [`After ${seconds < 60 ? `${seconds.toFixed(1)} s` : `${Math.floor(seconds / 60)} min ${Math.round(seconds % 60)} s`}`,
        ...on.map(server => `${server.name}: ${(server.points.findLast(point => point[0] <= seconds)?.[1] ?? 0).toLocaleString("en")}`)].join("\n");
      tip.style.display = "block";
      tip.style.left = `${at > wide / 2 ? at - tip.offsetWidth - 16 : at + 16}px`;
    });
    box.addEventListener("pointerleave", () => {
      tip.style.display = "none";
      document.getElementById("cursor").setAttribute("visibility", "hidden");
    });
    addEventListener("resize", draw);
  }
  show();
  read();
}
