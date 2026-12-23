import { useState, useEffect } from "react";
import { displayName, type Element, type Attempt, type Graph, type Replay } from "./client";
import { rating } from "./motion";
import "./inspector.css";

const icons = {
  transfer: "M3 7h17l-4-4m5 14H4l4 4",
  account: "M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2",
  link: "M10 14l4-4M8 11l-3 3a4 4 0 0 0 6 6l3-3m-4-10 3-3a4 4 0 0 1 6 6l-3 3",
  close: "M6 6l12 12M6 18 18 6",
  arrow: "M3 12h17m-5-5 5 5-5 5",
  copy: "M8 8h12v13H8ZM4 16H3V3h12v1",
  check: "M4 12l5 5L20 6",
};
function Icon({ id }: { id: keyof typeof icons }) {
  return (
    <svg
      aria-hidden="true"
      width="16"
      height="16"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
    >
      <path d={icons[id]} />
    </svg>
  );
}
const currency = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });
const date = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  timeZone: "UTC",
});
const readable = (s: string) => s.charAt(0).toUpperCase() + s.slice(1).replaceAll("_", " ");
const short = (s: string) => (s.length > 18 ? s.slice(0, 8) + "…" + s.slice(-6) : s);

function Identifier({
  label,
  value,
  compact = false,
}: {
  label: string;
  value: string;
  compact?: boolean;
}) {
  const [state, set] = useState<"copy" | "check" | "manual">("copy");
  useEffect(() => {
    if (state === "check") {
      const timer = setTimeout(() => set("copy"), 1800);
      return () => clearTimeout(timer);
    }
  }, [state]);
  return (
    <span className="refValue">
      {state === "manual" ? (
        <input
          aria-label={label}
          readOnly
          autoFocus
          onFocus={(e) => e.currentTarget.select()}
          value={value}
        />
      ) : (
        <span title={value}>
          {value.length > (compact ? 9 : 18) ? (
            <>
              {value.slice(0, compact ? 4 : 8)}…{value.slice(compact ? -4 : -6)}
            </>
          ) : (
            value
          )}
        </span>
      )}
      <button
        aria-label={"Copy " + label}
        title={"Copy " + label}
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(value);
            set("check");
          } catch {
            set("manual");
          }
        }}
      >
        <Icon id={state === "check" ? "check" : "copy"} />
      </button>
      <span role="status">
        {state === "check" ? "Copied" : state === "manual" ? "Select and copy" : ""}
      </span>
    </span>
  );
}
const labels: Record<string, string> = {
  opened_at: "Account opened",
  occurred_at: "Transaction time",
  available_at: "Available from",
  valid_until: "Valid until",
  quality: "Link quality",
  request_id: "Request ID",
  reference: "Reference",
  destination: "Destination ID",
  account: "Account ID",
  kind: "Type",
};
function field(key: string, value: unknown) {
  if (value === null || value === undefined) return "—";
  const raw = String(value);
  if (
    ["opened_at", "occurred_at", "available_at", "valid_until"].includes(key) &&
    Number.isFinite(Date.parse(raw))
  )
    return (
      <time dateTime={raw} title={raw}>
        {date.format(new Date(raw))} UTC
      </time>
    );
  if (["account", "destination", "reference", "request_id"].includes(key))
    return <Identifier label={labels[key]!} value={raw} />;
  return key === "kind" ? readable(raw) : raw;
}

export function Inspector({
  selected,
  graph,
  replay,
  alert,
  payments,
  linked,
  close,
  inspect,
  expand,
}: {
  selected: Element;
  graph: Graph;
  replay: Replay | null;
  alert?: Attempt;
  payments: Attempt[];
  linked: Element[];
  close: () => void;
  inspect: (id: string) => void;
  expand: () => void;
}) {
  const account = selected.kind === "account";
  const attempt = selected.id.startsWith("attempt:");
  const id = selected.id.slice(selected.id.indexOf(":") + 1);
  const current = attempt ? payments.find((p) => p.id === id) : undefined;
  const record = selected.record;
  const payment = typeof record.amount_paise === "number";
  const status = attempt ? (current?.status ?? selected.kind) : record.status;
  const title = account
    ? "Account details"
    : payment
      ? "Transaction details"
      : readable(selected.kind) + " details";
  const name = (key: string) => displayName(key, replay);
  const score = alert?.assessment?.account_scores[id];
  const related = linked.filter((e) => e.kind === "transfer" || e.kind === "exit");
  const incoming = related.filter((e) => e.target === selected.id).length;
  const others = new Set(related.map((e) => (e.target === selected.id ? e.source : e.target)));
  const risk = rating(id, alert);
  const idLabel = account ? "Account ID" : payment ? "Transaction ID" : "Observation ID";
  const fields = Object.entries(record).filter(
    ([key]) => !["id", "amount_paise", "sender", "receiver", "status"].includes(key),
  );
  function endpoint(key: string) {
    const node = graph.nodes.find((n) => n.id === key);
    return node?.kind === "account" ? name(key.slice(8)) : (node?.label ?? key);
  }
  return (
    <section className="inspector" data-testid="element" aria-label={title}>
      <div className="inspectHead">
        <Icon id={account ? "account" : payment ? "transfer" : "link"} />
        <h3>{title}</h3>
        <button title="Close" aria-label="Close inspector" onClick={close}>
          <Icon id="close" />
        </button>
      </div>
      <div className="inspectBody">
        <div className="inspectMain">
          <strong className={payment ? "inr" : undefined} title={account ? name(id) : undefined}>
            {typeof record.amount_paise === "number"
              ? currency.format(record.amount_paise / 100)
              : account
                ? short(name(id))
                : short(String(record.reference ?? selected.label ?? id))}
          </strong>
          {status != null ? (
            <span className="inspectState" data-state={String(status)}>
              {readable(String(status))}
            </span>
          ) : account ? (
            <span className="inspectState" data-state={risk}>
              {risk === "unknown" ? "Unscored" : readable(risk)}
            </span>
          ) : null}
        </div>
        {payment && (
          <div className="parties">
            {["sender", "receiver"].map((role, i) => {
              const key = record[role];
              return (
                <div key={role}>
                  {i === 1 && <Icon id="arrow" />}
                  <span>{readable(role)}</span>
                  {typeof key === "string" ? (
                    <>
                      <strong title={name(key)}>{short(name(key))}</strong>
                      <Identifier compact label={role + " ID"} value={key} />
                    </>
                  ) : (
                    <strong>External exit</strong>
                  )}
                </div>
              );
            })}
          </div>
        )}
        <dl>
          <div>
            <dt>{idLabel}</dt>
            <dd>
              <Identifier label={idLabel} value={String(record.id ?? id)} />
            </dd>
          </div>
          {fields.map(([key, value]) => (
            <div key={key}>
              <dt>
                {key === "occurred_at" && !payment ? "Observed at" : (labels[key] ?? readable(key))}
              </dt>
              <dd>{field(key, value)}</dd>
            </div>
          ))}
          {account && (
            <>
              <div>
                <dt>Risk score</dt>
                <dd>
                  {score === undefined
                    ? "Unscored"
                    : score.toFixed(1) + " / 100 · " + alert?.assessment?.model.provider}
                </dd>
              </div>
              <div>
                <dt>Transfers</dt>
                <dd>
                  {incoming} incoming · {related.length - incoming} outgoing
                </dd>
              </div>
              <div>
                <dt>Network</dt>
                <dd>{others.size} counterparties</dd>
              </div>
              <div>
                <dt>Evidence</dt>
                <dd>
                  {graph.evidence.cycles.filter((p) => p.some((e) => e.sender === id)).length}{" "}
                  cycles · {graph.evidence.candidates.filter((p) => p.includes(id)).length}{" "}
                  candidate groups
                </dd>
              </div>
            </>
          )}
          <div>
            <dt>Graph ID</dt>
            <dd>
              <Identifier label="graph ID" value={selected.id} />
            </dd>
          </div>
        </dl>
        {(account || linked.length > 0) && (
          <div className="inspectLinks">
            <div>
              <strong>Connections · {linked.length}</strong>
              {account && <button onClick={expand}>Expand neighbors</button>}
            </div>
            {linked.map((e) => (
              <button key={e.id} onClick={() => inspect(e.id)}>
                <span title={endpoint(e.source!) + " → " + endpoint(e.target!)}>
                  {endpoint(e.source!)} → {endpoint(e.target!)}
                  <small>{readable(e.kind)}</small>
                </span>
                {typeof e.record.amount_paise === "number" && (
                  <b>{currency.format(e.record.amount_paise / 100)}</b>
                )}
                <Icon id="arrow" />
              </button>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
