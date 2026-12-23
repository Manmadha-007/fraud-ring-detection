const flight = {
  back: '<svg class="icon" data-flight="back" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12H3M11 4L3 12L11 20" stroke="currentColor" stroke-width="2.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  right:
    '<svg class="icon" data-flight="right" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12H21M13 4L21 12L13 20" stroke="currentColor" stroke-width="2.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  out: '<svg class="icon" data-flight="out" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19L19 5M5 5H19V19" stroke="currentColor" stroke-width="2.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>',
};
/** @param {string} id @returns {any} */
const el = (id) => document.getElementById(id);
/** @param {any} v */
const esc = (v) =>
  String(v)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
/** @param {number} n */
const money = (n) => "₹" + (n / 100).toLocaleString("en-IN", { minimumFractionDigits: 2 });
/** @param {number|null} p */
const pct = (p) => (p === null ? "Unavailable" : (100 * p).toFixed(1) + "%");
/** @param {string} id @param {()=>any} fn */
const on = (id, fn) => (el(id).onclick = () => Promise.resolve().then(fn).catch(fail));
/** @param {string} text @param {boolean} [error] */
function say(text, error = false) {
  el("notice").textContent = text;
  el("notice").className = error ? "error" : "";
}
/** @param {any} e */
function fail(e) {
  say(e.message || "Workspace unavailable. Retry.", true);
  el("notice").scrollIntoView({ block: "center" });
}
/** @param {string} h @param {string} body */
function table(h, body) {
  return (
    '<div class="scroll" tabindex="0"><table><thead><tr>' +
    h
      .split("|")
      .map((x) => "<th>" + x + "</th>")
      .join("") +
    "</tr></thead><tbody>" +
    body +
    "</tbody></table></div>"
  );
}
/** @param {any[]} rows @param {(v:any,j:number)=>string} f */
const render = (rows, f) => rows.map(f).join("");
let token = "",
  rid = "",
  model = "profile",
  threshold = 0,
  view = "strict",
  page = 0,
  sort = "rank",
  dir = 1,
  seq = 0;
/** @type {any} */
let cat;
/** @type {any} */
let run;
/** @type {any} */
let batch;
export {};
/** @param {string} path @param {any} [body] */
async function api(path, body) {
  const r = await fetch("/v1/review" + path, {
    method: body ? "POST" : "GET",
    headers: {
      "Content-Type": "application/json",
      "X-Ring": "local",
      ...(token && path.endsWith("/decisions") ? { Authorization: "Bearer " + token } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(15000),
  });
  const data = await r.json().catch(() => null);
  if (!r.ok)
    throw Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Request failed (" + r.status + "). Verify inputs and retry.",
    );
  return data;
}
on("unlock", () => {
  token = el("key").value.trim();
  el("key").value = "";
  el("role").textContent = token ? "Key loaded · verified on save" : "Local judge";
  el("access").open = false;
});
function clearKey() {
  token = "";
  el("key").value = "";
  el("role").textContent = "Local judge";
}
on("lock", clearKey);
on("signOut", async () => {
  clearKey();
  localStorage.setItem("threadturn.local-demo", "out");
  const response = await fetch("/v1/demo/logout", {
    method: "POST",
    headers: { "X-Demo": "local" },
    signal: AbortSignal.timeout(8000),
  });
  if (!response.ok) throw new Error("Could not confirm local sign-out.");
  location.replace("/#/cases");
});
window.addEventListener("storage", (event) => {
  if (event.key === "threadturn.local-demo" && event.newValue === "out") {
    clearKey();
    location.replace("/#/cases");
  }
});
async function recent() {
  el("history").innerHTML =
    '<option value="">Select a run</option>' +
    render(
      await api("/runs"),
      (r) =>
        `<option value="${r.id}">0${r.world} · ${r.mode} · ${r.created.slice(5, 19).replace("T", " ")} UTC · ${r.state}</option>`,
    );
  el("history").value = rid;
}
async function init() {
  cat = await api("/catalog");
  el("world").innerHTML = render(cat.worlds, (i) => `<option value="${i}">World 0${i}</option>`);
  el("mode").options[1].disabled = !cat.worker;
  el("run").disabled = !cat.worlds.length;
  say(
    cat.worlds.length
      ? "Replay verified · " +
          (cat.worker
            ? "Local worker installed. Integrity checked at run time."
            : "Local worker unavailable.")
      : "No verified replay. Check the local installation.",
    !cat.worlds.length,
  );
  await recent();
}
/** @param {string} [id] */
async function start(id) {
  seq++;
  el("work").hidden = true;
  el("history").disabled = el("run").disabled = true;
  try {
    say("Checking inputs and loading frozen models…");
    run = id
      ? await api("/runs/" + id)
      : await api("/runs", {
          id: crypto.randomUUID(),
          world: +el("world").value,
          mode: el("mode").value,
        });
    rid = run.id;
    while (run.state === "running") {
      say(
        "Running " +
          run.mode +
          " · World 0" +
          run.world +
          " · " +
          Math.max(0, Math.floor((Date.now() - Date.parse(run.created)) / 1000)) +
          " s elapsed",
      );
      await new Promise((r) => setTimeout(r, 600));
      run = await api("/runs/" + rid);
    }
    await recent();
    if (run.state !== "complete") throw Error(run.error || "Run incomplete. Retry.");
    el("world").value = run.world;
    el("mode").value = run.mode;
    await tab("strict");
  } finally {
    el("history").disabled = el("run").disabled = false;
  }
}
on("run", () => start());
el("history").onchange = () => {
  if (el("history").value) start(el("history").value).catch(fail);
};
/** @param {string} name */
async function tab(name) {
  view = name;
  model = view === "leads" ? "hub_profile" : "profile";
  for (const id of ["strict", "leads", "evaluation", "saved"])
    el(id).classList.toggle("active", view === id);
  el("model").innerHTML = render(
    Object.keys(cat.models).filter(
      (k) => view === "evaluation" || (k === "hub_profile") === (view === "leads"),
    ),
    (k) => `<option value="${k}">${cat.models[k]}</option>`,
  );
  el("model").value = model;
  for (const key of ["family", "status"]) {
    el(key).value = "";
    el(key).parentElement.hidden = ["evaluation", "saved"].includes(view);
  }
  el("status").value = "";
  el("cut").value = 0;
  el("cut").max = 1;
  document.querySelector(".filters")?.toggleAttribute("hidden", view === "saved");
  await refresh();
}
for (const id of ["strict", "leads", "evaluation", "saved"]) on(id, () => tab(id));
el("model").onchange = () => {
  el("cut").value = 0;
  el("cut").max = el("model").value === "expert" ? 100 : 1;
  refresh().catch(fail);
};
on("apply", () => refresh());
for (const id of ["family", "status"]) el(id).onchange = () => refresh().catch(fail);
const base = () => "/runs/" + rid;
async function refresh() {
  const n = ++seq;
  el("work").hidden = false;
  el("results").innerHTML = "Loading…";
  el("detail").hidden = true;
  el("results").hidden = false;
  model = el("model").value;
  threshold = Number(el("cut").value);
  page = 0;
  sort = "rank";
  dir = 1;
  const query = "?model=" + encodeURIComponent(model) + "&threshold=" + threshold;
  const result = await api(base() + "/alerts" + query + "&limit=200");
  if (seq !== n) return;
  batch = result;
  const c = batch.coverage;
  say(
    "World 0" +
      run.world +
      " · " +
      (run.mode === "live" ? "Local inference" : "Saved replay") +
      " · Complete in " +
      run.seconds.toFixed(2) +
      " s · Cutoff " +
      c.cutoff +
      " · Freeze " +
      c.version.slice(0, 12),
  );
  el("stats").innerHTML = render(
    [
      ["Active accounts", c.active],
      ["Payments", c.payments],
      ["Associations", c.associations],
      ["Strict groups", batch.strict],
      ["Distribution leads", batch.leads],
    ],
    (v) => `<div>${v[0]}<b>${v[1].toLocaleString()}</b></div>`,
  );
  if (view === "evaluation") {
    let d = await api(base() + "/evaluation" + query);
    if (n === seq) compare(d);
    return;
  }
  if (view === "saved") {
    const data = await api("/decisions?run=" + rid);
    if (n !== seq) return;
    el("results").innerHTML =
      "<h2>Decisions for this run</h2>" +
      (!data.length
        ? "No decisions recorded."
        : render(
            data,
            (d) =>
              `<div class="panel"><button id="d${d.id}">Reopen ${d.case_id.slice(0, 10)} ${flight.out}</button> · ${d.disposition} · ${d.created} · ${d.actor}<p>${esc(d.reason)}</p></div>`,
          ));
    for (const d of data) on("d" + d.id, () => snapshot(d.id));
    return;
  }
  list();
}
function list() {
  const rows = batch.items.filter(
    /** @param {any} v */ (v) =>
      (!el("family").value || v.family === el("family").value) &&
      (!el("status").value || v.status === el("status").value),
  );
  rows.sort(
    /** @param {any} a @param {any} b */ (a, b) => dir * (a[sort] - b[sort]) || a.rank - b.rank,
  );
  const part = rows.slice(page * 10, page * 10 + 10);
  el("results").innerHTML =
    `<h2>${view === "leads" ? "Collector leads" : "Ranked groups"} · ${rows.length}</h2><p class="note">${cat.models[model]} · ${view === "leads" ? "Single-core structural leads. Recipients are context only." : model === "expert" ? "Rule-based comparator for relay only." : model.startsWith("direct_") ? "Direct group priority." : "Mean of two highest core scores."} Scores are review priorities, not probabilities. Evidence restored from verified records.</p>` +
    (rows.length
      ? table(
          '<button id="rank">Rank ↕</button>|Case|Family|<button id="score">Score ↕</button>|Core|Context|Payments|<button id="amount">Flow ↕</button>|Minutes|Review',
          render(
            part,
            (r) =>
              `<tr><td>${r.rank}</td><td><button id="c${r.id}">${r.id.slice(0, 9)} ${flight.out}</button></td><td>${r.family}</td><td>${r.score.toFixed(4)}</td><td>${r.core}</td><td>${r.context}</td><td>${r.payments}</td><td>${money(r.amount)}</td><td>${r.minutes}</td><td><span class="pill">${r.status}</span></td></tr>`,
          ),
        ) +
        `<div class="flex" id="pager"><button id="prev">${flight.back} Previous</button>Page ${page + 1} of ${Math.ceil(rows.length / 10)}<button id="next">Next ${flight.right}</button></div>`
      : '<p class="panel">No matching alerts. Check family, status and cutoff. This does not establish the absence of fraud.</p>');
  if (!rows.length) return;
  el("prev").disabled = !page;
  el("next").disabled = (page + 1) * 10 >= rows.length;
  on("prev", () => {
    page--;
    list();
  });
  on("next", () => {
    page++;
    list();
  });
  for (const k of ["rank", "score", "amount"])
    on(k, () => {
      dir = sort === k ? -dir : 1;
      sort = k;
      page = 0;
      list();
    });
  for (const r of part) on("c" + r.id, () => openCase(r));
}
/** @param {any} d */
function compare(d) {
  el("results").innerHTML =
    `<h2>Development evaluation · 0${run.world}</h2><p>Exploratory cutoff ${threshold} · ${cat.models[model]} · One-to-one matching against all episodes. Thresholds leave the stored policy unchanged.</p>
 ${table("Alerts|Matched|Missed|Precision|Recall|F1|Benign core", `<tr>${render([d.alerts, d.hits, d.missed, pct(d.precision), pct(d.recall), pct(d.f1), d.benign], (x) => "<td>" + x + "</td>")}</tr>`)}
 <p>Family recovery · ${render(Object.entries(d.families), (v) => v[0] + " " + v[1].join("/") + " &nbsp; ")}</p><p>Benign exposure by overlapping cohort · ${render(Object.entries(d.cohorts), (v) => esc(v[0]) + " " + v[1] + " &nbsp; ")}</p>
 <h3>Queue capacity · up to 25 per method</h3><p>Shared strict discovery except the relay formula and separate collector queue. Do not combine workloads.</p>
 ${table(
   "Method|Reviews|Hits|Benign core",
   render(
     Object.entries(d.comparison),
     ([k, v]) =>
       `<tr><td>${cat.models[k]}</td><td>${v.alerts}</td><td>${v.hits}</td><td>${v.benign}</td></tr>`,
   ),
 )}
 <h3>Account ranking · 150 flags per method</h3><p>Eligible confusion counts after ranking all active accounts. Historical AP comes from frozen evaluation aggregates.</p>
 ${table(
   "Method|AP|ROC AUC|TP|FP|FN|TN|Settlement FP|Test AP|Shift AP",
   render(
     Object.entries(d.accounts),
     ([k, v]) =>
       `<tr>${render([cat.models[k], pct(v.ap), pct(v.roc), v.tp, v.fp, v.fn, v.tn, v.settlement, pct(d.benchmark.test[k].ap), pct(d.benchmark.shift[k].ap)], (x) => "<td>" + x + "</td>")}</tr>`,
   ),
 )}`;
}
/** @param {string} id */
async function snapshot(id) {
  const n = ++seq;
  const d = await api("/decisions/" + id);
  if (seq !== n) return;
  const s = d.snapshot;
  detail(s.case, s.selection, s.model, s.threshold, [d], true);
}
/** @param {any} r */
async function openCase(r) {
  const n = ++seq;
  const d = await api(base() + "/cases/" + r.id);
  if (seq === n) detail(d.case, r, model, threshold, d.decisions, false);
}
/** @param {any} c @param {any} r @param {string} method @param {number} limit @param {any[]} decisions @param {boolean} archived */
function detail(c, r, method, limit, decisions, archived) {
  const f = c.features,
    k =
      method.startsWith("direct_") || method === "expert" ? "profile" : method.replace("hub_", "");
  const sorted = Object.keys(c.accounts).sort(
    (a, b) => c.accounts[b][k] - c.accounts[a][k] || a.localeCompare(b),
  );
  el("results").hidden = true;
  el("detail").hidden = false;
  el("detail").innerHTML = `<button id="back">${flight.back} Back to results</button>
 <p class="note">${archived ? "ORIGINAL DECISION SNAPSHOT" : "CURRENT RUN"} · ${cat.models[method]} · Rank ${r.rank} · Score ${r.score.toFixed(5)} · Minimum ${limit}</p>
 <h2>Case ${c.id.slice(0, 10)} &nbsp; / &nbsp; ${c.family}</h2>
 <div class="grid"><div class="panel"><h3>Money movement</h3>
 <div class="flex compact"><button id="minus" aria-label="Zoom out">−</button><button id="plus" aria-label="Zoom in">+</button><button id="reset">Reset</button><label>Witnesses <span id="step"></span><input type="range" id="time" min="1" max="${r.payments}" value="${r.payments}"></label><button id="relations">Show links</button></div>
 <svg id="graph" aria-label="Directed transfers. Equivalent ledger below." viewBox="0 0 700 420"></svg>
 <p class="note">● Green core · ○ Context · Ochre hub · → Payment · Dashed association · Square exit or reference. IDs abbreviated.</p>
 <div id="inspect" role="status">Select an account or payment, or drag to pan.</div></div>
 <div><div class="panel"><small>WITNESS RECORD</small><h3>${money(c.total)} gross flow</h3>
 <p>${r.payments} events over ${r.minutes} minutes · ${r.core} core · ${r.context} context</p>
 <p>${c.family === "relay" ? "Several linked transfers converge through intermediaries." : c.family === "cycle" ? "Dated transfers form a return path." : "Single-core distribution lead. Recipients are contextual only."}</p>
 <p>Core timing · mean observed lag ${f.temporal_lag.toFixed(1)} min. ${pct(f.temporal_fast)} of measured lags within 15 min.</p>
 <small>CHECK A SETTLEMENT EXPLANATION</small><p>${pct(f.history_reused)} of transfer links seen on prior days. All links appeared together on ${f.history_common} prior day(s). Repeated routes can reflect routine settlement. Verify invoices, purpose and reconciliation independently.</p>
 <p class="warn">Business purpose unverified. No conclusion about intent. Device coverage ${pct(f.links_seen)} of core accounts.</p></div></div></div>
 <h3>Transfer ledger · UTC</h3><p class="note">Select a payment to highlight it. Gross flow can count the same money on successive legs.</p>
 ${table(
   "Time|Witness|From|To|Amount|Role",
   render(
     c.transactions,
     (t, j) =>
       `<tr id="row${j}"><td>${t.occurred_at}</td><td><button id="tx${j}">${t.id}</button></td><td>${t.sender}</td><td>${t.receiver || "External exit"}</td><td>${money(t.amount_paise)}</td><td>${t.kind}</td></tr>`,
   ),
 )}
 <h3>Core accounts · ${cat.models[k]}</h3>
 <p>${k === method ? "Top two contribute equally to the group priority." : method === "hub_profile" ? "Collector score only." : "Graph scores are context for this method, not direct model attributions."}</p>
 ${table(
   "Account|Role|Member priority|GraphSAGE|Weighted|Logistic",
   render(
     sorted,
     (a, j) =>
       `<tr><td><button id="member${j}">${a}</button></td><td>${a === c.hub ? "Hub" : "Core"}${j < 2 && k === method ? " · top two" : ""}</td>${render([k, "profile", "weighted", "logistic"], (name) => "<td>" + c.accounts[a][name].toFixed(5) + "</td>")}</tr>`,
   ),
 )}
 <p>Context only · ${c.context.join(" · ") || "None"}</p>
 <details><summary>Generated associations · ${c.links.length}</summary><p>Observed at or before cutoff. A common reference cannot establish common ownership.</p>${table(
   "Type|Account|Reference|UTC|Quality|Valid until",
   render(
     c.links,
     (e) =>
       `<tr><td>${e.kind}</td><td>${e.account}</td><td>${e.reference}</td><td>${e.occurred_at}</td><td>${e.quality}</td><td>${e.valid_until || "Unknown"}</td></tr>`,
   ),
 )}</details>
 <details><summary>Score and evidence provenance</summary><p class="mono">Run ${rid} · ${run.mode} · ${batch.coverage.cutoff} · ${batch.coverage.schema} · freeze ${batch.coverage.version} · case ${c.id}</p>${render(Object.entries(c.scores), ([key, value]) => "<p>" + cat.models[key] + " · " + value.toFixed(6) + "</p>")}</details>
 <div class="panel"><h3>Investigator record</h3>${render(decisions, (d) => `<p>${d.created} · ${d.actor} · <b>${d.disposition}</b><br>${esc(d.reason)}</p>`)}
 ${archived ? "<p>Historical review · read only</p>" : '<label>Decision<select id="choice"><option value="inconclusive">Inconclusive</option><option value="escalate">Confirm for further review</option><option value="dismiss">Dismiss</option></select></label><label>Reason · synthetic details only<textarea id="reason" maxlength="500" rows="3"></textarea></label><button class="primary" id="save">Record decision ' + flight.right + '</button><p id="feedback" role="status">Local investigator key required. Decisions are append-only.</p>'}</div>`;
  on("back", () => refresh());
  if (!archived)
    on("save", async () => {
      const reason = el("reason").value.trim();
      if (!token || reason.length < 3) {
        el("feedback").textContent =
          "Enter an investigator key above and a reason of at least three characters.";
        return;
      }
      el("save").disabled = true;
      try {
        const res = await api(base() + "/cases/" + c.id + "/decisions", {
          id: crypto.randomUUID(),
          model: method,
          threshold: limit,
          disposition: el("choice").value,
          reason,
        });
        await snapshot(res.id);
      } catch (e) {
        el("feedback").textContent = "Could not confirm save. Check history before retrying.";
        el("save").disabled = false;
        throw e;
      }
    });
  graph(c, sorted);
  el("back").focus();
  el("back").scrollIntoView({ block: "start" });
}
/** @param {any} c @param {string[]} sorted */
function graph(c, sorted) {
  const svg = el("graph"),
    tx = c.transactions;
  let zoom = 1,
    x = 0,
    y = 0,
    links = false,
    selected = "",
    edge = -1;
  /** @type {Record<string,[number,number]>} */
  const pos = {};
  /** @param {string[]} ids @param {number} left */
  function column(ids, left) {
    ids.forEach((a, j) => (pos[a] = [left, ((j + 1) * 420) / (ids.length + 1)]));
  }
  const exit = tx.some(/** @param {any} t */ (t) => !t.receiver);
  const ids = Array.from(new Set(/** @type {string[]} */ ([...c.core, ...c.context])));
  if (c.family === "cycle") {
    ids.sort(
      (a, b) =>
        tx.findIndex(/** @param {any} t */ (t) => t.sender === a) -
        tx.findIndex(/** @param {any} t */ (t) => t.sender === b),
    );
    ids.forEach(
      (a, j) =>
        (pos[a] = [
          345 + 225 * Math.cos((2 * Math.PI * j) / ids.length),
          210 + 163 * Math.sin((2 * Math.PI * j) / ids.length),
        ]),
    );
  } else if (c.family === "distribution") {
    column([c.hub], 95);
    column(c.context, 510);
  } else {
    /** @type {Record<string,number>} */
    const level = { [c.hub]: 0 };
    for (let n = 0; n < ids.length; n++)
      for (const t of tx) {
        if (t.receiver && level[t.receiver] !== undefined && level[t.sender] === undefined)
          level[t.sender] = (level[t.receiver] ?? 0) + 1;
      }
    const depth = Math.max(1, ...Object.values(level));
    const order = [...c.context];
    for (let n = 0; n < depth; n++)
      for (const a of [...order])
        for (const t of tx) {
          if (t.sender === a && t.receiver && !order.includes(t.receiver)) order.push(t.receiver);
        }
    for (const a of ids) if (!order.includes(a)) order.push(a);
    for (let n = 1; n <= depth; n++)
      column(
        order.filter((a) => (level[a] ?? depth) === n),
        530 - (n * 470) / depth,
      );

    column([c.hub], 530);
  }
  if (exit) pos["Exit"] = [650, 210];
  /** @param {string} a */
  function inspect(a) {
    selected = a;
    edge = -1;
    el("inspect").textContent =
      a +
      " · " +
      (a === "Exit"
        ? "External exit"
        : c.accounts[a]
          ? "Core · GraphSAGE " + c.accounts[a].profile.toFixed(5)
          : "Context only");
    draw();
  }
  /** @param {number} j */
  function highlight(j) {
    edge = j;
    selected = "";
    const t = tx[j];
    el("time").value = Math.max(j + 1, +el("time").value);
    el("inspect").textContent = t.id + " · " + money(t.amount_paise) + " · " + t.occurred_at;
    draw();
  }
  function transform() {
    el("plane").setAttribute(
      "transform",
      `translate(${350 + x} ${210 + y}) scale(${zoom}) translate(-350 -210)`,
    );
  }
  function draw() {
    const n = +el("time").value;
    el("step").textContent = n + " / " + tx.length;
    let s =
      '<defs><marker id="arrow" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="#47756f"/></marker></defs><g id="plane">';
    for (let j = 0; j < tx.length; j++) {
      const t = tx[j],
        b = t.receiver || "Exit",
        a = t.sender,
        active = edge === j || selected === a || selected === b;
      el("row" + j).classList.toggle("selected", active);
      el("row" + j).hidden = j >= n;
      if (j >= n) continue;
      const [u, v] = pos[a] || [40, 40],
        [w, h] = pos[b] || [600, 210],
        len = Math.hypot(w - u, h - v) || 1;
      const dx = (w - u) / len,
        dy = (h - v) / len;
      s += `<path data-e="${j}" d="M${u + dx * 19} ${v + dy * 19} Q${(u + w) / 2 - dy * 12} ${(v + h) / 2 + dx * 12} ${w - dx * 23} ${h - dy * 23}" fill="none" stroke="${active ? "#b74b16" : "#66948e"}" stroke-width="${active ? 4 : 2.6}" marker-end="url(#arrow)"><title>${money(t.amount_paise)} · ${t.id}</title></path>`;
    }
    if (links) {
      const refs = Array.from(
        new Set(/** @type {string[]} */ (c.links.map(/** @param {any} e */ (e) => e.reference))),
      );
      const shown = refs
        .filter(
          (a) =>
            new Set(
              c.links
                .filter(/** @param {any} e */ (e) => e.reference === a)
                .map(/** @param {any} e */ (e) => e.account),
            ).size > 1,
        )
        .slice(0, 5);
      shown.forEach((a, j) => {
        const z = 40 + j * 74;
        for (const e of c.links)
          if (e.reference === a && pos[e.account]) {
            const [u, v] = pos[e.account] || [0, 0];
            s += `<path d="M${u} ${v}L430 ${z}" stroke="#905999" stroke-dasharray="5 5"/><rect x="422" y="${z - 8}" width="16" height="16" fill="#905999"><title>${e.kind} ${a}</title></rect>`;
          }
      });
      if (!selected && edge < 0)
        el("inspect").textContent = shown.length
          ? "Shared references shown (up to five). Full list below."
          : "No shared reference observed in this case.";
    }
    for (const [a, [u, v]] of Object.entries(pos)) {
      const fill = a === c.hub ? "#945016" : c.accounts[a] ? "#08655a" : "white";
      s += `<g data-a="${a}" transform="translate(${u} ${v})"><title>${a}</title>${a === "Exit" ? '<rect x="-17" y="-17" width="34" height="34" fill="#dae3df"/>' : `<circle r="18" fill="${fill}" stroke="${selected === a ? "#ef8713" : "#25474c"}" stroke-width="${selected === a ? 5 : 1.5}"/>`}<text text-anchor="middle" y="4" fill="${fill === "white" ? "#142e34" : "white"}">${a.slice(0, 4)}</text></g>`;
    }
    svg.innerHTML = s + "</g>";
    transform();
  }
  /** @type {number[]|null} */
  let drag = null;
  svg.onpointerdown = /** @param {PointerEvent} e */ (e) => {
    if (e.target === svg) {
      drag = [e.clientX - x, e.clientY - y];
      svg.setPointerCapture(e.pointerId);
    }
  };
  svg.onpointermove = /** @param {PointerEvent} e */ (e) => {
    if (drag) {
      x = e.clientX - (drag[0] || 0);
      y = e.clientY - (drag[1] || 0);
      transform();
    }
  };
  svg.onpointerup = svg.onpointercancel = () => (drag = null);
  svg.onclick = /** @param {any} e */ (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a;
    if (a) inspect(a);
    if (e.target.dataset.e !== undefined) highlight(+e.target.dataset.e);
  };
  on("plus", () => {
    zoom = Math.min(5, zoom * 1.25);
    transform();
  });
  on("minus", () => {
    zoom = Math.max(0.6, zoom / 1.25);
    transform();
  });
  on("reset", () => {
    x = y = 0;
    zoom = 1;
    edge = -1;
    selected = "";
    links = false;
    el("relations").textContent = "Show links";
    el("time").value = tx.length;
    el("inspect").textContent = "All witnesses";
    draw();
  });
  on("relations", () => {
    links = !links;
    el("relations").textContent = links ? "Hide links" : "Show links";
    draw();
  });
  el("time").oninput = () => {
    edge = -1;
    draw();
  };
  for (let j = 0; j < tx.length; j++)
    on("tx" + j, () => {
      highlight(j);
      svg.scrollIntoView({ block: "center" });
    });
  sorted.forEach((a, j) =>
    on("member" + j, () => {
      inspect(a);
      svg.scrollIntoView({ block: "center" });
    }),
  );
  draw();
}
init().catch(fail);
