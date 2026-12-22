import "./style.css";
import { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  origin,
  api,
  signIn,
  useWorkspace,
  type Client,
  type Attempt,
  type Metrics,
} from "./client";
import { Network } from "./Network";

const money = (paise: number) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(paise / 100);
function Status({ item }: { item: Attempt }) {
  return <span className={"pill " + item.status}>{item.status.replaceAll("_", " ")}</span>;
}
function Row({ item }: { item: Attempt }) {
  return (
    <div className="line row">
      <div>
        <b>
          {item.payment.sender} → {item.payment.receiver}
        </b>
        <small>{item.id.slice(0, 8)}</small>
      </div>
      <strong>{money(item.payment.amount_paise)}</strong>
      <Status item={item} />
    </div>
  );
}
function Wallet({ client: c }: { client: Client }) {
  const { balances, payments } = c.state;
  const accounts = Object.keys(balances);
  const [from, setFrom] = useState(accounts[0]!);
  const [to, setTo] = useState(accounts[1]!);
  const [value, set] = useState("");
  const key = useRef("");
  function edit(v: string) {
    key.current = "";
    set(v);
  }
  const history = payments.filter((i) => [i.payment.sender, i.payment.receiver].includes(from));
  return (
    <div className="wallet">
      <div className="balance">
        <small>Simulated balance</small>
        <strong>{money(balances[from] ?? 0)}</strong>
        <label>
          From account
          <select
            value={from}
            onChange={(e) => {
              const id = e.target.value;
              setFrom(id);
              if (id === to) setTo(from);
              edit("");
            }}
          >
            {accounts.map((a) => (
              <option key={a}>{a}</option>
            ))}
          </select>
        </label>
      </div>
      <form
        className="panel"
        onSubmit={async (e) => {
          e.preventDefault();
          key.current ||= crypto.randomUUID();
          const ok = await c.run("payments", {
            request_id: key.current,
            sender: from,
            receiver: to,
            amount_paise: Math.round(Number(value) * 100),
          });
          if (ok) edit("");
        }}
      >
        <h2>Send a payment</h2>
        <label>
          Recipient
          <select
            value={to}
            onChange={(e) => {
              setTo(e.target.value);
              key.current = "";
            }}
          >
            {accounts
              .filter((a) => a !== from)
              .map((a) => (
                <option key={a}>{a}</option>
              ))}
          </select>
        </label>
        <label>
          Amount in rupees
          <input
            inputMode="decimal"
            type="number"
            required
            min=".01"
            step=".01"
            placeholder="0.00"
            value={value}
            onChange={(e) => edit(e.target.value)}
          />
        </label>
        <button className="primary" disabled={c.busy}>
          {c.busy ? "Processing…" : "Send payment →"}
        </button>
        <small>Synthetic INR only. No funds leave this demo.</small>
      </form>
      <h2>Activity · {history.length}</h2>
      {!history.length && <p>No payments for this account yet.</p>}
      <div aria-live="polite">
        {history.map((i) => (
          <article className="panel" key={i.id}>
            <Row item={i} />
            {i.assessment && (
              <p>
                {i.assessment.model.provider} · {i.assessment.decision} · {i.assessment.reason}
              </p>
            )}
            {i.status === "held" && <b>Held for review. No money moved.</b>}
            {i.status === "verification_required" && from === i.payment.sender && (
              <>
                <p>Recognize this demo payment? Verify only if you intended to send it.</p>
                <div className="line">
                  {[true, false].map((approve) => (
                    <button
                      key={String(approve)}
                      disabled={c.busy}
                      onClick={() => c.run("payments/" + i.id + "/verify", { approve })}
                    >
                      {approve ? "Verify payment" : "Decline"}
                    </button>
                  ))}
                </div>
              </>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}

function Controls({ client: c }: { client: Client }) {
  const s = c.state;
  return (
    <details className="panel">
      <summary>Scenario and risk settings</summary>
      <label>
        Dataset
        <select
          value={s.active}
          onChange={(e) => c.run("scenarios/select", { name: e.target.value })}
        >
          {s.choices.map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
      </label>
      <label>
        Upload synthetic Snapshot v1 JSON
        <input
          type="file"
          accept=".json"
          onChange={async (e) => {
            const file = e.target.files?.[0];
            if (!file) return;
            try {
              if (file.size > 256000) throw Error("Use a file under 256 KB");
              await c.run(
                "scenarios/upload?name=" + encodeURIComponent(file.name.replace(/\.json$/i, "")),
                JSON.parse(await file.text()),
              );
            } catch (err) {
              c.setError(String(err));
            }
          }}
        />
      </label>
      <form
        key={s.model.version + JSON.stringify(s.policy)}
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          c.run("settings", {
            policy: { verify: Number(f.get("verify")), hold: Number(f.get("hold")) },
            mock: f.get("mock"),
          });
        }}
      >
        {s.model.provider === "mock" && (
          <label>
            Mock workflow
            <select name="mock" defaultValue={s.model.version.split("-").pop()}>
              <option>normal</option>
              <option>suspicious</option>
              <option>critical</option>
            </select>
          </label>
        )}
        <div className="line">
          {(["verify", "hold"] as const).map((k) => (
            <label key={k}>
              {k} at
              <input type="number" name={k} min="1" max="100" required defaultValue={s.policy[k]} />
            </label>
          ))}
        </div>
        <button disabled={c.busy}>Apply settings</button>
      </form>
    </details>
  );
}

function Investigate({ client: c }: { client: Client }) {
  const { payments, reviews } = c.state;
  const alerts = payments.filter((i) => i.assessment && i.assessment.decision !== "allow");
  const [id, pick] = useState("");
  const item = alerts.find((i) => i.id === id) ?? alerts[0];
  const reviewed = item && reviews[item.id];
  return (
    <>
      <div className="stats">
        {[
          ["Payments", payments.length],
          ["Settled", payments.filter((i) => i.status === "settled").length],
          ["Open alerts", alerts.filter((i) => !reviews[i.id]).length],
          ["Candidate groups", c.graph?.evidence.candidates.length ?? 0],
        ].map(([name, val]) => (
          <div key={name}>
            <small>{name}</small>
            <strong>{val}</strong>
          </div>
        ))}
      </div>
      <div className="desk">
        <div>
          {c.graph && <Network data={c.graph} alert={item} />}
          <section className="panel">
            <h2>Live transactions</h2>
            {payments.length === 0 && <p>Send a payment to start the feed.</p>}
            <div className="scroll">
              {payments.map((i) => (
                <Row key={i.id} item={i} />
              ))}
            </div>
          </section>
        </div>
        <aside>
          <Controls client={c} />
          <section className="panel">
            <h2>Investigation alerts</h2>
            {!item ? (
              <p>No alerts. Select the suspicious workflow in mock mode to test verification.</p>
            ) : (
              <>
                <label>
                  Alert
                  <select value={item.id} onChange={(e) => pick(e.target.value)}>
                    {alerts.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.id.slice(0, 8)} · {a.payment.sender} → {a.payment.receiver} ·{" "}
                        {reviews[a.id]?.decision.disposition ?? "open"}
                      </option>
                    ))}
                  </select>
                </label>
                <Row item={item} />
                <h3>
                  {item.assessment?.priority.toFixed(1)} / 100 · {item.assessment?.decision}
                </h3>
                <p>
                  {item.assessment?.model.version} · {item.assessment?.reason}
                </p>
                <p>
                  {item.assessment?.evidence.paths.length} historical paths ·{" "}
                  {item.assessment?.evidence.shared.length} shared observations
                </p>
                <details>
                  <summary>Evidence at payment time</summary>
                  {item.assessment?.evidence.paths.map((path, i) => (
                    <p key={i}>
                      {path
                        .map(
                          (x) =>
                            x.sender +
                            " → " +
                            (x.receiver ?? "Exit") +
                            " · " +
                            money(x.amount_paise) +
                            " · " +
                            x.id,
                        )
                        .join(" / ")}
                    </p>
                  ))}
                  {item.assessment?.evidence.shared.map((link, i) => (
                    <p key={i}>
                      {link.kind} · {link.reference}
                    </p>
                  ))}
                  {!item.assessment?.evidence.paths.length && (
                    <p>No settled paths for this payment.</p>
                  )}
                </details>
                {reviewed ? (
                  <p>
                    Recorded · {reviewed.decision.disposition} ·{" "}
                    {new Date(reviewed.recorded_at).toLocaleString()}
                  </p>
                ) : (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = new FormData(e.currentTarget);
                      c.run("alerts/" + item.id + "/decisions", {
                        reason: f.get("reason"),
                        disposition: (e.nativeEvent as SubmitEvent).submitter?.getAttribute(
                          "value",
                        ),
                      });
                    }}
                  >
                    <label>
                      Review reason
                      <select name="reason">
                        <option value="insufficient_evidence">Insufficient evidence</option>
                        <option value="expected_activity">Expected activity</option>
                        <option value="ordered_transfers">Ordered transfers</option>
                      </select>
                    </label>
                    <div className="line">
                      <button value="confirm" disabled={c.busy}>
                        Confirm
                      </button>
                      <button disabled={c.busy} value="dismiss">
                        Dismiss
                      </button>
                    </div>
                  </form>
                )}
              </>
            )}
          </section>
        </aside>
      </div>
    </>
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
    <div className={pay ? "pay shell" : "admin shell"}>
      <nav>
        <a href="/">◈ FraudShield</a>
        <a href={pay ? "#/investigate" : "#/pay"}>{pay ? "Investigator" : "Payments"}</a>
        {!pay && (
          <a href={evaluation ? "#/investigate" : "#/evaluation"}>
            {evaluation ? "Dashboard" : "Evaluation"}
          </a>
        )}
      </nav>
      <div className="content">
        <div className="line">
          <h1>{pay ? "Your wallet" : evaluation ? "Evaluation" : "Investigation"}</h1>
          <b>{c.live ? "● Live" : "Connecting…"}</b>
        </div>
        {s && (
          <p className="source">
            Synthetic · {s.active}　/　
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
  );
}
function App() {
  const [hash, go] = useState(location.hash);
  const [signed, sign] = useState(!origin);
  useEffect(() => {
    const change = () => {
      go(location.hash);
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  const route = hash.slice(2);
  const inside = ["pay", "investigate", "evaluation"].includes(route);
  document.getElementById("home")!.hidden = inside;
  if (!inside) return null;
  if (!signed)
    return (
      <form
        className="shell pay wallet panel"
        onSubmit={(e) => {
          e.preventDefault();
          signIn(String(new FormData(e.currentTarget).get("access")));
          sign(true);
        }}
      >
        <label>
          Supabase session access token
          <input name="access" type="password" required autoComplete="off" />
        </label>
        <button>Open workspace</button>
      </form>
    );
  return <Workspace route={route} />;
}
if (!document.querySelector('meta[name="ring-preview"]'))
  createRoot(document.getElementById("app")!).render(<App />);
