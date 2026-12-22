import { mount, update, rating } from "./motion";
import type cytoscape from "cytoscape";
import { useEffect, useRef, useState } from "react";
import { api, type Graph, type Element, type Attempt, type Replay } from "./client";

export function Network({
  data,
  alert,
  replay,
}: {
  data: Graph;
  alert?: Attempt;
  replay: Replay | null;
}) {
  const name = (id: string) => replay?.names[id] ?? id;
  const label = (node: Element) => {
    if (node.kind === "account") return name(node.label ?? "");
    if (replay && node.kind === "beneficiary") return "Shared payee";
    return node.label;
  };
  const phase = alert?.status;
  const cycle = (alert?.assessment?.evidence.cycles ?? data.evidence.cycles).find((path) =>
    path.some((e) => e.sender === (alert?.payment.receiver ?? replay?.recipient)),
  );
  const historical = new Set(cycle?.map((e) => "event:" + e.id));
  const active = alert ? (phase === "settled" ? "event:" : "attempt:") + alert.id : "";
  const nodes = data.nodes.map((n) => ({ ...n, label: label(n) }));
  const [selected, select] = useState<Element>();
  const linked =
    selected && data.edges.filter((e) => e.source === selected.id || e.target === selected.id);
  const anchor = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (alert?.id) anchor.current?.scrollIntoView({ block: "start" });
  }, [alert?.id]);
  const root = useRef<HTMLDivElement>(null);
  const engine = useRef<cytoscape.Core | null>(null);

  const [error, fail] = useState("");
  const serial = useRef(0);
  async function inspect(id: string, collection: string) {
    const n = ++serial.current;
    try {
      const item = await api<Element>("graph/" + collection + "?key=" + encodeURIComponent(id));
      if (n === serial.current) {
        select(item);
        fail("");
      }
    } catch (e) {
      fail(String(e));
    }
  }
  const evidence = data.evidence;
  const paths = [...evidence.cycles, ...evidence.paths];
  const [path, choose] = useState<string[]>([]);
  const [extra, expand] = useState<string[]>([]);
  const [isolate, only] = useState(false);
  const layer = useRef<HTMLCanvasElement>(null);
  const previous = useRef("");
  const focusKey = [alert?.id, phase, path.join(), isolate, extra.join()].join("|");
  const key = selected?.id.slice(8) ?? "";
  const selection = selected?.id ?? "";
  const scores = alert?.assessment?.account_scores;
  const related = linked?.filter((e) => e.kind === "transfer" || e.kind === "exit") ?? [];
  const pick = useRef((id: string) => {});
  pick.current = (id) => {
    if (!id) {
      serial.current++;
      select(undefined);
      return;
    }
    inspect(id, nodes.some((n) => n.id === id) ? "nodes" : "edges");
  };
  useEffect(() => {
    const chart = mount(root.current!, layer.current!, (id) => pick.current(id));
    engine.current = chart.cy;
    return () => {
      serial.current++;
      chart.dispose();
      engine.current = null;
    };
  }, []);
  useEffect(() => {
    serial.current++;
    choose([]);
    only(false);
    expand([]);
    select(undefined);
  }, [alert?.id, replay?.payer]);
  useEffect(() => {
    const cy = engine.current;
    if (!cy) return;
    const marked = new Set(
      path.length
        ? path
        : alert?.assessment?.decision !== "allow" && alert?.assessment
          ? [...historical, ...alert.assessment.evidence.paths.flat().map((p) => "event:" + p.id)]
          : [],
    );
    const preferred = new Set([active, selection, ...marked, ...extra, ...historical]);
    const order = [...preferred];
    const ordered = [...data.edges].sort(
      (a, b) =>
        (preferred.has(a.id) ? order.indexOf(a.id) : Infinity) -
        (preferred.has(b.id) ? order.indexOf(b.id) : Infinity),
    );
    const visible = new Set<string>();
    const edges: Element[] = [];
    if (!isolate && selection && !selected?.source) visible.add(selection);
    for (const e of ordered) {
      if (isolate && !path.includes(e.id) && e.id !== active) continue;
      if (edges.length >= 60) break;
      if (visible.size >= 23 && (!visible.has(e.source!) || !visible.has(e.target!))) continue;
      visible.add(e.source!);
      visible.add(e.target!);
      edges.push(e);
    }
    if (!isolate)
      for (const n of nodes) {
        if (visible.size >= 24) break;
        if (!alert && n.id === "account:" + replay?.payer) continue;
        visible.add(n.id);
      }
    update(
      cy,
      nodes.filter((n) => visible.has(n.id)),
      edges,
      alert,
      replay,
      marked,
      historical,
      selection,
      previous.current !== focusKey,
    );
    previous.current = focusKey;
  }, [data, focusKey, selection]);
  function reset() {
    serial.current++;
    choose([]);
    only(false);
    select(undefined);
    expand([]);
    engine.current?.fit(undefined, 32);
  }
  function zoom(multiplier: number) {
    const cy = engine.current;
    if (cy)
      cy.zoom({
        level: cy.zoom() * multiplier,
        renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 },
      });
  }
  return (
    <section className="panel network">
      <div className="line">
        <h2>Payment network</h2>
        <div className="tools">
          <button aria-label="Zoom out" onClick={() => zoom(0.8)}>
            −
          </button>
          <button aria-label="Zoom in" onClick={() => zoom(1.25)}>
            +
          </button>
          <button onClick={reset}>Reset</button>
          <button onClick={() => engine.current?.fit(undefined, 28)}>Fit</button>
        </div>
      </div>
      <div ref={anchor} className="focusLine" data-phase={phase}>
        {alert ? (
          <>
            <b>
              {name(alert.payment.sender)} → {name(alert.payment.receiver)}
            </b>{" "}
            · ₹{(alert.payment.amount_paise / 100).toFixed(2)} · {alert.status.replaceAll("_", " ")}
          </>
        ) : replay ? (
          "Historical transfers · new payer has no prior activity"
        ) : (
          "Settled history"
        )}
      </div>
      <div className="stage" data-phase={phase}>
        <div className="canvas" ref={root} aria-label="Interactive network" />
        <canvas className="signals" ref={layer} aria-hidden="true" />
      </div>
      <div className="keyline">
        <span>✓ Normal</span>
        <span>○ Unscored</span>
        <span>! Review</span>
        <span>!! High</span>
        <span>X New payer</span>
        <span>↻ Cycle</span>
      </div>
      <div className="legend">
        → Settled　┄⊣ Attempt　┄■ Held　··· Context　<span className="coral">Cycle</span>　
        <span className="rose">Elevated attempt</span>
      </div>
      <div className="line">
        <button
          onClick={() => {
            choose(isolate ? [] : historical.size ? [...historical] : path);
            expand([]);
            select(undefined);
            only(!isolate);
          }}
          disabled={!historical.size && !path.length}
        >
          {isolate ? "Show neighborhood" : historical.size ? "Isolate cycle" : "Isolate path"}
        </button>
        <small>Up to 24 nodes · 60 links</small>
      </div>
      {cycle && alert?.assessment && (
        <p className="coral">Suspicious network detected · {cycle.length} ordered transfers</p>
      )}
      <label>
        Inspect a node or edge
        <select
          value={selected?.id ?? ""}
          onChange={(e) => {
            const id = e.target.value;
            if (id) inspect(id, data.nodes.some((x) => x.id === id) ? "nodes" : "edges");
            else select(undefined);
          }}
        >
          <option value="">Select on the graph or here</option>
          {[...nodes, ...data.edges].map((el) => (
            <option key={el.id} value={el.id}>
              {el.kind} · {el.label ?? el.id}
            </option>
          ))}
        </select>
      </label>
      {error && <p>{error}</p>}
      {selected && (
        <div className="detail" data-testid="element">
          <b>
            {selected.kind} · {selected.id}
          </b>
          {selected.kind === "account" && (
            <>
              <h3>
                {name(key)} · {rating(key, alert)} · {scores?.[key]?.toFixed(1) ?? "No score"}{" "}
                {scores?.[key] !== undefined && alert?.assessment?.model.provider}
              </h3>
              <p>
                {related.filter((e) => e.target === selection).length} incoming ·{" "}
                {related.filter((e) => e.source === selection).length} outgoing ·{" "}
                {new Set(related.map((e) => (e.target === selection ? e.source : e.target))).size}{" "}
                counterparties
              </p>
              <p>
                {evidence.cycles.filter((p) => p.some((e) => e.sender === key)).length} cycles ·{" "}
                {evidence.candidates.filter((p) => p.includes(key)).length} candidate groups
              </p>
              <button
                onClick={() => {
                  const ids = linked?.map((e) => e.id) ?? [];
                  expand(ids);
                  choose(ids);
                  only(false);
                }}
              >
                Expand neighbors
              </button>
            </>
          )}
          {linked?.map((edge) => (
            <button key={edge.id} onClick={() => inspect(edge.id, "edges")}>
              {name(edge.source!.replace(/^account:/, ""))} →{" "}
              {name(edge.target!.replace(/^account:/, ""))} · {edge.kind}{" "}
              {typeof edge.record.amount_paise === "number" &&
                " ₹" + (edge.record.amount_paise / 100).toFixed(2)}
            </button>
          ))}
          {Object.entries(selected.record).map(([k, v]) => (
            <div key={k}>
              {k} <strong>{String(v ?? "—")}</strong>
            </div>
          ))}
        </div>
      )}
      <h3>Candidate rings · {evidence.candidates.length}</h3>
      {evidence.candidates.map((group) => (
        <p key={JSON.stringify(group)}>Core · {group.map(name).join(" / ")}</p>
      ))}
      <p>
        Scores use the selected assessment’s thresholds. A shared link alone does not establish
        fraud.
      </p>
      <details>
        <summary>Ordered paths and cycles ({paths.length})</summary>
        {evidence.truncated && <p>Search limit reached. Some paths may be missing.</p>}
        {paths.slice(0, 100).map((path, i) => (
          <p key={i}>
            <button
              onClick={() => {
                choose(path.map((p) => "event:" + p.id));
                only(false);
              }}
            >
              Trace path {i + 1}
            </button>{" "}
            {name(path[0]!.sender)} → {path.map((p) => name(p.receiver ?? "Exit")).join(" → ")}
            <br />
            {path.map((p) => p.id).join(" · ")}
          </p>
        ))}
        {paths.length > 100 && <p>Showing the first 100 paths.</p>}
      </details>
    </section>
  );
}
