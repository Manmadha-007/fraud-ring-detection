import { Arrow } from "./Arrow";
import { displayName } from "./client";
import { useState, useRef, useEffect } from "react";
import type { Client, Attempt, Transfer } from "./client";
import { CaptureEvidence } from "./Capture";
import { Network } from "./Network";
import "./investigation.css";
const money = (paise: number) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(paise / 100);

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
        <button disabled={c.busy} className="action">
          Apply settings <Arrow direction="right" />
        </button>
      </form>
    </details>
  );
}

const icons = [
  "M3 7h17l-4-4m5 14H4l4 4",
  "M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0m5 0 3 3 5-6",
  "M12 3 2 21h20ZM12 10v4m0 3v.2",
  "M9 5a3 3 0 1 0 6 0 3 3 0 1 0-6 0M2 18a3 3 0 1 0 6 0 3 3 0 1 0-6 0m14 0a3 3 0 1 0 6 0 3 3 0 1 0-6 0M10 8l-4 7m8-7 4 7m-10 3h8",
  "M8 8h12v13H8ZM4 16H3V3h12v1",
];
function Icon({ i }: { i: number }) {
  return (
    <svg
      aria-hidden="true"
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={icons[i]} />
    </svg>
  );
}
function Reference({ item }: { item: Attempt }) {
  const [label, set] = useState("");
  const time = item.settled_at ?? item.assessment?.cutoff;
  return (
    <div className="reference">
      <button
        title={item.id}
        aria-label="Copy transaction ID"
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(item.id);
            set("Copied");
          } catch {
            set(item.id);
          }
        }}
      >
        <Icon i={4} />
        {label || item.id.slice(0, 8)}
      </button>
      {time && (
        <time dateTime={time}>
          {item.settled_at ? "Settled" : "Data cutoff"} ·{" "}
          {new Date(time).toISOString().slice(0, 16).replace("T", " ")} UTC
        </time>
      )}
    </div>
  );
}
export function Investigate({ client: c }: { client: Client }) {
  const { payments, reviews, replay } = c.state;
  const name = (id: string) => displayName(id, replay);
  const [id, pick] = useState("");
  const [trace, mark] = useState<string[]>([]);
  const [inspecting, pin] = useState(false);
  useEffect(() => {
    pick("");
    mark([]);
    pin(false);
  }, [c.state.active]);
  const panel = useRef<HTMLElement>(null);
  const item = payments.find((p) => p.id === id) ?? payments[0];
  const a = item?.assessment,
    evidence = a?.evidence;
  const reviewed = item && reviews[item.id];
  const alerts = payments.filter(
    (p) => p.assessment && p.assessment.decision !== "allow" && !reviews[p.id],
  );
  function select(key: string) {
    pick(key);
    mark([]);
    pin(false);
  }
  useEffect(() => {
    panel.current?.scrollTo(0, 0);
  }, [item?.id]);
  function highlight(keys: string[]) {
    if (item) pick(item.id);
    mark(keys);
  }
  function paths(rows: Transfer[][], title: string) {
    return rows.map((row, i) => {
      const ids = row.map((t) => "event:" + t.id);
      return (
        <div className="proof" key={i}>
          <button
            aria-pressed={trace.length > 0 && trace.join() === ids.join()}
            onClick={() => highlight(ids)}
          >
            {title} {i + 1} · {row.length} transfers <Arrow direction="out" />
          </button>
          {row.map((t) => (
            <div key={t.id} className="proofRow">
              <span>
                {name(t.sender)} → {name(t.receiver ?? "Exit")}
              </span>
              <strong>{money(t.amount_paise)}</strong>
              <small>
                {t.occurred_at.slice(0, 16).replace("T", " ")} UTC · {t.id}
              </small>
            </div>
          ))}
        </div>
      );
    });
  }
  const stats = [
    ["Total payments", payments.length],
    ["Settled", payments.filter((p) => p.status === "settled").length],
    ["Open alerts", alerts.length],
    ["Candidate groups", c.graph?.evidence.candidates.length ?? 0],
  ] as const;
  return (
    <>
      <div className="summaryStrip">
        {stats.map(([label, n], i) => (
          <div key={label}>
            <i>
              <Icon i={i} />
            </i>
            <span>{label}</span>
            <strong key={n}>{n}</strong>
          </div>
        ))}
      </div>
      <div className="desk">
        {c.graph && (
          <Network
            key={c.state.active}
            data={c.graph}
            payments={payments}
            alert={item}
            replay={replay}
            trace={trace}
            clearTrace={() => mark([])}
            onClear={() => {
              if (id === payments[0]?.id) select("");
              else pin(false);
            }}
            onInspect={() => {
              if (item) {
                pick(item.id);
                pin(true);
              }
            }}
          />
        )}
        <aside ref={panel}>
          <div className="caseHead">
            <h2>Transaction</h2>
            {item && (
              <select
                aria-label="Inspect payment"
                value={item.id}
                onChange={(e) => select(e.target.value)}
              >
                {payments.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.id.slice(0, 8)} · {name(p.payment.sender)} → {name(p.payment.receiver)} ·{" "}
                    {reviews[p.id]?.decision.disposition ?? p.status}
                  </option>
                ))}
              </select>
            )}
          </div>
          {id && (inspecting || trace.length > 0 || id !== payments[0]?.id) && (
            <button className="follow" onClick={() => select("")}>
              {id !== payments[0]?.id ? "New payment · " : ""}Follow latest
            </button>
          )}
          {!item ? (
            <p>Send a simulated payment from the wallet to see its assessment here.</p>
          ) : (
            <>
              <div aria-live="polite">
                <div className="identities">
                  {[item.payment.sender, item.payment.receiver].map((k, i) => (
                    <div key={k}>
                      <b>
                        {name(k)
                          .replace(/^Account /, "")
                          .slice(0, 2)
                          .split(" ")[0]
                          ?.toUpperCase()}
                      </b>
                      <div>
                        <small>{i ? "Receiver" : "Sender"}</small>
                        <strong title={k}>{name(k)}</strong>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="line amountRow">
                  <strong>{money(item.payment.amount_paise)}</strong>
                  <span className={"pill " + item.status}>{item.status.replaceAll("_", " ")}</span>
                </div>
                <Reference item={item} key={item.id} />
              </div>
              {a && evidence ? (
                <div key={item.id}>
                  <section className="risk" data-decision={a.decision}>
                    <div className="line">
                      <h3>Payment risk</h3>
                      <small>
                        {a.model.provider} · {a.model.version}
                      </small>
                    </div>
                    <div className="line score">
                      <span>
                        <strong>{a.priority.toFixed(1)}</strong> / 100
                      </span>
                      <b>Original decision · {a.decision}</b>
                    </div>
                    <div
                      className="meter"
                      role="meter"
                      aria-label="Payment risk"
                      aria-valuenow={a.priority}
                      aria-valuemin={0}
                      aria-valuemax={100}
                      style={{
                        background: `linear-gradient(to right,var(--teal) ${a.policy.verify}%,#94a3b8 ${a.policy.verify}% ${a.policy.hold}%,#475569 ${a.policy.hold}%)`,
                      }}
                    >
                      <i style={{ left: a.priority + "%" }} />
                    </div>
                    <div className="line bounds">
                      <span>Allow below {a.policy.verify}</span>
                      <span>Verify ≥ {a.policy.verify}</span>
                      <span>Hold ≥ {a.policy.hold}</span>
                    </div>
                    <p>{a.reason}</p>
                    {Object.entries(a.exposures ?? {}).map(([account, hit]) => (
                      <p key={account}>
                        {name(account)} ·{" "}
                        {hit.path.length === 1 ? "Direct exposure" : hit.path.length + " hops"} to{" "}
                        {name(hit.member)} at assessment.{" "}
                        {hit.path
                          .map(
                            (edge) =>
                              name(edge.sender) +
                              " → " +
                              name(edge.receiver) +
                              " (" +
                              (edge.status === "verification_required"
                                ? "awaiting verification"
                                : edge.status) +
                              ")",
                          )
                          .join(" · ")}
                      </p>
                    ))}
                  </section>
                  <section className="compare">
                    <h3>Account scores</h3>
                    {[item.payment.sender, item.payment.receiver].map((k, i) => {
                      const score = a.account_scores[k];
                      return (
                        <div key={k}>
                          <span>{i ? "Receiver" : "Sender"}</span>
                          <div>{score !== undefined && <i style={{ width: score + "%" }} />}</div>
                          <b>{score?.toFixed(1) ?? "—"}</b>
                        </div>
                      );
                    })}
                  </section>
                  {a.decision === "verify" && (
                    <CaptureEvidence
                      key={item.id}
                      item={item}
                      available={!!c.state.available_captures?.includes(item.id)}
                    />
                  )}
                  <section className="support">
                    <h3>Evidence at payment time</h3>
                    {evidence.truncated && <p>Search limit reached. Some paths may be missing.</p>}
                    {evidence.cycles.length > 0 && (
                      <details className="cycle">
                        <summary>Historical cycles ({evidence.cycles.length})</summary>
                        {paths(evidence.cycles, "Cycle")}
                      </details>
                    )}
                    <details>
                      <summary>Transaction paths ({evidence.paths.length})</summary>
                      {paths(evidence.paths, "Path")}
                      {!evidence.paths.length && <p>No settled paths for this payment.</p>}
                    </details>
                    <details>
                      <summary>Shared observations ({evidence.shared.length})</summary>
                      {evidence.shared.map((l) => (
                        <button
                          key={l.id}
                          onClick={() =>
                            highlight(
                              evidence.shared
                                .filter(
                                  (o) =>
                                    o.kind === l.kind &&
                                    o.provider === l.provider &&
                                    o.reference === l.reference,
                                )
                                .map((o) => "event:" + o.id),
                            )
                          }
                        >
                          {name(l.account)} · {l.kind} · {l.reference} <Arrow direction="out" />
                        </button>
                      ))}
                    </details>
                    <details>
                      <summary>Candidate groups ({evidence.candidates.length})</summary>
                      {evidence.candidates.map((group) => (
                        <button
                          key={group.join()}
                          onClick={() =>
                            highlight(
                              evidence.paths
                                .flat()
                                .filter(
                                  (t) =>
                                    group.includes(t.sender) || group.includes(t.receiver ?? ""),
                                )
                                .map((t) => "event:" + t.id),
                            )
                          }
                        >
                          {group.map(name).join(" / ")} <Arrow direction="out" />
                        </button>
                      ))}
                    </details>
                  </section>
                  {a.decision === "allow" ? null : reviewed ? (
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
                        <button className="action" value="confirm" disabled={c.busy}>
                          Confirm
                        </button>
                        <button disabled={c.busy} value="dismiss">
                          Dismiss
                        </button>
                      </div>
                    </form>
                  )}
                </div>
              ) : (
                <p>
                  {item.status === "pending"
                    ? "Checking historical paths and account scores. No funds moved."
                    : "Assessment unavailable. No funds moved."}
                </p>
              )}
            </>
          )}
          <details>
            <summary>Live transactions ({payments.length})</summary>
            {payments.map((p) => (
              <button className="feedRow" key={p.id} onClick={() => select(p.id)}>
                {name(p.payment.sender)} → {name(p.payment.receiver)} ·{" "}
                {money(p.payment.amount_paise)} · {p.status.replaceAll("_", " ")} ·{" "}
                {p.id.slice(0, 8)}
              </button>
            ))}
          </details>
          <Controls client={c} />
        </aside>
      </div>
    </>
  );
}
