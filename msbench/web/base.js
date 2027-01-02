// What both pages do: the theme, and which servers are shown. Those that are turned off are in the address, so a link keeps them.
document.querySelector(".theme").addEventListener("click", () => {
  const light = document.documentElement.dataset.theme !== "midday";
  document.documentElement.dataset.theme = light ? "midday" : "midnight";
  try { localStorage.setItem("msb.theme", light ? "midday" : "midnight"); } catch {}
});
const hidden = new Set((new URLSearchParams(location.search).get("hide") ?? "").split(",").filter(Boolean));
const query = () => hidden.size ? `?hide=${[...hidden].map(encodeURIComponent).join(",")}` : "";
const keep = () => { try { history.replaceState(null, "", location.pathname + query() + location.hash); } catch {} };
/** Turns a server off or on, and says whether it did: one of them has to stay. */
function toggle(server, all) {
  if (hidden.has(server)) hidden.delete(server);
  else if (all.filter(other => !hidden.has(other)).length > 1) hidden.add(server);
  else return false;
  keep();
  return true;
}
/** Shows on each button whether its server is on. */
function press(buttons, all) {
  const last = all.filter(server => !hidden.has(server)).length < 2;
  for (const button of buttons) {
    const on = !hidden.has(button.dataset.toggle);
    button.ariaPressed = String(on);
    button.ariaDisabled = String(on && last);
    button.title = on && last ? "One server has to stay on" : on ? "Hide this server" : "Show this server";
  }
}
/** Fades the end of a row that goes on beyond it. */
function edges(row) {
  const look = () => {
    row.toggleAttribute("data-before", row.scrollLeft > 4);
    row.toggleAttribute("data-after", getComputedStyle(row).overflowX !== "visible" && row.scrollLeft + row.clientWidth < row.scrollWidth - 4);
  };
  row.addEventListener("scroll", look, {passive: true});
  new ResizeObserver(look).observe(row);
}
/** Moves a row that is wider than the page so that this one of it is in the middle. */
function bring(row, one) {
  const around = row.getBoundingClientRect(), its = one.getBoundingClientRect();
  if (row.scrollWidth > row.clientWidth) row.scrollLeft += its.left + its.width / 2 - around.left - around.width / 2;
}
