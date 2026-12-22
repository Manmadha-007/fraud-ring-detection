import { Inspector } from "./Inspector";
import { displayName } from "./client";
import { graphColors, palette, mount, update } from "./motion";
import type cytoscape from "cytoscape";
import { useEffect, useRef, useState } from "react";
import { api, type Graph, type Element, type Attempt, type Replay } from "./client";

export function Network({
  data,
  alert,
  replay,
  payments,
  trace,
  clearTrace,
  onClear,
  onInspect,
}: {
  payments: Attempt[];
  trace: string[];
  clearTrace: () => void;
  onClear: () => void;
  onInspect: () => void;
  data: Graph;
  alert?: Attempt;
  replay: Replay | null;
}) {
  const name = (id: string) => displayName(id, replay);
  const label = (node: Element) => {
    if (node.kind === "account") return name(node.label ?? "");
    if (replay && node.kind === "beneficiary") return "Shared payee";
    return node.label;
  };
  const phase = alert?.status;
  const cycle = (alert?.assessment?.evidence.cycles ?? data.evidence.cycles).find((path) =>
    path.some((e) => e.sender === (alert?.payment.receiver ?? replay?.recipient)),
  );
  const exposures = Object.values(alert?.assessment?.exposures ?? {});
  const historical = new Set(
    (cycle?.map((e) => e.id) ?? exposures[0]?.cycle ?? []).map((id) => "event:" + id),
  );
  const active = alert ? (phase === "settled" ? "event:" : "attempt:") + alert.id : "";
  const nodes = data.nodes.map((n) => ({ ...n, label: label(n) }));
  const [selected, select] = useState<Element>();
  const linked =
    selected && data.edges.filter((e) => e.source === selected.id || e.target === selected.id);
  const [full, toggle] = useState(false);
  const tip = useRef<HTMLDivElement>(null);
  const more = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const close = (e: KeyboardEvent) => {
      if (e.key === "Escape") toggle(false);
    };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);
  const root = useRef<HTMLDivElement>(null);
  const engine = useRef<cytoscape.Core | null>(null);

  const [error, fail] = useState("");
  const serial = useRef(0);
  async function inspect(id: string, collection: string) {
    onInspect();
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
  const selection = selected?.id ?? "";
  const pick = useRef((id: string) => {});
  pick.current = (id) => {
    if (!id) {
      reset();
      return;
    }
    inspect(id, nodes.some((n) => n.id === id) ? "nodes" : "edges");
  };
  useEffect(() => {
    const chart = mount(root.current!, layer.current!, (id) => pick.current(id));
    engine.current = chart.cy;
    chart.cy.on("mouseover", "node", (ev) => {
      const node = ev.target;
      const el = tip.current!;
      const pos = node.renderedPosition();
      el.textContent = node.data("info");
      el.style.left = Math.max(4, Math.min(chart.cy.width() - 205, pos.x + 26)) + "px";
      el.style.top = Math.max(4, pos.y - 78) + "px";
      el.hidden = false;
    });
    chart.cy.on("mouseout tap pan zoom drag", () => {
      if (tip.current) tip.current.hidden = true;
    });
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
    if (trace.length) {
      choose(trace);
      only(false);
      expand([]);
      select(undefined);
      serial.current++;
    }
  }, [trace]);
  useEffect(() => {
    const cy = engine.current;
    if (!cy) return;
    const exposureEdges = exposures.flatMap((hit) => [
      ...hit.cycle.map((id) => "event:" + id),
      ...hit.path.map(
        (edge) =>
          (data.edges.some((e) => e.id === "event:" + edge.id) ? "event:" : "attempt:") + edge.id,
      ),
    ]);
    const marked = new Set(
      path.length
        ? path
        : alert?.assessment?.decision !== "allow" && alert?.assessment
          ? exposureEdges.length
            ? exposureEdges
            : [...historical, ...alert.assessment.evidence.paths.flat().map((p) => "event:" + p.id)]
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
      if (edges.length >= 60) break;
      if (visible.size >= 23 && (!visible.has(e.source!) || !visible.has(e.target!))) continue;
      visible.add(e.source!);
      visible.add(e.target!);
      edges.push(e);
    }
    for (const n of nodes) {
      if (visible.size >= 24) break;
      if (!alert && n.id === "account:" + replay?.payer) continue;
      visible.add(n.id);
    }
    update(
      cy,
      nodes.filter((n) => visible.has(n.id)),
      edges,
      payments,
      alert,
      replay,
      marked,
      new Set(
        [...evidence.cycles, ...(alert?.assessment?.evidence.cycles ?? [])]
          .flat()
          .map((e) => "event:" + e.id),
      ),
      selection,
      previous.current !== focusKey,
      path.length > 0,
      isolate,
    );
    previous.current = focusKey;
  }, [data, payments, focusKey, selection]);
  function reset() {
    onClear();
    clearTrace();
    if (more.current) more.current.open = false;
    serial.current++;
    choose([]);
    only(false);
    select(undefined);
    expand([]);
    engine.current?.stop().fit(undefined, 32);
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
    <section
      className={"panel network" + (full ? " expanded" : "")}
      data-isolate={isolate}
      data-trace={path.length}
    >
      <div className="line">
        <h2>Payment network</h2>
        <div className="tools">
          <button
            disabled={!historical.size && !path.length}
            onClick={() => {
              onInspect();
              choose(isolate ? [] : historical.size ? [...historical] : path);
              expand([]);
              select(undefined);
              only(!isolate);
              clearTrace();
            }}
          >
            {isolate ? "Show neighborhood" : historical.size ? "Isolate cycle" : "Isolate path"}
          </button>
          <button onClick={reset}>Reset</button>
          <button
            aria-label={full ? "Exit fullscreen" : "Fullscreen graph"}
            onClick={() => toggle(!full)}
          >
            <svg
              width="17"
              height="17"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              viewBox="0 0 24 24"
            >
              <path
                d={
                  full
                    ? "M9 3v6H3m12-6v6h6M9 21v-6H3m12 6v-6h6"
                    : "M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6"
                }
              />
            </svg>
          </button>
        </div>
      </div>
      <div className="stage" data-phase={phase}>
        <div className="tools floatTools">
          <button aria-label="Zoom out" onClick={() => zoom(0.8)}>
            −
          </button>
          <button aria-label="Zoom in" onClick={() => zoom(1.25)}>
            +
          </button>

          <button onClick={() => engine.current?.fit(undefined, 28)}>Fit</button>
        </div>
        <div ref={tip} hidden className="hoverTip" />
        <div className="focusLine" data-phase={phase}>
          {alert ? (
            <>
              <b>
                {name(alert.payment.sender)} → {name(alert.payment.receiver)}
              </b>{" "}
              · ₹{(alert.payment.amount_paise / 100).toFixed(2)} ·{" "}
              {alert.status.replaceAll("_", " ")}
            </>
          ) : replay ? (
            "Historical transfers · new payer has no prior activity"
          ) : (
            "Settled history"
          )}
        </div>
        <div className="canvas" ref={root} aria-label="Interactive network" />
        <canvas className="signals" ref={layer} aria-hidden="true" />
      </div>
      <div className="graphBottom">
        <div className="graphKey">
          {Object.entries(palette).map(([key, [color, symbol, label]]) => (
            <span key={key}>
              <b style={{ color }}>{symbol}</b>
              {label}
            </span>
          ))}
          <span className="candidate">
            <b style={{ color: graphColors.candidate }}>↻</b>Candidate cycle
          </span>
          <span>
            <b style={{ color: graphColors.history }}>→</b>History
          </span>
          <span className="settledEdge">
            <b style={{ color: graphColors.allowed }}>→</b>Allowed
          </span>
          <span>
            <b style={{ color: graphColors.pending }}>┄⊣</b>Pending
          </span>
          <span className="verify">
            <b style={{ color: graphColors.candidate }}>┄⊣</b>Verify
          </span>
          <span>
            <b style={{ color: graphColors.high }}>┄■</b>Held
          </span>
          <span>
            <b style={{ color: graphColors.history }}>···</b>Shared
          </span>
        </div>
        <div className="graphOptions">
          <label>
            <span>Inspect a node or edge</span>
            <select
              value={selected?.id ?? ""}
              onChange={(e) => {
                const id = e.target.value;
                if (id) inspect(id, data.nodes.some((x) => x.id === id) ? "nodes" : "edges");
                else reset();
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
          <details className="pathsMenu" ref={more}>
            <summary>Network evidence</summary>
            <div className="popover">
              <button
                onClick={() => {
                  if (more.current) more.current.open = false;
                }}
              >
                Close
              </button>
              <p>
                Up to 24 nodes · 60 links. Green arrows show settled Allow payments. Amber arrows
                mark candidate cycles or payments settled after verification. Gray history lacks an
                assessment. Dashed lines are unsettled attempts. The ↻ badge identifies cycle
                members. Cycle membership alone does not establish fraud. Account badges reflect
                individual scores only.
              </p>
              {cycle && alert?.assessment && (
                <p>Candidate cycle · {cycle.length} ordered transfers</p>
              )}
              <h3>Candidate rings · {evidence.candidates.length}</h3>
              {evidence.candidates.map((group) => (
                <p key={JSON.stringify(group)}>Core · {group.map(name).join(" / ")}</p>
              ))}
              <p>
                Scores use the selected assessment’s thresholds. A shared link alone does not
                establish fraud.
              </p>
              <details>
                <summary>Ordered paths and cycles ({paths.length})</summary>
                {evidence.truncated && <p>Search limit reached. Some paths may be missing.</p>}
                {paths.slice(0, 100).map((path, i) => (
                  <p key={i}>
                    <button
                      onClick={() => {
                        onInspect();
                        clearTrace();
                        if (more.current) more.current.open = false;
                        choose(path.map((p) => "event:" + p.id));
                        only(false);
                      }}
                    >
                      Trace path {i + 1}
                    </button>{" "}
                    {name(path[0]!.sender)} →{" "}
                    {path.map((p) => name(p.receiver ?? "Exit")).join(" → ")}
                    <br />
                    {path.map((p) => p.id).join(" · ")}
                  </p>
                ))}
                {paths.length > 100 && <p>Showing the first 100 paths.</p>}
              </details>
            </div>
          </details>
        </div>
      </div>
      {error && <p>{error}</p>}
      {selected && (
        <Inspector
          key={selected.id}
          selected={data.edges.find((e) => e.id === selected.id) ?? selected}
          graph={data}
          payments={payments}
          replay={replay}
          alert={alert}
          linked={linked ?? []}
          close={reset}
          inspect={(id) => inspect(id, "edges")}
          expand={() => {
            const ids = linked?.map((e) => e.id) ?? [];
            expand(ids);
            choose(ids);
            only(false);
          }}
        />
      )}
    </section>
  );
}
