import { Arrow } from "./Arrow";
import { destinations } from "./WorkspaceHeader";
import { Account } from "./Account";
import { Cases } from "./Cases";
import "./style.css";
import "./landing";
import { Wallet } from "./Wallet";
import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { api, useWorkspace, type Client, type Metrics, type State } from "./client";
import { Investigate } from "./Investigate";
import "./workspace.css";

function ReplayAction({ client: c }: { client: Client }) {
  if (!c.state.admin || !c.state.can_replay) return null;
  return (
    <button
      className="replayAction"
      disabled={c.busy || c.state.payments[0]?.status === "pending"}
      onClick={() => c.run("scenarios/replay", {})}
    >
      {c.state.replay ? "New replay" : "Start historical replay"} · ₹300 <Arrow direction="right" />
    </button>
  );
}
function Evaluation({ state }: { state: State }) {
  const [data, show] = useState<Metrics>(),
    [threshold, set] = useState(50),
    [retry, reload] = useState(0),
    [error, fail] = useState("");
  useEffect(() => {
    let active = true;
    fail("");
    const timer = window.setTimeout(() => {
      api<Metrics>("metrics?threshold=" + threshold)
        .then((m) => {
          if (active) show(m);
        })
        .catch((e) => {
          if (active) fail(String(e));
        });
    }, 160);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [threshold, retry]);
  if (data?.status === "pending") {
    const settled = state.payments.filter((p) => p.status === "settled");
    const amount = settled.reduce((total, p) => total + p.payment.amount_paise, 0);
    return (
      <section className="panel evaluationSummary">
        <h2>Payment activity</h2>
        <dl>
          <div>
            <dt>Payments</dt>
            <dd>{state.payments.length}</dd>
          </div>
          <div>
            <dt>Settled</dt>
            <dd>{settled.length}</dd>
          </div>
          <div>
            <dt>Amount settled</dt>
            <dd>
              {(amount / 100).toLocaleString("en-IN", { style: "currency", currency: "INR" })}
            </dd>
          </div>
        </dl>
        <h2>Account evaluation</h2>
        <p>
          Precision, recall and F1 are unavailable for this model. Open{" "}
          <a href="#/benchmark">Model comparison</a> to review results from a separate ring
          detection scenario.
        </p>
      </section>
    );
  }
  const updating = !data || (data.status === "ready" && data.threshold !== threshold);
  return (
    <section className="panel accountMetrics">
      <h2>Account evaluation</h2>
      {data?.status === "ready" && (
        <p>
          {data.dataset} · {data.split} · {data.accounts.toLocaleString("en-US")} eligible accounts
          {data.positives !== undefined && <> · {data.positives} ring members</>}
        </p>
      )}
      <label>
        Score threshold · {threshold}
        <input
          type="range"
          min="0"
          max="100"
          value={threshold}
          onChange={(e) => set(Number(e.target.value))}
        />
      </label>
      {error ? (
        <p role="alert">
          {error} <button onClick={() => reload((n) => n + 1)}>Retry</button>
        </p>
      ) : !data ? (
        <p>Loading frozen scores…</p>
      ) : (
        <div aria-live="polite" aria-busy={updating}>
          <p>
            {updating ? "Updating… Showing threshold " : "Results at threshold "}
            {data.threshold}
          </p>
          <table>
            <thead>
              <tr>
                <th scope="col">Metric</th>
                <th scope="col">GraphSAGE</th>
                <th scope="col">{data.baseline_name ?? "Baseline"}</th>
              </tr>
            </thead>
            <tbody>
              {data.selected && (
                <tr>
                  <th scope="row">Flagged</th>
                  {(["model", "baseline"] as const).map((k) => (
                    <td key={k}>{data.selected?.[k].toLocaleString("en-US")}</td>
                  ))}
                </tr>
              )}
              {(["precision", "recall", "f1"] as const).map((metric) => (
                <tr key={metric}>
                  <th scope="row">
                    {{ precision: "Precision", recall: "Recall", f1: "F1" }[metric]}
                  </th>
                  {(["model", "baseline"] as const).map((k) => {
                    const value = data[k][metric];
                    return <td key={k}>{value === null ? "—" : (value * 100).toFixed(1) + "%"}</td>;
                  })}
                </tr>
              ))}
            </tbody>
          </table>
          <p>
            Each model flags accounts at or above the selected score. A dash means the metric is
            undefined. The models use different score scales.
          </p>
          <p>These synthetic results exclude payment rules and do not change live decisions.</p>
        </div>
      )}
    </section>
  );
}

function Workspace({ route }: { route: string }) {
  const pay = route === "pay",
    evaluation = route === "evaluation";
  const c = useWorkspace(route === "investigate");
  const s = c.state;
  return (
    <main className={pay ? "pay shell" : evaluation ? "admin shell" : "lab shell"}>
      <div className="content">
        <div className="workTitle">
          <h1>{pay ? "Payments" : evaluation ? "Evaluation" : "Investigation"}</h1>
          {s && (
            <p className="source">
              Synthetic · {evaluation ? "Frozen scores" : (s.replay?.source ?? s.active)} ·{" "}
              {s.model.provider === "mock" ? "Mock predictions" : "GraphSAGE"} · {s.model.version}
            </p>
          )}
          <b className="workLive">{c.live ? "● Live" : "Connecting…"}</b>
          {!evaluation && s && <ReplayAction client={{ ...c, state: s }} />}
        </div>
        {c.error && (
          <div role="alert">
            {c.error} <button onClick={c.retry}>Retry</button>
          </div>
        )}
        {!s ? (
          <p>Loading workspace…</p>
        ) : pay ? (
          <Wallet key={s.active} client={{ ...c, state: s }} />
        ) : !s.admin ? (
          <p>Investigator access is required.</p>
        ) : evaluation ? (
          <Evaluation state={s} />
        ) : (
          <Investigate client={{ ...c, state: s }} />
        )}
      </div>
    </main>
  );
}
function App() {
  const [hash, go] = useState(location.hash);

  useEffect(() => {
    const change = () => {
      go(location.hash);
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  const route = location.search.includes("recovery=") ? "investigate" : hash.slice(2);
  const inside = destinations.some(([path]) => path === route);
  useEffect(() => {
    if (!inside && route !== "signin")
      document.title =
        route === "status" ? "Service status · Threadturn" : "Threadturn · Payment investigations";
  }, [inside, route]);
  document.getElementById("home")!.hidden = route !== "status";
  return (
    <Account route={route}>
      {!inside ? null : route === "cases" || route === "benchmark" ? (
        <Cases key={route} compare={route === "benchmark"} />
      ) : (
        <Workspace route={route} />
      )}
    </Account>
  );
}
if (!document.querySelector('meta[name="ring-preview"]'))
  createRoot(document.getElementById("app")!).render(<App />);
