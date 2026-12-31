const root = document.documentElement;
const $ = (id) => document.getElementById(id);
const text = (pair) => pair[root.lang === "en" ? 1 : 0];

// The real tables of samples/temel/borc-raporu.task
const INVOICES = ["Fatura No", "Müşteri Kodu", "Tutar", "Son Ödeme", "Ödendi"];
const TOTALS = ["Müşteri Kodu", "Tutar"];
const ROWS = [
  ["F-201", "M1", "12.500,50", "17.10.2026", "hayır"], ["F-202", "M1", "3.000", "11.12.2026", "hayır"],
  ["F-203", "M2", "4.800", "21.11.2026", "hayır"], ["F-204", "M3", "950", "21.12.2026", "evet"],
  ["F-205", "M4", "700", "19.12.2026", "hayır"], ["F-206", "M5", "2.200", "26.11.2026", "hayır"],
  ["F-207", "M2", "1.500", "20.01.2027", "hayır"],
];
const SUMS = [["M1", "15.500,50"], ["M2", "6.300"], ["M4", "700"], ["M5", "2.200"]];
const SORTED = [SUMS[0], SUMS[1], SUMS[3], SUMS[2]];
const STEPS = [
  { columns: INVOICES, rows: ROWS, meaning: ["faturalar.xlsx açılır.", "Opens faturalar.xlsx, the invoices."], count: ["7 satır", "7 rows"] },
  { columns: INVOICES, rows: ROWS, gone: "F-204", meaning: ["Yalnızca ödenmemiş faturalar kalır.", "Keeps only the unpaid invoices."], count: ["7 satırdan 6'sı kaldı", "6 of 7 rows left"] },
  { columns: TOTALS, rows: SUMS, meaning: ["Her müşterinin borcu toplanır.", "Adds up what each customer owes."], count: ["4 müşteri", "4 customers"] },
  { columns: TOTALS, rows: SORTED, meaning: ["En yüksek borç en üste gelir.", "Puts the highest debt first."], count: ["4 müşteri", "4 customers"] },
  { columns: TOTALS, rows: SORTED, meaning: ["Sonuç borclar.xlsx dosyasına yazılır.", "Writes the result to borclar.xlsx."], count: ["Bu dosya zaten varsa önce size sorar.", "If the file already exists, it asks you first."] },
];

let current = 1;
function showStep(index) {
  current = index;
  const step = STEPS[index];
  document.querySelectorAll(".step").forEach((button, i) => {
    if (i === index) button.setAttribute("aria-current", "step");
    else button.removeAttribute("aria-current");
  });
  $("meaning").textContent = text(step.meaning);
  $("count").textContent = text(step.count);
  const table = document.createElement("table");
  const fill = (line, tag, values) => values.forEach((value, i) => {
    const cell = document.createElement(tag);
    cell.textContent = value;
    if (step.columns[i] === "Tutar") cell.className = "number";
    if (tag === "th") cell.scope = "col";
    line.append(cell);
  });
  fill(table.createTHead().insertRow(), "th", step.columns);
  const body = table.createTBody();
  step.rows.forEach((row) => {
    const line = body.insertRow();
    if (row[0] === step.gone) line.className = "gone";
    fill(line, "td", row);
  });
  $("sheet").replaceChildren(table);
  $("back").disabled = index === 0;
  $("next").disabled = index === STEPS.length - 1;
}
document.querySelectorAll(".step").forEach((button, i) => button.addEventListener("click", () => showStep(i)));
$("back").addEventListener("click", () => showStep(current - 1));
$("next").addEventListener("click", () => showStep(current + 1));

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
  showStep(current);
  showAnswer(false);
  if (remember) try { localStorage.setItem("language", language); } catch { /* private window */ }
}
document.querySelectorAll(".language button").forEach((b) => b.addEventListener("click", () => setLanguage(b.value, true)));
let saved = null;
try { saved = localStorage.getItem("language"); } catch { /* private window */ }
const asked = new URLSearchParams(location.search).get("lang") || saved || (navigator.language.startsWith("tr") ? "tr" : "en");
setLanguage(asked === "en" ? "en" : "tr", false);
