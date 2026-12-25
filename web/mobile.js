"use strict";
// CopyPro phone page. Talks to CopyPro on the shop PC (core/mobile.py); every call carries the PIN.
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (n) => Number(n || 0).toLocaleString("en-US");
const SIM = "__sim__";
const store = {   // browser storage can be missing (private mode): everything still works, it just forgets
  get(k) { try { return localStorage.getItem(k); } catch (_) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (_) {} },
};

const ERR = {
  bad_pin: "الرمز غير صحيح", locked: "محاولات كثيرة خاطئة، انتظر دقيقة", net: "تعذّر الاتصال بالحاسبة. تأكد أن CopyPro مفتوح وأنك على نفس شبكة الواي فاي",
  printer_not_found: "الطابعة غير موجودة", bad_copies: "عدد النسخ غير صحيح", bad_page_range: "نطاق الصفحات غير صحيح",
  page_out_of_range: "رقم صفحة خارج الملف", duplex_not_supported: "الطابعة لا تطبع على الوجهين", paper_not_supported: "الطابعة لا تدعم هذا الورق",
  unsupported_type: "نوع الملف غير مدعوم", invalid_pdf: "الملف تالف", no_pages_selected: "لا توجد صفحات", file_not_found: "الملف غير موجود",
  file_too_big: "الملف كبير جداً", office_failed: "تعذّر تحويل ملف Office", internal: "خطأ داخلي",
};
const JOB = { queued: "بالانتظار", sending: "يُرسَل", in_queue: "في الطابور", printing: "يطبع", paused: "متوقف", completed: "اكتمل",
  error: "خطأ", cancelled: "أُلغي", attention: "يحتاج تدخل" };
const errText = (e) => ERR[e?.code] || e?.code || String(e);

let PIN = store.get("pin") || "";
let INFO = null, FILES = [], PRINTERS = [], TAB = "files", jobsTimer = null;

async function api(name, ...args) {
  let r, j;
  try {
    r = await fetch("/api/" + name, { method: "POST", headers: { "Content-Type": "application/json", "X-Pin": PIN }, body: JSON.stringify(args) });
    j = await r.json();
  } catch (_) { throw { code: "net" }; }
  if (j.error === "bad_pin" || j.error === "locked") { showPin(errText({ code: j.error })); throw { code: j.error, handled: true }; }
  if (!j.ok) throw { code: j.error, detail: j.detail };
  return j.data;
}
let toastTimer;
function toast(msg, err = false) {
  const el = $("#toast");
  el.textContent = msg;
  el.className = "toast" + (err ? " err" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 3500);
}
const fail = (e) => { if (!e?.handled) toast(errText(e), true); };

// ------------------------------------------------------------ PIN
function showPin(msg = "") {
  stopJobs();
  closeSheet();
  $("#tabs").classList.add("hidden");
  $("#view").innerHTML = `<form class="pin card" id="pinForm"><img src="icon.png" alt=""><h3>الاتصال بـ CopyPro</h3>
    <p class="dim">اكتب الرمز الظاهر في برنامج CopyPro على الحاسبة: الإعدادات ← الموبايل</p>
    <input type="tel" id="pinIn" inputmode="numeric" maxlength="6" autocomplete="one-time-code" placeholder="••••••" value="">
    ${msg ? `<p class="badge err">${esc(msg)}</p>` : ""}
    <button class="btn primary big">دخول</button></form>`;
  $("#pinIn").focus();
  $("#pinForm").onsubmit = async (e) => {
    e.preventDefault();
    PIN = $("#pinIn").value.trim();
    try { await start(); store.set("pin", PIN); } catch (err) { fail(err); }
  };
}

async function start() {
  INFO = await api("m_init");
  $("#simBadge").classList.toggle("hidden", !INFO.simulate);
  $("#tabs").classList.remove("hidden");
  go(TAB);
}

// ------------------------------------------------------------ tabs
function go(tab) {
  TAB = tab;
  $$("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === tab));
  stopJobs();
  (tab === "jobs" ? viewJobs : viewFiles)().catch(fail);
}
$("#tabs").onclick = (e) => { const b = e.target.closest("button"); if (b) go(b.dataset.tab); };

// ------------------------------------------------------------ files
async function viewFiles() {
  $("#view").innerHTML = `<section class="card"><h3>إرسال ملف للطباعة</h3>
    <div class="upload">
      <label><span><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h3l2-3h6l2 3h3v11H4zM12 10a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z"/></svg></span>تصوير<input type="file" id="upCam" accept="image/*" capture="environment"></label>
      <label><span><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 16V4M7 9l5-5 5 5M4 17v3h16v-3"/></svg></span>اختيار ملفات<input type="file" id="upFile" multiple
        accept=".pdf,.jpg,.jpeg,.png,.webp,.heic,.heif,.gif,.bmp,.tif,.tiff,.doc,.docx,.rtf,.odt,.txt,.xls,.xlsx,.csv,.ods,.ppt,.pptx,.pps,.ppsx,.odp,image/*,application/pdf"></label>
    </div><div id="upState" class="hidden"><small id="upTxt" class="dim"></small><div class="progress"><i id="upBar" style="width:0"></i></div></div></section>
    <section class="card"><h3>آخر الملفات</h3><div class="list" id="fileList"><div class="empty">…</div></div></section>`;
  for (const id of ["upCam", "upFile"]) $("#" + id).onchange = (e) => upload([...e.target.files]);
  await loadFiles();
}
async function loadFiles() {
  FILES = await api("files");
  const box = $("#fileList");
  if (!box) return;
  box.innerHTML = FILES.length ? FILES.slice(0, 40).map((f) => `<div class="it" data-f="${f.id}">
      <span class="kind ${f.kind}">${f.kind === "pdf" ? "PDF" : "صورة"}</span><span class="nm">${esc(f.name)}</span><small class="dim">${f.pages} ص</small></div>`).join("")
    : `<div class="empty">لا توجد ملفات بعد</div>`;
  box.onclick = (e) => { const it = e.target.closest("[data-f]"); if (it) openPrint(+it.dataset.f); };
}
const toB64 = (file) => new Promise((ok, bad) => {
  const r = new FileReader();
  r.onload = () => ok(String(r.result).split(",")[1] || "");
  r.onerror = () => bad({ code: "internal" });
  r.readAsDataURL(file);
});
async function upload(list) {
  if (!list.length) return;
  const st = $("#upState"), bar = $("#upBar"), txt = $("#upTxt");
  st.classList.remove("hidden");
  let last = null, ok = 0;
  for (const [i, f] of list.entries()) {
    txt.textContent = `يرسل ${i + 1} من ${list.length}: ${f.name}`;
    bar.style.width = `${Math.round((i / list.length) * 100)}%`;
    try {
      const r = await api("m_upload", f.name || "photo.jpg", await toB64(f));
      if (r.status === "error") { toast(`${f.name}: ${errText({ code: r.error })}`, true); continue; }
      if (r.status === "dup") toast(`«${f.name}» موجود مسبقاً`);
      last = r.file; ok++;
    } catch (e) { fail(e); if (e.code === "bad_pin" || e.code === "locked") return; }
  }
  bar.style.width = "100%";
  txt.textContent = `وصل ${ok} من ${list.length}`;
  setTimeout(() => st.classList.add("hidden"), 1500);
  await loadFiles().catch(fail);
  if (ok === 1 && last) openPrint(last.id);
}

// ------------------------------------------------------------ print sheet
const sheet = () => $("#sheet");
function closeSheet() { sheet().classList.add("hidden"); sheet().innerHTML = ""; }
const printerName = (n) => (n === SIM ? "محاكاة (حفظ PDF)" : n);
function jobPrice(s) {
  const P = INFO.prices, k = s.color ? "color" : "mono";
  return Math.round((s.one_sided * (+P[k + "1"] || 0) + s.two_sided * (+P[k + "2"] || 0)) / 250) * 250;
}
async function openPrint(fid) {
  let f;
  try { [f, PRINTERS] = await Promise.all([api("file_info", fid), api("printers")]); } catch (e) { return fail(e); }
  const usable = PRINTERS.filter((p) => p.sim || p.conn !== "virtual");
  const saved = JSON.parse(store.get("opts") || "{}");
  const def = usable.find((p) => p.default && !p.sim);
  const o = {
    printer: INFO.simulate || INFO.no_printers ? SIM : (usable.some((p) => p.name === saved.printer) ? saved.printer : (def || usable.find((p) => !p.sim) || usable[0]).name),
    copies: 1, color: !!saved.color, duplex: saved.duplex || "none", range: "all", range_text: "",
  };
  const opts = () => ({ printer: o.printer, files: [fid], paper: "A4", orientation: "auto", color: o.color, duplex: o.duplex,
    range: o.range, range_text: o.range_text, pages_list: [], copies: o.copies, collate: true, scale: "auto", separator: false });
  const seg = (key, items) => `<div class="seg" data-seg="${key}">${items.map(([v, l]) => `<button type="button" data-v="${v}" class="${String(o[key]) === String(v) ? "on" : ""}">${l}</button>`).join("")}</div>`;
  const s = sheet();
  s.innerHTML = `<div class="head"><button class="icon-btn" id="shClose" aria-label="إغلاق">✕</button><b>${esc(f.name)}</b></div>
    <div class="body" id="shBody">
      <div class="thumbs">${Array.from({ length: Math.min(f.pages, 12) }, (_, i) => `<img data-p="${i}" alt="">`).join("")}</div>
      <div class="summary"><span class="dim">الأوراق</span><b id="sSheets">—</b><span class="dim" id="sFaces"></span><span class="price"><span class="dim">السعر</span> <b id="sPrice">—</b></span></div>
      <p id="sErr" class="badge err hidden"></p>
      <label class="field"><span>الطابعة</span><select id="pPrinter">${usable.map((p) => `<option value="${esc(p.name)}" ${p.name === o.printer ? "selected" : ""}>${esc(printerName(p.name))}${p.state !== "ready" ? " — غير جاهزة" : ""}</option>`).join("")}</select></label>
      <div class="field"><span>عدد النسخ</span><div class="stepper"><button type="button" id="cMinus">−</button><b id="cN">1</b><button type="button" id="cPlus">+</button></div></div>
      <div class="field"><span>الألوان</span>${seg("color", [[false, "أبيض وأسود"], [true, "ملوّن"]])}</div>
      <div class="field"><span>الوجهين</span>${seg("duplex", [["none", "وجه واحد"], ["long", "وجهين"]])}</div>
      <div class="field"><span>الصفحات (${f.pages})</span>${seg("range", [["all", "الكل"], ["custom", "تحديد"]])}
        <input type="text" id="pRange" class="${o.range === "custom" ? "" : "hidden"}" inputmode="numeric" dir="ltr" placeholder="مثال: 1-3,5"></div>
      <div class="btn-row"><button class="btn" id="pPreview"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z"/></svg> معاينة</button><button class="btn primary" id="pSend" disabled><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 9V3h10v6M7 17H5a2 2 0 0 1-2-2v-4a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-2M7 14h10v7H7z"/></svg> اطبع</button></div>
    </div>`;
  s.classList.remove("hidden");
  s.scrollTop = 0;
  $("#shClose").onclick = closeSheet;
  $$(".thumbs img", s).forEach((img) => api("page_img", fid, +img.dataset.p, 220).then((src) => (img.src = src)).catch(() => img.remove()));

  let timer;
  const refresh = () => { clearTimeout(timer); timer = setTimeout(update, 200); };
  async function update() {
    const err = $("#sErr");
    try {
      const r = await api("summary", opts());
      $("#sSheets").textContent = fmt(r.sheets);
      $("#sFaces").textContent = `${fmt(r.faces)} وجه`;
      $("#sPrice").textContent = `${fmt(jobPrice(r))} ${INFO.prices.currency}`;
      err.classList.add("hidden");
      $("#pSend").disabled = false;
    } catch (e) {
      $("#sSheets").textContent = $("#sPrice").textContent = "—";
      $("#sFaces").textContent = "";
      err.textContent = errText(e);
      err.classList.remove("hidden");
      $("#pSend").disabled = true;
    }
  }
  async function checkCaps() {
    let caps = { duplex: true };
    try { caps = await api("printer_caps", o.printer); } catch (_) { /* unknown: leave it to the print call */ }
    const two = $('[data-seg="duplex"] [data-v="long"]');
    two.disabled = !caps.duplex;
    if (!caps.duplex && o.duplex !== "none") { o.duplex = "none"; $$('[data-seg="duplex"] button').forEach((b) => b.classList.toggle("on", b.dataset.v === "none")); }
  }
  $("#pPrinter").onchange = (e) => { o.printer = e.target.value; checkCaps().then(update); };
  $("#cMinus").onclick = () => { o.copies = Math.max(1, o.copies - 1); $("#cN").textContent = o.copies; refresh(); };
  $("#cPlus").onclick = () => { o.copies = Math.min(999, o.copies + 1); $("#cN").textContent = o.copies; refresh(); };
  $$("[data-seg]", s).forEach((g) => (g.onclick = (e) => {
    const b = e.target.closest("button"); if (!b || b.disabled) return;
    const key = g.dataset.seg;
    o[key] = key === "color" ? b.dataset.v === "true" : b.dataset.v;
    $$("button", g).forEach((x) => x.classList.toggle("on", x === b));
    if (key === "range") { $("#pRange").classList.toggle("hidden", o.range !== "custom"); if (o.range === "custom") $("#pRange").focus(); }
    refresh();
  }));
  $("#pRange").oninput = (e) => { o.range_text = e.target.value; refresh(); };
  $("#pPreview").onclick = () => showPreview(opts());
  $("#pSend").onclick = async () => {
    const btn = $("#pSend");
    btn.disabled = true;
    try {
      const r = await api("print", opts());
      store.set("opts", JSON.stringify({ printer: o.printer, color: o.color, duplex: o.duplex }));
      toast("أُرسلت للطباعة" + (r.warnings?.includes("printer_is_mono") ? " (الطابعة أبيض وأسود فقط)" : ""));
      closeSheet();
      go("jobs");
    } catch (e) { fail(e); btn.disabled = false; }
  };
  await checkCaps();
  update();
}

// one copy, laid out exactly like the printer gets it (same code as the PC)
async function showPreview(o) {
  let p;
  try { p = await api("preview", o); } catch (e) { return fail(e); }
  const body = $("#shBody");
  body.classList.add("hidden");   // the print form stays in the DOM, so «رجوع» keeps its choices
  const per = p.duplex ? 2 : 1;
  const box = document.createElement("div");
  box.className = "body";
  box.innerHTML = `<div class="btn-row" style="margin-bottom:12px"><button class="btn" id="pvBack">→ رجوع</button></div>
    <p class="dim">${fmt(p.sheets)} ورقة · ${fmt(p.faces)} وجه لكل نسخة</p>
    <div class="grid ${p.color ? "" : "mono"}">${Array.from({ length: p.faces }, (_, i) => `<figure><img data-pv="${i}" alt="">
      <figcaption>ورقة ${Math.floor(i / per) + 1}${p.duplex ? (i % 2 ? " · ظهر" : " · وجه") : ""}</figcaption></figure>`).join("")}</div>`;
  sheet().appendChild(box);
  sheet().scrollTop = 0;
  $("#pvBack").onclick = () => { box.remove(); body.classList.remove("hidden"); };
  const obs = new IntersectionObserver((ents) => {
    for (const en of ents) {
      if (!en.isIntersecting) continue;
      obs.unobserve(en.target);
      api("preview_img", +en.target.dataset.pv, 400).then((src) => (en.target.src = src)).catch(() => {});
    }
  }, { root: sheet(), rootMargin: "400px" });
  $$("img[data-pv]", box).forEach((img) => obs.observe(img));
}

// ------------------------------------------------------------ jobs
function stopJobs() { clearTimeout(jobsTimer); jobsTimer = null; }
async function viewJobs() {
  $("#view").innerHTML = `<section class="card"><h3>مهام الطباعة</h3><div id="jobList"><div class="empty">…</div></div></section>`;
  await drawJobs();
}
async function drawJobs() {
  stopJobs();
  if (TAB !== "jobs") return;
  let jobs;
  try { jobs = await api("jobs"); } catch (e) { fail(e); jobs = null; }
  const box = $("#jobList");
  if (!box) return;
  if (jobs) {
    box.innerHTML = jobs.length ? jobs.slice(0, 15).map((j) => {
      const live = !["completed", "error", "cancelled"].includes(j.state);
      const pct = j.total ? Math.round((j.done / j.total) * 100) : 0;
      const cls = { completed: "ok", error: "err", cancelled: "", paused: "warn", attention: "warn" }[j.state] ?? "";
      return `<div class="card job" data-j="${j.id}"><div class="row"><b class="grow" style="flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;unicode-bidi:plaintext;text-align:start">${esc(j.name)}</b><span class="badge ${cls}">${JOB[j.state] || j.state}</span></div>
        <div class="bar"><i style="width:${pct}%"></i></div>
        <small>${fmt(j.done)} / ${fmt(j.total)} ورقة · ${esc(printerName(j.printer))}${j.error ? ` · ${esc(ERR[j.error] || j.error)}` : ""}</small>
        <div class="btn-row">${live ? (j.state === "paused" ? `<button class="btn" data-a="resume">▶ استئناف</button>` : `<button class="btn" data-a="pause">⏸ إيقاف مؤقت</button>`) + `<button class="btn danger" data-a="cancel">إلغاء</button>`
          : `<button class="btn" data-a="reprint">⎙ اطبع مرة ثانية</button>`}</div></div>`;
    }).join("") : `<div class="empty">لا توجد مهام بعد</div>`;
  }
  box.onclick = async (e) => {
    const b = e.target.closest("[data-a]"); if (!b) return;
    const id = +b.closest("[data-j]").dataset.j, act = b.dataset.a;
    if (act === "cancel" && !confirm("إلغاء هذه المهمة؟")) return;
    b.disabled = true;
    try { await api("job_action", id, act, null); if (act === "reprint") toast("أُرسلت للطباعة"); } catch (err) { fail(err); }
    drawJobs();
  };
  jobsTimer = setTimeout(drawJobs, 2500);
}

// ------------------------------------------------------------ boot
if (PIN) start().catch((e) => (e.code === "net" ? (fail(e), showPin(errText(e))) : fail(e)));
else showPin();
