{
  const {results, measures} = JSON.parse(document.getElementById("data").textContent);
  const at = id => document.getElementById(id);
  // Everything that comes from a result is set as text, never as markup.
  const make = (tag, set = {}, ...inside) => {
    const made = Object.assign(document.createElement(tag), set);
    made.append(...inside.filter(part => part !== null && part !== ""));
    return made;
  };
  const paint = server => `background-color:var(--s${Number(server.color)});box-shadow:inset 0 0 0 1px var(--e${Number(server.color)})`;
  const dot = server => make("i", {className: "dot", style: `${paint(server)};--tick:var(--t${Number(server.color)})`});
  const arrow = () => document.querySelector("#latest svg").cloneNode(true);
  const day = said => new Date(`${said}T12:00`).toLocaleDateString("en", {day: "numeric", month: "long", year: "numeric"});
  const rounds = result => `${result.rounds} round${result.rounds === 1 ? "" : "s"}`;
  const about = result => `${day(result.date)} · ${result.library} · ${rounds(result)}`;
  let shown = results[0], measure = "";

  function stage() {
    const box = at("shown");
    if (!shown) {
      box.replaceChildren(make("div", {className: "figure"}, make("h3", {textContent: "No results yet"}), make("p", {textContent: "The first one that's added shows up here."})));
      return;
    }
    const all = shown.servers.map(server => server.key), on = server => !hidden.has(server.key);
    if (!shown.servers.some(on)) hidden.clear();
    const has = measures.filter(one => shown.figures[one.name]), one = has.find(one => one.name === measure) ?? has[0];
    const meta = about(shown);
    const title = results.length < 2 ? make("strong", {textContent: shown.computer}) : make("select", {ariaLabel: "Which result to show", onchange: event => {
      shown = results[event.target.selectedIndex];
      stage();
    }}, ...results.map(result => make("option", {textContent: `${result.computer} · ${result.library} · ${rounds(result)}`, selected: result === shown})));
    const chips = shown.servers.map(server => {
      const chip = make("button", {type: "button", className: "chip", onclick: () => toggle(server.key, all) && stage()}, dot(server), server.name);
      chip.dataset.toggle = server.key;
      return chip;
    });
    press(chips, all);
    const top = make("div", {className: "stage-top"}, title, make("div", {className: "chips", role: "group", ariaLabel: "Servers to show"}, ...chips));
    const foot = make("div", {className: "stage-foot"}, make("span", {textContent: meta}), make("a", {href: shown.page + query()}, "Open the full report", arrow()));
    const focus = document.activeElement?.dataset;
    const back = focus?.toggle ? `[data-toggle="${CSS.escape(focus.toggle)}"]` : focus?.measure ? `[data-measure="${CSS.escape(focus.measure)}"]` : "";
    if (one) {
      measure = one.name;
      const figures = shown.figures[measure], seen = shown.servers.filter(on);
      const most = one.full || Math.max(...seen.map(server => figures[server.key]?.high ?? 0)) || 1;
      const bars = seen.map(server => {
        const figure = figures[server.key], row = make("li", {}, make("span", {className: "name", textContent: server.name, title: server.name}));
        if (!figure) {
          row.append(make("span", {className: "none", textContent: "No result"}));
          return row;
        }
        const plot = make("span", {className: "plot"}, make("i", {className: figure.odd ? "bar odd" : "bar", style: paint(server)}),
          figure.low < figure.high ? make("i", {className: "range"}) : null, make("b", {textContent: figure.shown}, figure.mark ? make("span", {className: "mark", textContent: figure.mark}) : null, figure.rate ? make("small", {textContent: ` ${figure.rate}`}) : null));
        for (const name of ["low", "median", "high"]) row.style.setProperty(`--${name === "median" ? "at" : name}`, figure[name] / most);
        row.append(plot, figure.apart ? make("span", {className: "tip", textContent: `Lowest to highest: ${figure.apart}`}) : "");
        return row;
      });
      const picks = has.map(other => {
        const pick = make("button", {type: "button", role: "tab", textContent: other.short, ariaSelected: String(other === one), onclick: () => {
          measure = other.name;
          stage();
        }});
        pick.dataset.measure = other.name;
        return pick;
      });
      box.replaceChildren(top, make("div", {className: "stage-body"}, make("div", {className: "picks", role: "tablist", ariaLabel: "What to compare"}, ...picks),
        make("div", {className: "figure"}, make("h3", {textContent: one.title}), make("p", {textContent: `${one.says} `}, make("span", {className: "together", textContent: one.better})),
          make("ul", {className: shown.servers.some(server => figures[server.key]?.rate) ? "bars rated" : "bars"}, ...bars),
          ...shown.footnotes[measure].filter(note => note.servers.some(server => !hidden.has(server))).map(note => make("p", {className: "foot", textContent: note.says})))), foot);
      edges(box.querySelector(".picks"));
      bring(box.querySelector(".picks"), box.querySelector(".picks [aria-selected=true]"));
    } else {
      box.replaceChildren(top, foot);
    }
    if (back) box.querySelector(back)?.focus({preventScroll: true});
    at("latest").href = results[0].page + query();
    for (const link of document.querySelectorAll(".list a")) link.href = link.dataset.page + query();
  }

  function list() {
    const words = at("words").value.toLowerCase().split(/\s+/).filter(Boolean);
    const found = results.filter(result => {
      const said = [result.computer, result.system, result.date, result.library, result.note, result.tests,
        ...result.servers.map(server => `${server.name} ${server.version}`)].join(" ").toLowerCase();
      return words.every(word => said.includes(word));
    });
    at("list").replaceChildren(...found.map(result => {
      const link = make("a", {className: "card", href: result.page + query()},
        make("span", {}, make("strong", {textContent: result.computer}),
          make("span", {className: "meta", textContent: about(result)}),
          result.tests === "all" ? null : make("span", {className: "meta", textContent: `Only these tests: ${result.tests}`}),
          result.note ? make("span", {className: "said", textContent: result.note}) : null),
        make("span", {className: "who"}, ...result.servers.map(server => make("span", {}, dot(server), server.name, make("small", {textContent: server.version})))),
        arrow());
      link.dataset.page = result.page;
      return make("li", {}, link);
    }));
    at("nothing").hidden = found.length > 0;
    at("nothing").textContent = results.length ? "Nothing matches that." : "There are none yet. Yours can be the first.";
  }

  at("find").hidden = results.length < 6;
  at("words").addEventListener("input", list);
  for (const button of document.querySelectorAll(".code button")) {
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.previousElementSibling.textContent);
        button.textContent = "Copied";
      } catch {
        getSelection().selectAllChildren(button.previousElementSibling);
      }
      setTimeout(() => button.textContent = "Copy", 1600);
    });
  }
  list();
  stage();
}
