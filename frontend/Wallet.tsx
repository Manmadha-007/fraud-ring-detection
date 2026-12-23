import { Arrow } from "./Arrow";
import { useState, useRef, useEffect, type ReactNode } from "react";
import type { Client, Attempt } from "./client";
import "./wallet.css";
import { CaptureSheet } from "./Capture";

const money = (paise: number) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(paise / 100);
const paths = {
  shield: "M12 2 21 6v6q-1 7-9 10-8-3-9-10V6Z M8 12l3 3 5-6",
  inbox: "M3 14 6 5h12l3 9v5H3ZM3 14h5l2 3h4l2-3h5 M12 3v9m-3-3 3 3 3-3",
  lock: "M6 10h12v11H6Z M8 10V7a4 4 0 018 0v3 M12 14v3",
  check: "M4 12l5 5 11-11",
  stop: "M12 7v6m0 4v.2 M12 2a10 10 0 1 0 .01 0",
  clock: "M12 7v5l4 2 M12 2a10 10 0 1 0 .01 0",
  wave: "M5 9q3 3 0 6 M9 6q5 6 0 12 M13 3q7 9 0 18",
};
function Icon({ id }: { id: keyof typeof paths }) {
  return (
    <svg
      aria-hidden="true"
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.9"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={paths[id]} />
    </svg>
  );
}
function Phone({
  role,
  name,
  balance,
  children,
  selector,
  sheet,
}: {
  role: "Sender" | "Receiver";
  name: string;
  balance: number;
  children: ReactNode;
  selector?: ReactNode;
  sheet?: ReactNode;
}) {
  const [time, clock] = useState(new Date());
  useEffect(() => {
    const handle = setInterval(() => clock(new Date()), 15000);
    return () => clearInterval(handle);
  }, []);
  return (
    <section className={"handset " + role} aria-label={role + " wallet"}>
      <div className="glass">
        <div className="systemBar" aria-hidden="true">
          <b>{time.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}</b>
          <i />
          <svg width="52" height="14" viewBox="0 0 52 14" fill="currentColor">
            <path d="M1 12V9h2v3zm4 0V7h2v5zm4 0V4h2v8zm4 0V2h2v10zM18 5q7-7 14 0l-7 7zM36 3h14v8H36zm15 2h1v4h-1z" />
          </svg>
        </div>
        <div className="inside" inert={!!sheet}>
          <div className="profile">
            <span>{name.slice(0, 1).toUpperCase()}</span>
            <div>
              <small>{role}</small>
              {selector ?? <b title={name}>{name}</b>}
            </div>
            <Icon id="shield" />
          </div>
          <div className="funds">
            <svg
              className="ripples"
              viewBox="0 0 320 120"
              preserveAspectRatio="none"
              aria-hidden="true"
            >
              {Array.from({ length: 23 }, (_, i) => (
                <path
                  key={i}
                  d={`M-20 ${72 + i * 4} Q130 ${173 - i * 3} 206 ${87 + i * 1.7}T340 ${10 + i * 3}`}
                />
              ))}
            </svg>
            <div>
              Simulated balance <Icon id="wave" />
            </div>
            <strong>{money(balance)}</strong>
            <div className="cardFoot">
              threadturn <span>INR</span>
            </div>
          </div>
          {children}
        </div>
        {sheet}
      </div>
    </section>
  );
}
type Phase = Attempt["status"] | "ready" | "error";
const captions: Record<Phase, string> = {
  ready: "Ready to send",
  pending: "Checking payment",
  verification_required: "Verify to continue",
  held: "Payment held",
  settled: "Payment settled",
  failed: "Payment failed",
  declined: "Payment declined",
  error: "Check status",
};
function Corridor({
  phase,
  amount,
  arrive,
  finish,
  arriving,
  done,
}: {
  phase: Phase;
  amount: number;
  arrive: () => void;
  finish: () => void;
  arriving: boolean;
  done: boolean;
}) {
  const open = phase !== "ready";
  return (
    <div className="corridor" data-done={done} data-phase={phase} aria-live="polite">
      {open && (
        <>
          <div className="wire">
            <i />
            <i />
            <i />
          </div>
          <div
            className={
              "parcel " +
              (arriving
                ? "approach"
                : phase === "settled"
                  ? done
                    ? "landed"
                    : "deliver"
                  : "waiting")
            }
            onAnimationEnd={(e) => {
              if (e.animationName === "approach") arrive();
              if (e.animationName === "deliver") finish();
            }}
          ></div>
          <b className="tagAmount">{money(amount)}</b>
        </>
      )}
      <div className="gate">
        <Icon
          id={
            phase === "settled"
              ? "check"
              : phase === "held"
                ? "lock"
                : phase === "verification_required"
                  ? "stop"
                  : "shield"
          }
        />
      </div>
      <div className="gateLabel">
        <strong>Threadturn</strong>
        <span>{phase === "settled" && !done ? "Sending payment" : captions[phase]}</span>
      </div>
    </div>
  );
}
export function Wallet({ client: c }: { client: Client }) {
  const { balances, payments, replay } = c.state;
  const accounts = Object.keys(balances);
  const name = (id: string) =>
    replay?.names[id] ?? (id.length === 1 ? "Account " + id.toUpperCase() : id);
  const [from, setFrom] = useState(replay?.payer ?? accounts[0]!);
  const [to, setTo] = useState(replay?.recipient ?? accounts[1] ?? "");
  const [value, setValue] = useState(replay ? "300" : "");
  const [flight, launch] = useState<{ id: string; amount: number }>();
  const [review, setReview] = useState<string>();
  const [arriving, approach] = useState(false);
  const [done, land] = useState(false);
  const lock = useRef(false);
  const before = useRef(balances);
  const pair = payments.filter((i) => i.payment.sender === from && i.payment.receiver === to);
  const item = flight ? pair.find((i) => i.payment.request_id === flight.id) : pair[0];
  const phase: Phase = !flight
    ? "ready"
    : arriving
      ? "pending"
      : (item?.status ?? (c.busy ? "pending" : "error"));
  // Fast responses may already contain a credit during the approach animation.
  const delivering = phase === "settled" && !done;
  const displayed = arriving || delivering ? before.current : balances;
  const locked =
    c.busy ||
    arriving ||
    phase === "pending" ||
    delivering ||
    (!flight && item?.status === "pending");
  const amount = flight?.amount ?? item?.payment.amount_paise ?? 0;
  function clear() {
    setReview(undefined);
    launch(undefined);
    approach(false);
    land(false);
    c.setError("");
  }
  function send(id: string, paise: number) {
    if (lock.current || locked || !to) return;
    before.current = balances;
    lock.current = true;
    launch({ id, amount: paise });
    approach(true);
    land(false);
    void c
      .run("payments", { request_id: id, sender: from, receiver: to, amount_paise: paise })
      .then((ok) => {
        if (ok) setValue("");
      })
      .finally(() => {
        lock.current = false;
      });
  }
  function act(i: Attempt, approve: boolean) {
    if (lock.current || c.busy) return;
    before.current = balances;
    lock.current = true;
    setTo(i.payment.receiver);
    launch({ id: i.payment.request_id, amount: i.payment.amount_paise });
    land(false);
    void c.run("payments/" + i.id + "/verify", { approve }).finally(() => {
      lock.current = false;
    });
  }
  function history(account: string, sender: boolean) {
    const list = payments.filter(
      (i) =>
        !((arriving || delivering) && i === item) &&
        [i.payment.sender, i.payment.receiver].includes(account),
    );
    return (
      <div className="activity">
        <h3>
          Recent activity <span>{list.length}</span>
        </h3>
        {!list.length && (
          <div className="emptyLog">
            <Icon id="clock" />
            No payments yet
          </div>
        )}
        {list.map((i) => {
          const outgoing = i.payment.sender === account;
          const other = outgoing ? i.payment.receiver : i.payment.sender;
          return (
            <div className="entry" key={i.id}>
              <details>
                <summary>
                  <span className={outgoing ? "out" : "in"}>
                    <Arrow direction="out" />
                  </span>
                  <div>
                    {outgoing ? "To " : "From "}
                    {name(other)}
                    <small>{i.status.replaceAll("_", " ")}</small>
                  </div>
                  <b>{money(i.payment.amount_paise)}</b>
                </summary>
                <small>
                  Ref · {i.id.slice(0, 8)}{" "}
                  {i.assessment &&
                    " · " + i.assessment.model.provider + " · " + i.assessment.reason}
                </small>
              </details>
              {sender && outgoing && i.status === "pending" && !c.busy && (
                <button
                  onClick={() => {
                    land(false);
                    before.current = balances;
                    setTo(other);
                    launch({ id: i.payment.request_id, amount: i.payment.amount_paise });
                    void c.run("payments", i.payment);
                  }}
                >
                  Resume pending check <Arrow direction="right" />
                </button>
              )}
              {sender && outgoing && i.status === "verification_required" && i !== item && (
                <button
                  disabled={locked}
                  onClick={() => {
                    clear();
                    setTo(other);
                    launch({ id: i.payment.request_id, amount: i.payment.amount_paise });
                  }}
                >
                  Review payment <Arrow direction="right" />
                </button>
              )}
            </div>
          );
        })}
      </div>
    );
  }
  const verify = item?.status === "verification_required" && !arriving;
  const status = flight ? phase : verify || item?.status === "pending" ? item?.status : undefined;
  const received = status === "settled" && (!flight || done);
  return (
    <div className="duo">
      <Phone
        role="Sender"
        sheet={
          verify && item && review === item.id ? (
            <CaptureSheet
              key={item.id}
              item={item}
              client={c}
              amount={money(item.payment.amount_paise)}
              recipient={name(item.payment.receiver)}
              close={() => setReview(undefined)}
              approve={() => {
                setReview(undefined);
                act(item, true);
              }}
            />
          ) : null
        }
        name={name(from)}
        balance={displayed[from] ?? 0}
        selector={
          <select
            aria-label="From account"
            value={from}
            disabled={locked}
            onChange={(e) => {
              clear();
              setFrom(e.target.value);
              if (e.target.value === to) setTo(from);
              setValue("");
            }}
          >
            {accounts.map((a) => (
              <option key={a} value={a}>
                {name(a)}
              </option>
            ))}
          </select>
        }
      >
        {verify && item ? (
          <div className="review" data-phase="verification_required">
            <b>Verify {money(amount)}</b>
            <p>Send to {name(to)}? Confirm only if you recognize this simulated payment.</p>
            <button className="primary" disabled={locked} onClick={() => setReview(item.id)}>
              Verify payment <Arrow direction="right" />
            </button>
            <button disabled={locked} onClick={() => act(item, false)}>
              Decline
            </button>
          </div>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send(
                phase === "error" && flight ? flight.id : crypto.randomUUID(),
                Math.round(Number(value) * 100),
              );
            }}
          >
            <label>
              Recipient
              <select
                required
                aria-label="Recipient"
                value={to}
                disabled={locked}
                onChange={(e) => {
                  clear();
                  setTo(e.target.value);
                }}
              >
                {accounts
                  .filter((a) => a !== from)
                  .map((a) => (
                    <option key={a} value={a}>
                      {name(a)}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Amount in rupees
              <input
                type="number"
                inputMode="decimal"
                min=".01"
                max={(balances[from] ?? 0) / 100}
                step=".01"
                placeholder="0.00"
                required
                disabled={locked}
                value={value}
                onChange={(e) => {
                  clear();
                  setValue(e.target.value);
                }}
              />
            </label>
            <button className="primary" disabled={locked || !to}>
              {locked ? "Processing…" : phase === "error" ? "Retry payment" : "Send payment"}{" "}
              <Arrow direction="out" />
            </button>
          </form>
        )}
        {status && !verify && (
          <div role="status" className="notice" data-phase={status}>
            {status === "held"
              ? "Held for review. No money moved."
              : delivering
                ? "Sending payment"
                : captions[status]}
          </div>
        )}
        {history(from, true)}
      </Phone>
      <Corridor
        key={flight?.id ?? "idle"}
        phase={phase}
        amount={amount}
        arriving={arriving}
        done={done}
        arrive={() => approach(false)}
        finish={() => land(true)}
      />
      <Phone role="Receiver" name={name(to)} balance={displayed[to] ?? 0}>
        <div className="incoming" data-phase={status ?? "ready"} role="status">
          <span>
            <Icon
              id={
                received
                  ? "check"
                  : status === "held"
                    ? "lock"
                    : status === "pending"
                      ? "clock"
                      : "inbox"
              }
            />
          </span>
          <b>
            {received
              ? "Payment received"
              : status === "settled"
                ? "Incoming payment"
                : status === "verification_required"
                  ? "Awaiting verification"
                  : status
                    ? captions[status]
                    : "Awaiting payment"}
          </b>
          {status && <strong>{money(amount)}</strong>}
          <small>{status ? "From " + name(from) : "Incoming payments will appear here"}</small>
          {status && !received && status !== "settled" && <small>No credit confirmed</small>}
        </div>
        {history(to, false)}
      </Phone>
    </div>
  );
}
