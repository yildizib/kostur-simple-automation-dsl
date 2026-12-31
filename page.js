const root = document.documentElement;
const $ = (id) => document.getElementById(id);
const text = (pair) => pair[root.lang === "en" ? 1 : 0];

// The demo: five real tasks (tasks.js), one tab each. It plays by itself until the visitor takes over.
const STEP_TIME = 3200;
const LAST_STEP_TIME = 4800;
const NUMBERS = ["Tutar", "gecikme"];
const demo = $("demo");
const demoTabs = $("demo-tabs");
let task = 0;
let current = 0;

const element = (tag, content, className) => {
  const made = document.createElement(tag);
  if (content !== undefined) made.textContent = content;
  if (className) made.className = className;
  return made;
};

function codeLine(tag, line, className) {
  const [, word, rest] = line.match(/^(Ask me|\S+)\s*([^]*)$/);
  const made = element(tag, undefined, className);
  made.append(element("b", word), " ", element("span", rest));
  return made;
}

function drawTask() {
  const shown = TASKS[task];
  const list = element("ol");
  shown.steps.forEach((step, i) => {
    const [first, ...fields] = step.code.split("\n");
    const button = codeLine("button", first, "step");
    button.type = "button";
    if (fields.length) button.append(element("span", fields.join("\n"), "fields"));
    button.addEventListener("click", () => showStep(i));
    const item = element("li");
    item.append(button);
    list.append(item);
  });
  $("file").replaceChildren(element("p", shown.title, "title"),
    ...shown.head.map((line) => codeLine("p", line)), list, ...shown.tail.map((line) => codeLine("p", line)));
  [...demoTabs.children].forEach((tab, i) => {
    tab.setAttribute("aria-selected", i === task);
    tab.tabIndex = i === task ? 0 : -1;
  });
  demo.setAttribute("aria-labelledby", demoTabs.children[task].id);
}

function drawTable(step) {
  const table = element("table");
  const fill = (line, tag, values) => values.forEach((value, i) => {
    const cell = element(tag, value);
    if (NUMBERS.includes(step.columns[i])) cell.classList.add("number");
    if (i >= (step.added ?? Infinity)) cell.classList.add("added");
    if (tag === "th") cell.scope = "col";
    line.append(cell);
  });
  fill(table.createTHead().insertRow(), "th", step.columns);
  const body = table.createTBody();
  step.rows.forEach((row, i) => {
    const line = body.insertRow();
    if (step.gone?.includes(i)) line.className = "gone";
    fill(line, "td", row);
  });
  const sheet = $("sheet");
  sheet.replaceChildren(table);
  sheet.scrollLeft = step.added ? sheet.scrollWidth : 0;
}

function showStep(index) {
  current = index;
  const step = TASKS[task].steps[index];
  $("file").querySelectorAll(".step").forEach((button, i) => {
    if (i === index) button.setAttribute("aria-current", "step");
    else button.removeAttribute("aria-current");
  });
  $("meaning").textContent = text(step.meaning);
  $("count").textContent = text(step.note);
  drawTable(step);
  $("back").disabled = task === 0 && index === 0;
  $("next").disabled = task === TASKS.length - 1 && index === TASKS[task].steps.length - 1;
}

function showTask(index, step = 0) {
  task = index;
  drawTask();
  showStep(step);
}

function move(by) {
  const next = current + by;
  if (next < 0) showTask(task - 1, TASKS[task - 1].steps.length - 1);
  else if (next < TASKS[task].steps.length) showStep(next);
  else showTask((task + 1) % TASKS.length);
}
$("back").addEventListener("click", () => move(-1));
$("next").addEventListener("click", () => move(1));

TASKS.forEach((each, i) => {
  const tab = element("button");
  tab.type = "button";
  tab.id = `demo-tab-${i}`;
  tab.setAttribute("role", "tab");
  tab.setAttribute("aria-controls", "demo");
  tab.append(...["tr", "en"].map((language, n) => element("span", each.name[n], language)));
  tab.addEventListener("click", () => showTask(i));
  tab.addEventListener("keydown", (event) => {
    const by = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!by) return;
    showTask((i + by + TASKS.length) % TASKS.length);
    demoTabs.children[task].focus();
  });
  demoTabs.append(tab);
});

// The tallest step sets the height, so that the page below never moves while the demo plays.
function holdHeight() {
  const [atTask, atStep] = [task, current];
  demo.style.minHeight = "";
  let tallest = 0;
  TASKS.forEach((each, i) => each.steps.forEach((_, n) => {
    showTask(i, n);
    tallest = Math.max(tallest, demo.offsetHeight);
  }));
  demo.style.minHeight = `${tallest}px`;
  showTask(atTask, atStep);
}

let playing = false;
let hovering = false;
let visible = false;
let timer;
function schedule() {
  clearTimeout(timer);
  if (!playing || hovering || !visible || document.hidden) return;
  const last = current === TASKS[task].steps.length - 1;
  timer = setTimeout(() => { move(1); schedule(); }, last ? LAST_STEP_TIME : STEP_TIME);
}
function setPlaying(on) {
  playing = on;
  $("spoken").setAttribute("aria-live", on ? "off" : "polite");
  $("play").textContent = text(on ? ["Durdur", "Pause"] : ["Oynat", "Play"]);
  schedule();
}
const stage = $("stage");
// A pointer resting on the demo holds it; a click, a key or a scroll inside it stops it until "Play" is pressed.
stage.addEventListener("pointerenter", (event) => { if (event.pointerType !== "touch") { hovering = true; schedule(); } });
stage.addEventListener("pointerleave", () => { hovering = false; schedule(); });
for (const kind of ["pointerdown", "keydown", "wheel"]) {
  stage.addEventListener(kind, (event) => {
    if (kind === "wheel" && Math.abs(event.deltaX) <= Math.abs(event.deltaY)) return;
    if (playing && !event.target.closest("#play")) setPlaying(false);
  }, { passive: true });
}
$("play").addEventListener("click", () => {
  hovering = false;
  setPlaying(!playing);
});
document.addEventListener("visibilitychange", schedule);
new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; schedule(); }, { threshold: .4 }).observe(demo);

const ANSWERS = {
  yes: ["Email: 2 taslak yazıldı. Aynı iki kişiye 7 gün içinde yeniden yazılmaz.", "2 drafts written. The same two people are not written to again within 7 days."],
  no: ["Hiçbir dosya yazılmadı, hiçbir şey gönderilmedi.", "No file was written and nothing was sent."],
};
let answered = null;
function showAnswer(fresh) {
  $("answer").textContent = answered ? text(ANSWERS[answered]) : "";
  $("stamp").hidden = answered !== "yes";
  $("stamp").classList.toggle("fresh", fresh);
}
for (const id of ["yes", "no"]) $(id).addEventListener("click", () => { answered = id; showAnswer(true); });

document.querySelectorAll("[data-tabs]").forEach((group) => {
  const tabs = [...group.querySelectorAll("[role=tab]")];
  const select = (chosen, focus) => tabs.forEach((tab) => {
    const on = tab === chosen;
    tab.setAttribute("aria-selected", on);
    tab.tabIndex = on ? 0 : -1;
    $(tab.getAttribute("aria-controls")).hidden = !on;
    if (on && focus) tab.focus();
  });
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => select(tab));
    tab.addEventListener("keydown", (event) => {
      const move = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (move) select(tabs[(i + move + tabs.length) % tabs.length], true);
    });
  });
  select(tabs[0]);
});

const COPY = [["Kopyala", "Copy"], ["Kopyalandı", "Copied"], ["Elle seçin", "Select it"]];
const copyButtons = [...document.querySelectorAll(".command")].map((box) => {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "copy";
  button.addEventListener("click", async () => {
    let done = COPY[1];
    try {
      const shown = [...box.querySelectorAll("pre")].find((pre) => pre.offsetParent);
      await navigator.clipboard.writeText(shown.textContent.trim());
    } catch { done = COPY[2]; }
    button.textContent = text(done);
    setTimeout(() => { button.textContent = text(COPY[0]); }, 1800);
  });
  box.append(button);
  return button;
});

function setLanguage(language, remember) {
  root.lang = language;
  document.title = text(["Koştur: okuyup onayladığınız otomasyon", "Koştur: automation you can read and approve"]);
  document.querySelectorAll(".language button").forEach((b) => b.setAttribute("aria-pressed", b.value === language));
  copyButtons.forEach((button) => { button.textContent = text(COPY[0]); });
  holdHeight();
  setPlaying(playing);
  showAnswer(false);
  if (remember) try { localStorage.setItem("language", language); } catch { /* private window */ }
}
document.querySelectorAll(".language button").forEach((b) => b.addEventListener("click", () => setLanguage(b.value, true)));
let saved = null;
try { saved = localStorage.getItem("language"); } catch { /* private window */ }
const asked = new URLSearchParams(location.search).get("lang") || saved || (navigator.language.startsWith("tr") ? "tr" : "en");
setLanguage(asked === "en" ? "en" : "tr", false);
document.fonts.ready.then(holdHeight);
let width = innerWidth;
addEventListener("resize", () => { if (innerWidth !== width) { width = innerWidth; holdHeight(); } });
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) setPlaying(true);
