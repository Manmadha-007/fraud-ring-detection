import { flushSync } from "react-dom";
import { useEffect, useRef, useState } from "react";
export type Transfer = {
  id: string;
  sender: string;
  receiver: string | null;
  amount_paise: number;
  occurred_at: string;
};
export type Evidence = {
  paths: Transfer[][];
  cycles: Transfer[][];
  candidates: string[][];
  shared: { id: string; account: string; provider: string; kind: string; reference: string }[];
  truncated: boolean;
};
type Model = { provider: "mock" | "graphsage"; version: string };
export type Replay = {
  payer: string;
  recipient: string;
  names: Record<string, string>;
  source: string;
  fingerprint: string;
};
export type Exposure = {
  member: string;
  cycle: string[];
  path: {
    id: string;
    sender: string;
    receiver: string;
    status: "settled" | "verification_required" | "held";
    at: string;
  }[];
  strength: number;
};
export type Attempt = {
  verification?: {
    transaction_id: string;
    account_id: string;
    recorded_at: string;
    expires_at: string | null;
    capture_status: "submitted" | "removed" | "skipped";
    outcome: string;
  } | null;
  settled_at: string | null;
  id: string;
  payment: { request_id: string; sender: string; receiver: string; amount_paise: number };
  status: "pending" | "declined" | "settled" | "verification_required" | "held" | "failed";
  assessment: null | {
    cutoff: string;
    model: Model;
    priority: number;
    exposures?: Record<string, Exposure>;
    account_scores: Record<string, number>;
    contributors: string[];
    policy: { verify: number; hold: number };
    reason: string;
    decision: "allow" | "verify" | "hold";
    evidence: Evidence;
  };
};
export type State = {
  capture_public?: string | null;
  available_captures?: string[];
  capture_eligible?: string[];
  revision: number;
  replay: Replay | null;
  can_replay: boolean;
  admin: boolean;
  active: string;
  choices: string[];
  policy: { hold: number; verify: number };
  model: Model;
  balances: Record<string, number>;
  payments: Attempt[];
  reviews: Record<string, { decision: { disposition: string }; recorded_at: string }>;
};
export type Element = {
  exposure_hops?: number;
  id: string;
  kind: string;
  label?: string;
  source?: string;
  target?: string;
  record: Record<string, unknown>;
};
export type Graph = { nodes: Element[]; edges: Element[]; evidence: Evidence };
type Scores = { precision: number | null; recall: number | null; f1: number | null };
export type Metrics =
  | { status: "pending" }
  | {
      status: "ready";
      model: Scores;
      baseline: Scores;
      split: string;
      dataset: string;
      accounts: number;
    };
export const origin =
  document.querySelector<HTMLMetaElement>('meta[name="ring-api"]')?.content || "";
let csrf = "",
  bearer = "";
let localKey = "";
export function unlock(value: string) {
  localKey = value;
}
export async function endLocalDemo() {
  csrf = "";
  localKey = "";
  const response = await fetch("/v1/demo/logout", {
    method: "POST",
    headers: { "X-Demo": "local" },
    signal: AbortSignal.timeout(8000),
  });
  if (!response.ok) throw new Error("Local sign-out failed");
}

export function signIn(token: string) {
  bearer = token ? "Bearer " + token.trim() : "";
}
export async function api<T>(path: string, body?: unknown, view?: string): Promise<T> {
  const headers: Record<string, string> = {};
  if (origin) headers.Authorization = bearer;
  else if (path.startsWith("review/")) {
    headers["X-Ring"] = "local";
    if (body && path.endsWith("/decisions")) headers.Authorization = "Bearer " + localKey;
  } else if (path === "demo") headers["X-Demo"] = "local";
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    if (view) headers["X-View"] = view;
    if (!origin) headers["X-CSRF-Token"] = csrf;
  }
  const r = await fetch(origin + "/v1/" + path, {
    headers,
    method: body === undefined ? "GET" : "POST",
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(90000),
  });
  if (origin && r.status === 401) window.dispatchEvent(new Event("ring-expired"));
  const result = await r.json();
  if (!r.ok)
    throw Error(
      typeof result.detail === "string"
        ? result.detail
        : "Request failed. Check the payment history before retrying.",
    );
  return result as T;
}

export function useWorkspace(inspect: boolean) {
  const [state, setState] = useState<State>();
  const [graph, setGraph] = useState<Graph>();
  const [live, setLive] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [generation, restart] = useState(0);
  const refresh = useRef(async () => {});
  useEffect(() => {
    let closed = false,
      socket: WebSocket | undefined,
      timer = 0,
      sequence = 0;
    const recover = (e: unknown) => {
      if (closed) return;
      setLive(false);
      if (e) setError(String(e));
      window.clearTimeout(timer);
      timer = window.setTimeout(connect, 3000);
    };
    let view = "";
    let entrance: Promise<unknown> | undefined;
    const load = async () => {
      const i = ++sequence;
      const current = await api<State>("workspace");
      if (closed || i !== sequence) return;
      const network = inspect && current.admin ? await api<Graph>("graph") : undefined;
      if (entrance && !document.hidden) await entrance;
      if (closed || i !== sequence) return;
      view = current.active;
      setState(current);
      setGraph(network);
    };
    refresh.current = load;
    async function connect() {
      try {
        if (!origin) csrf = (await api<{ csrf: string }>("demo")).csrf;
        await load();
        if (closed) return;
        socket = new WebSocket(
          (origin || location.origin).replace(/^http/, "ws") +
            "/v1/events?phases=1" +
            (inspect ? "&snapshot=1" : ""),
        );
        socket.onopen = () => {
          if (origin) socket?.send(bearer);
          setLive(true);
          setError("");
          load().catch((e) => setError(String(e)));
        };
        socket.onmessage = ({ data }) => {
          if (closed) return;
          const event = JSON.parse(data);
          if (event.attempt && event.view === view && inspect) {
            // Fetching after the event can skip pending on fast inference.
            const item: Attempt = JSON.parse(event.attempt);
            const edge = {
              id: "attempt:" + item.id,
              kind: item.status,
              source: "account:" + item.payment.sender,
              target: "account:" + item.payment.receiver,
              record: item.payment,
            };
            ++sequence;
            flushSync(() => {
              setState(
                (s) =>
                  s && { ...s, payments: [item, ...s.payments.filter((x) => x.id !== item.id)] },
              );
              setGraph(
                (g) => g && { ...g, edges: [edge, ...g.edges.filter((x) => x.id !== edge.id)] },
              );
            });
            const banner = document.querySelector('.focusLine[data-phase="pending"]');
            entrance = Promise.allSettled((banner?.getAnimations() ?? []).map((a) => a.finished));
            return;
          }
          load().catch((e) => setError(String(e)));
        };
        socket.onclose = () => recover(null);
      } catch (e) {
        recover(e);
      }
    }
    const renew = () => restart((n) => n + 1);
    window.addEventListener("ring-refresh", renew);
    connect();
    return () => {
      window.removeEventListener("ring-refresh", renew);
      closed = true;
      window.clearTimeout(timer);
      socket?.close();
    };
  }, [inspect, generation]);
  const run = async (path: string, body: unknown) => {
    setBusy(true);
    setError("");
    try {
      await api(path, body, state?.active);
      await refresh.current();
      return true;
    } catch (e) {
      setError(String(e));
      return false;
    } finally {
      setBusy(false);
    }
  };
  return { state, graph, live, error, setError, busy, run, retry: () => restart((n) => n + 1) };
}
export type Client = ReturnType<typeof useWorkspace> & { state: State };
export function displayName(id: string, replay: Replay | null) {
  return replay?.names[id] ?? (id.length === 1 ? "Account " + id.toUpperCase() : id);
}
