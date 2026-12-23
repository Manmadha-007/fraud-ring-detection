import { Landing } from "./Threadturn";
import { Account } from "./Account";
import { Cases } from "./Cases";
import "./style.css";
import "./landing";
import { Wallet } from "./Wallet";
import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { api, useWorkspace, type Client, type Metrics } from "./client";
import { Investigate } from "./Investigate";

function ReplayAction({ client: c }: { client: Client }) {
  if (!c.state.admin || !c.state.can_replay) return null;
  return (
    <button
      className="replayAction"
      disabled={c.busy || c.state.payments[0]?.status === "pending"}
      onClick={() => c.run("scenarios/replay", {})}
    >
      {c.state.replay ? "New replay" : "Start historical replay"} · ₹300
    </button>
  );
}
function Evaluation() {
  const [data, show] = useState<Metrics>(),
    [threshold, set] = useState(50),
    [error, fail] = useState("");
  useEffect(() => {
    let active = true;
    api<Metrics>("metrics?threshold=" + threshold)
      .then((m) => {
        if (active) show(m);
      })
      .catch((e) => fail(String(e)));
    return () => {
      active = false;
    };
  }, [threshold]);
  return (
    <section className="panel">
      <h2>Account evaluation</h2>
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
      {error ||
        (!data ? (
          "Loading…"
        ) : data.status === "pending" ? (
          <p>Evaluation pending. A matching trained export and evaluation file are required.</p>
        ) : (
          <>
            <p>
              {data.dataset} · {data.split} · {data.accounts} accounts
            </p>
            {(["model", "baseline"] as const).map((k) => (
              <div key={k}>
                <h3>{k}</h3>
                {Object.entries(data[k]).map(([name, v]) => (
                  <p key={name}>
                    {name} · {v === null ? "Unavailable" : v.toFixed(3)}
                  </p>
                ))}
              </div>
            ))}
          </>
        ))}
    </section>
  );
}

function Workspace({ route }: { route: string }) {
  const pay = route === "pay",
    evaluation = route === "evaluation";
  const c = useWorkspace(!pay);
  const s = c.state;
  return (
    <>
      <div className={pay ? "pay shell" : evaluation ? "admin shell" : "lab shell"}>
        <nav>
          <a href="/">◈ FraudShield</a>
          {!pay && !evaluation && (
            <>
              <a href="#/pay">Payments</a>
              <a aria-current="page" href="#/investigate">
                Investigation
              </a>
              <a href="#/evaluation">Evaluation</a>
            </>
          )}
          {!pay && (
            <a href={evaluation ? "#/benchmark" : "#/cases"}>
              {evaluation ? "Frozen benchmarks" : "Ring queue"}
            </a>
          )}
          {!evaluation && <b className="connection">{c.live ? "● Live" : "Connecting…"}</b>}
          {!evaluation && s && <ReplayAction client={{ ...c, state: s }} />}
          {(pay || evaluation) && (
            <a href={pay ? "#/investigate" : "#/pay"}>{pay ? "Investigator" : "Payments"}</a>
          )}
          {evaluation && (
            <a href={evaluation ? "#/investigate" : "#/evaluation"}>
              {evaluation ? "Dashboard" : "Evaluation"}
            </a>
          )}
        </nav>
        <div className="content">
          {!pay && (
            <div className="line">
              <h1>{evaluation ? "Evaluation" : "Investigation"}</h1>
              {evaluation && <b>{c.live ? "● Live" : "Connecting…"}</b>}
            </div>
          )}
          {s && (
            <p className="source">
              Synthetic · {s.replay?.source ?? s.active}　/　
              {s.model.provider === "mock" ? "Mock predictions" : "GraphSAGE"} · {s.model.version}
            </p>
          )}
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
            <Evaluation />
          ) : (
            <Investigate client={{ ...c, state: s }} />
          )}
        </div>
      </div>
    </>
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
  const inside = ["pay", "investigate", "evaluation", "cases", "benchmark"].includes(route);
  const replay = route === "threadturn";
  document.getElementById("home")!.hidden = inside || replay;
  if (replay) return <Landing />;
  if (!inside) return null;
  return (
    <Account>
      {route === "cases" || route === "benchmark" ? (
        <Cases key={route} compare={route === "benchmark"} />
      ) : (
        <Workspace route={route} />
      )}
    </Account>
  );
}
if (!document.querySelector('meta[name="ring-preview"]'))
  createRoot(document.getElementById("app")!).render(<App />);
