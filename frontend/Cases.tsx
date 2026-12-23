import { Arrow } from "./Arrow";
import { useEffect, useState, useRef } from "react";
import cytoscape from "cytoscape";
import { origin, api, unlock } from "./client";
import "./cases.css";
type Run = { world: number; id: string; state: string; mode: string; error?: string };
type Catalog = {
  worlds: number[];
  models: Record<string, string>;
  worker: boolean;
  admin?: boolean;
};
type Row = {
  id: string;
  family: string;
  rank: number;
  score: number;
  minutes: number;
  amount: number;
  core: number;
  context: number;
  status: string;
  payments: number;
};
type Page = {
  coverage: { version: string; cutoff: string; active: number; payments: number };
  strict: number;
  leads: number;
  items: Row[];
};
type Tx = {
  id: string;
  sender: string;
  receiver: string | null;
  amount_paise: number;
  occurred_at: string;
};
type Evidence = {
  id: string;
  family: string;
  hub: string;
  core: string[];
  context: string[];
  transactions: Tx[];
  links: {
    id: string;
    account: string;
    reference: string;
    kind: string;
    provider: string;
    quality: number;
    occurred_at: string;
  }[];
  features: Record<string, number>;
  accounts: Record<string, Record<string, number>>;
};
type RecordItem = {
  id: string;
  created: string;
  actor: string;
  reason: string;
  disposition: string;
  case_id: string;
};
type File = { case: Evidence; decisions: RecordItem[] };
type Archive = RecordItem & {
  snapshot: {
    case: Evidence;
    selection: Row;
    threshold: number;
    model: string;
    cutoff: string;
    version: string;
  };
};
type Summary = {
  hits: number;
  truth: number;
  alerts: number;
  precision: number | null;
  recall: number | null;
  f1: number | null;
  benign: number;
  cohorts: Record<string, number>;
  families: Record<string, number[]>;
  accounts: Record<
    string,
    { ap: number; roc: number; tp: number; fp: number; tn: number; fn: number; settlement: number }
  >;
  comparison: Record<string, { hits: number; alerts: number; benign: number }>;
};
const pct = (v: number | null | undefined) => (v == null ? "—" : (v * 100).toFixed(1) + "%");
const inr = (n: number) => "₹" + (n / 100).toLocaleString("en-IN", { minimumFractionDigits: 2 });
function Trace({ c }: { c: Evidence }) {
  const box = useRef<HTMLDivElement>(null),
    [pick, select] = useState(""),
    [count, upto] = useState(c.transactions.length),
    [links, toggle] = useState(false);
  const net = useRef<cytoscape.Core | null>(null);
  useEffect(() => {
    const nodes = [
      ...c.core,
      ...c.context,
      ...(c.transactions.some((t) => !t.receiver) ? ["Exit"] : []),
    ];
    const items: cytoscape.ElementDefinition[] = nodes.map((id) => ({
      data: { id, label: id.slice(0, 5) },
      classes: id === c.hub ? "hub" : c.core.includes(id) ? "core" : "context",
    }));
    for (const t of c.transactions.slice(0, count))
      items.push({ data: { id: t.id, source: t.sender, target: t.receiver || "Exit" } });
    if (links) {
      const grouped = new Map<string, typeof c.links>();
      for (const l of c.links) {
        const id = [l.kind, l.provider, l.reference].join("/");
        grouped.set(id, [...(grouped.get(id) || []), l]);
      }
      for (const [id, list] of grouped) {
        if (new Set(list.map((l) => l.account)).size < 2) continue;
        items.push({ data: { id, label: id.split("/")[0] }, classes: "ref" });
        for (const l of list)
          items.push({ data: { id: l.id, source: l.account, target: id }, classes: "relation" });
      }
    }
    const cy = cytoscape({
      container: box.current!,
      elements: items,
      style: [
        {
          selector: "node",
          style: {
            "background-color": "#d4e4e2",
            label: "data(label)",
            "font-size": 11,
            "text-valign": "center",
            width: 48,
            height: 48,
          },
        },
        { selector: ".core", style: { "background-color": "#08675f", color: "white" } },
        { selector: ".hub", style: { "background-color": "#945015", color: "white" } },
        { selector: ".ref", style: { shape: "rectangle", "background-color": "#e7daf9" } },
        {
          selector: "edge",
          style: {
            width: 2,
            "line-color": "#638e86",
            "curve-style": "bezier",
            "target-arrow-shape": "triangle",
            "target-arrow-color": "#638e86",
          },
        },
        {
          selector: ".relation",
          style: { "line-style": "dashed", "target-arrow-shape": "none", "line-color": "#815697" },
        },
        {
          selector: ".focus",
          style: {
            "line-color": "#d46710",
            "target-arrow-color": "#d46710",
            "border-width": 3,
            "border-color": "#d46710",
            width: 4,
          },
        },
        { selector: "node.focus", style: { width: 48 } },
      ],
      layout: {
        name: c.family === "cycle" ? "circle" : "breadthfirst",
        directed: true,
        padding: 28,
        animate: false,
      },
    });
    cy.on("tap", "node,edge", (ev) => select(ev.target.id()));
    net.current = cy;
    return () => {
      cy.destroy();
    };
  }, [c, count, links]);
  useEffect(() => {
    const cy = net.current;
    if (!cy) return;
    cy.elements().removeClass("focus");
    const target = cy.getElementById(pick);
    target.addClass("focus");
    if (target.isNode()) target.connectedEdges().addClass("focus");
  }, [pick, count, links]);
  const f = c.features;
  return (
    <>
      <div className="evidenceGrid">
        <div className="sheet">
          <h2>Payment path</h2>
          <div className="actions">
            <button onClick={() => net.current?.fit(undefined, 28)}>Fit</button>
            <button onClick={() => toggle(!links)}>
              {links ? "Hide" : "Show"} shared references
            </button>
            <label>
              Events {count}
              <input
                type="range"
                min="1"
                max={c.transactions.length}
                value={count}
                onChange={(e) => {
                  upto(+e.target.value);
                  select("");
                }}
              />
            </label>
          </div>
          <div ref={box} className="caseNet" aria-label="Payment path, readable ledger follows" />
          <p>Green core · Ochre hub · Grey context or exit · Dashed association</p>
          <p role="status">{pick || "Select a node or transaction to trace its evidence."}</p>
        </div>
        <div className="sheet">
          <h2>Challenge the priority</h2>
          <p>
            {c.family === "distribution"
              ? "Collector lead. Recipients are context only."
              : c.family === "cycle"
                ? "The payments form a return path."
                : "The witnessed transfers converge through intermediaries."}
          </p>
          <h3>Possible settlement</h3>
          <p>
            {pct(f.history_reused)} of transfer links also appeared on prior days. All links
            recurred together on {f.history_common} day(s).
          </p>
          <p>
            Device coverage {pct(f.links_seen)}. Verify business purpose and invoices. Associations
            alone cannot establish intent.
          </p>
          <h3>Profile GraphSAGE · core scores</h3>
          {[...c.core]
            .sort((a, b) => (c.accounts[b]?.profile ?? 0) - (c.accounts[a]?.profile ?? 0))
            .map((id) => (
              <button key={id} className="member" onClick={() => select(id)}>
                {id.slice(0, 8)} · {c.accounts[id]?.profile?.toFixed(5)}
              </button>
            ))}
        </div>
      </div>
      <h2>Transfer ledger · UTC</h2>
      <div className="scroll" tabIndex={0}>
        <table>
          <thead>
            <tr>
              <th>Witness</th>
              <th>Timestamp</th>
              <th>From</th>
              <th>To</th>
              <th>INR</th>
            </tr>
          </thead>
          <tbody>
            {c.transactions.slice(0, count).map((t) => (
              <tr
                key={t.id}
                className={[t.id, t.sender, t.receiver].includes(pick) ? "marked" : ""}
              >
                <td>
                  <button onClick={() => select(t.id)}>{t.id}</button>
                </td>
                <td>{t.occurred_at}</td>
                <td>{t.sender}</td>
                <td>{t.receiver || "Exit"}</td>
                <td>{inr(t.amount_paise)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <details>
        <summary>Context and generated associations ({c.links.length})</summary>
        <p>Context only · {c.context.join(" · ") || "None"}</p>
        {c.links.map((l) => (
          <p key={l.id}>
            {l.kind} · {l.account} → {l.provider}/{l.reference} · quality {l.quality} ·{" "}
            {l.occurred_at}
          </p>
        ))}
      </details>
    </>
  );
}
function Bench({ d, cat }: { d: Summary; cat: Catalog }) {
  return (
    <div className="sheet">
      <h2>Detection results</h2>
      <p>
        {d.hits} of {d.truth} episodes matched · {d.alerts} reviews · Precision {pct(d.precision)} ·
        Recall {pct(d.recall)} · F1 {pct(d.f1)}
      </p>
      <p>
        {Object.entries(d.families)
          .map(([k, v]) => k + " " + v.join("/"))
          .join(" · ")}
      </p>
      <h3>{d.benign} benign core accounts</h3>
      <p>
        {Object.entries(d.cohorts)
          .map(([k, v]) => k + " " + v)
          .join(" · ")}
      </p>
      <h3>Fixed group comparison · up to 25 reviews each</h3>
      <p>Each review can match one episode. Compare relay and distribution results separately.</p>
      {Object.entries(d.comparison).map(([k, v]) => (
        <p key={k}>
          {cat.models[k]} · {v.hits} hits / {v.alerts} reviews · {v.benign} benign
        </p>
      ))}
      <h3>150 account flags · eligible outcomes</h3>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {["Method", "AP", "ROC", "TP", "FP", "TN", "FN", "Settlement FP"].map((t) => (
                <th key={t}>{t}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(d.accounts).map(([k, v]) => (
              <tr key={k}>
                <td>{cat.models[k]}</td>
                <td>{pct(v.ap)}</td>
                <td>{pct(v.roc)}</td>
                <td>{v.tp}</td>
                <td>{v.fp}</td>
                <td>{v.tn}</td>
                <td>{v.fn}</td>
                <td>{v.settlement}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function Cases({ compare }: { compare: boolean }) {
  const [cat, setCat] = useState<Catalog>(),
    [world, pick] = useState(38),
    [mode, choose] = useState("replay"),
    [run, setRun] = useState<Run>(),
    [model, select] = useState("profile"),
    [cut, change] = useState(0),
    [batch, list] = useState<Page>(),
    [metrics, show] = useState<Summary>(),
    [file, open] = useState<File>(),
    [row, focus] = useState<Row>(),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [arch, restore] = useState<Archive>(),
    [logs, log] = useState<RecordItem[]>([]),
    [family, filter] = useState(""),
    [status, review] = useState(""),
    [runs, recent] = useState<Run[]>([]);
  const seq = useRef(0);
  const root = "review/runs/" + run?.id;
  async function init() {
    try {
      const v = await api<Catalog>("review/catalog");
      if (!v.worlds.includes(38)) pick(v.worlds[0] ?? 38);
      if (!origin) {
        const saved = await api<Run[]>("review/runs");
        recent(saved);
        const initial = v.worlds.includes(38) ? 38 : v.worlds[0];
        setRun(
          saved.find((r) => r.world === initial && r.mode === "replay" && r.state === "complete"),
        );
      }
      setCat(v);
    } catch (e) {
      fail(String(e));
    }
  }
  useEffect(() => {
    void init();
  }, []);
  async function start() {
    wait(true);
    setRun(undefined);
    fail("");
    list(undefined);
    open(undefined);
    restore(undefined);
    try {
      let v = await api<Run>("review/runs", { id: crypto.randomUUID(), mode, world });
      while (v.state === "running") {
        await new Promise((r) => setTimeout(r, 650));
        v = await api<Run>("review/runs/" + v.id);
      }
      if (v.state !== "complete") throw Error(v.error || "Incomplete run");
      setRun(v);
      if (!origin) recent(await api("review/runs"));
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  function reset() {
    open(undefined);
    restore(undefined);
    focus(undefined);
  }
  const load = async () => {
    if (!run) return;
    const n = ++seq.current;
    reset();
    list(undefined);
    show(undefined);
    fail("");
    log([]);
    try {
      const query = "?model=" + encodeURIComponent(model) + "&threshold=" + cut;
      const [res, h, m] = await Promise.all([
        api<Page>(root + "/alerts" + query + "&limit=200"),
        api<RecordItem[]>("review/decisions?run=" + run.id),
        compare ? api<Summary>(root + "/evaluation" + query) : undefined,
      ]);
      if (n === seq.current) {
        list(res);
        show(m);
        log(h);
      }
    } catch (e) {
      if (n === seq.current) fail(String(e));
    }
  };
  useEffect(() => {
    void load();
    return () => {
      seq.current++;
    };
  }, [run, model, cut]);
  async function inspect(r: Row) {
    const n = ++seq.current;
    fail("");
    try {
      const item = await api<File>(root + "/cases/" + r.id);
      if (n === seq.current) {
        open(item);
        focus(r);
        restore(undefined);
      }
    } catch (e) {
      fail(String(e));
    }
  }
  async function historical(id: string) {
    const n = ++seq.current;
    try {
      const d = await api<Archive>("review/decisions/" + id);
      if (n === seq.current) {
        restore(d);
        focus(d.snapshot.selection);
        open({ case: d.snapshot.case, decisions: [d] });
      }
    } catch (e) {
      fail(String(e));
    }
  }
  const items =
    batch?.items.filter(
      (r) => (!family || family === r.family) && (!status || status === r.status),
    ) || [];
  return (
    <main className="shell cases">
      <section>
        <small>Refined Relay-v3 · Synthetic data</small>
        <h1>{compare ? "Model comparison" : "Ring queue"}</h1>
        <p>
          {compare
            ? "Compare how each model ranks groups in the same synthetic scenario."
            : "Review linked accounts and trace their payments. A high score alone doesn’t establish fraud."}
        </p>
        {cat && (
          <div className="sheet actions">
            <label>
              Scenario
              <select
                value={world}
                disabled={busy}
                onChange={(e) => {
                  pick(+e.target.value);
                  setRun(undefined);
                }}
              >
                {cat.worlds.map((i) => (
                  <option value={i} key={i}>
                    World 0{i}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Execution
              <select
                value={mode}
                disabled={busy}
                onChange={(e) => {
                  choose(e.target.value);
                  setRun(undefined);
                }}
              >
                <option value="replay">Verified replay</option>
                {cat.worker && <option value="live">Local inference</option>}
              </select>
            </label>
            <button disabled={busy || !cat.worlds.length} className="action" onClick={start}>
              {busy ? "Running…" : "Run detection"} <Arrow direction="right" />
            </button>
            {!origin && (
              <label>
                Recent runs
                <select
                  value={run?.id || ""}
                  disabled={busy}
                  onChange={(e) => {
                    const saved = runs.find((v) => v.id === e.target.value);
                    setRun(saved);
                    if (saved) {
                      pick(saved.world);
                      choose(saved.mode);
                    }
                  }}
                >
                  <option value="">Choose a run</option>
                  {runs
                    .filter((v) => v.state === "complete")
                    .map((r) => (
                      <option value={r.id} key={r.id}>
                        0{r.world} · {r.mode} · {r.id.slice(0, 6)}
                      </option>
                    ))}
                </select>
              </label>
            )}
            {!cat.worlds.length && <p>Verified packages unavailable. Check the approved export.</p>}
          </div>
        )}
        {!error && (!cat || busy || (run && !batch)) && (
          <p role="status">
            {busy
              ? "Checking transactions for linked groups…"
              : !cat
                ? "Loading scenarios…"
                : "Loading saved results…"}
          </p>
        )}
        {error && (
          <p role="alert">
            {error} <button onClick={() => (run ? load() : init())}>Retry</button>
          </p>
        )}
        {run && cat && (
          <>
            <div className="actions">
              <label>
                Ranking
                <select
                  value={model}
                  onChange={(e) => {
                    change(0);
                    select(e.target.value);
                    filter("");
                    review("");
                  }}
                >
                  {Object.entries(cat.models).map(([k, v]) => (
                    <option value={k} key={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Minimum score
                <input
                  value={cut}
                  min="0"
                  max={model === "expert" ? 100 : 1}
                  step="0.01"
                  type="number"
                  onChange={(e) => change(+e.target.value)}
                />
              </label>
              {!compare && (
                <>
                  <button
                    onClick={() => {
                      select(model === "hub_profile" ? "profile" : "hub_profile");
                      change(0);
                      filter("");
                      review("");
                    }}
                  >
                    {model === "hub_profile" ? "Strict groups" : "Distribution leads"}
                  </button>
                  <label>
                    Family
                    <select value={family} onChange={(e) => filter(e.target.value)}>
                      <option value="">All</option>
                      <option>relay</option>
                      <option>cycle</option>
                      <option>distribution</option>
                    </select>
                  </label>
                  <label>
                    Status
                    <select value={status} onChange={(e) => review(e.target.value)}>
                      <option value="">All</option>
                      <option>open</option>
                      <option>dismiss</option>
                      <option>escalate</option>
                      <option>inconclusive</option>
                    </select>
                  </label>
                </>
              )}
            </div>
            {batch && (
              <>
                <div className="run">
                  <span>
                    {batch.coverage.active.toLocaleString("en-IN")} active accounts ·{" "}
                    {batch.coverage.payments.toLocaleString("en-IN")} payments · {batch.strict}{" "}
                    groups · {batch.leads} leads
                  </span>
                  <span>
                    World 0{run.world} · {run.mode} ·{" "}
                    <time dateTime={batch.coverage.cutoff}>
                      {new Date(batch.coverage.cutoff).toLocaleString("en-GB", {
                        dateStyle: "medium",
                        timeStyle: "short",
                        timeZone: "UTC",
                      })}{" "}
                      UTC
                    </time>{" "}
                    · Snapshot {batch.coverage.version.slice(0, 12)}
                  </span>
                </div>
                {compare ? (
                  metrics && <Bench d={metrics} cat={cat} />
                ) : file && row ? (
                  <>
                    <button
                      onClick={() => {
                        reset();
                        void load();
                      }}
                    >
                      <Arrow direction="back" /> Back to queue
                    </button>
                    <h2>
                      {arch ? "Original decision" : "Case"} · {file.case.id.slice(0, 10)} /{" "}
                      {file.case.family}
                    </h2>
                    <p>
                      {cat.models[arch?.snapshot.model || model]} · Rank {row.rank} ·{" "}
                      {row.score.toFixed(6)} · Minimum {arch?.snapshot.threshold ?? cut} ·{" "}
                      {inr(row.amount)} gross flow
                    </p>
                    <Trace key={file.case.id} c={file.case} />
                    <h2>Review record</h2>
                    {file.decisions.map((d) => (
                      <p key={d.id}>
                        {d.created} · {d.actor} · {d.disposition} · {d.reason}
                      </p>
                    ))}
                    {!arch && cat.admin !== false && (
                      <form
                        className="sheet actions"
                        onSubmit={async (e) => {
                          e.preventDefault();
                          const v = new FormData(e.currentTarget);
                          wait(true);
                          fail("");
                          try {
                            if (!origin) unlock(String(v.get("key")));
                            const res = await api<{ id: string }>(
                              root + "/cases/" + row.id + "/decisions",
                              {
                                id: crypto.randomUUID(),
                                disposition: v.get("disposition"),
                                reason: v.get("reason"),
                                model,
                                threshold: cut,
                              },
                            );
                            await historical(res.id);
                          } catch (e) {
                            fail(String(e));
                            window.scrollTo(0, 0);
                          } finally {
                            unlock("");
                            wait(false);
                          }
                        }}
                      >
                        {!origin && (
                          <label>
                            Local investigator key
                            <input name="key" type="password" required autoComplete="off" />
                          </label>
                        )}
                        <label>
                          Disposition
                          <select name="disposition">
                            <option>inconclusive</option>
                            <option>dismiss</option>
                            <option>escalate</option>
                          </select>
                        </label>
                        <label>
                          Reason
                          <input name="reason" required minLength={3} maxLength={500} />
                        </label>
                        <button className="action" disabled={busy}>
                          Record decision <Arrow direction="right" />
                        </button>
                      </form>
                    )}
                  </>
                ) : (
                  <>
                    <details>
                      <summary>Review history ({logs.length})</summary>
                      {logs.map((d) => (
                        <p key={d.id}>
                          <button onClick={() => historical(d.id)}>
                            Reopen {d.case_id.slice(0, 8)} <Arrow direction="out" />
                          </button>{" "}
                          {d.created} · {d.disposition}
                        </p>
                      ))}
                    </details>
                    <h2>
                      {items.length}{" "}
                      {model === "hub_profile"
                        ? "collector leads · recipients are context"
                        : "review candidates"}
                    </h2>
                    {items.length ? (
                      <div className="scroll" tabIndex={0}>
                        <table>
                          <thead>
                            <tr>
                              {[
                                "Rank",
                                "Case",
                                "Family",
                                "Priority",
                                "Core",
                                "Context",
                                "Transfers",
                                "Gross flow",
                                "Minutes",
                                "Status",
                              ].map((t) => (
                                <th key={t}>{t}</th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {items.map((r) => (
                              <tr key={r.id}>
                                <td>{r.rank}</td>
                                <td>
                                  <button onClick={() => inspect(r)}>
                                    {r.id.slice(0, 9)} <Arrow direction="out" />
                                  </button>
                                </td>
                                <td>{r.family}</td>
                                <td>{r.score.toFixed(5)}</td>
                                <td>{r.core}</td>
                                <td>{r.context}</td>
                                <td>{r.payments}</td>
                                <td>{inr(r.amount)}</td>
                                <td>{r.minutes}</td>
                                <td>{r.status}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    ) : (
                      <p>No matching alerts. This does not establish absence of fraud.</p>
                    )}
                  </>
                )}
              </>
            )}
          </>
        )}
      </section>
    </main>
  );
}
