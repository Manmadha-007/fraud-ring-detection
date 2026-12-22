import cytoscape from "cytoscape";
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
  const ring = new Set(cycle?.map((e) => "account:" + e.sender));
  const active = alert ? (phase === "settled" ? "event:" : "attempt:") + alert.id : "";
  const highlighted = alert && ["pending", "held", "verification_required"].includes(alert.status);
  const nodes = data.nodes.map((n) => ({ ...n, label: label(n) }));
  const [selected, select] = useState<Element>();
  const linked =
    selected && data.edges.filter((e) => e.source === selected.id || e.target === selected.id);
  const anchor = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (alert?.id) anchor.current?.scrollIntoView({ block: "nearest" });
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
  const members = new Set(evidence.candidates.flat().map((x) => "account:" + x));
  const paths = [...evidence.cycles, ...evidence.paths];
  const witness = new Set(
    (alert?.assessment?.evidence.paths ?? paths).flat().map((x) => "event:" + x.id),
  );
  useEffect(() => {
    const positions: Record<string, { x: number; y: number }> = {};
    if (replay) {
      const target = "account:" + replay.recipient;
      positions[target] = { x: 0, y: 0 };
      positions["account:" + replay.payer] = { x: -170, y: 0 };
      const partners = [...ring].filter((id) => id !== target);
      partners.forEach((id, i) => (positions[id] = { x: 145, y: i === 0 ? -72 : 72 }));
      const outer = nodes.filter((n) => !positions[n.id]);
      outer.forEach((n, i) => {
        const angle = (2 * Math.PI * i) / outer.length;
        positions[n.id] = { x: 315 * Math.cos(angle), y: 183 * Math.sin(angle) };
      });
    }
    const cy = cytoscape({
      container: root.current!,
      minZoom: 0.15,
      maxZoom: 4,
      elements: [...nodes, ...data.edges].map((item) => ({
        data: { ...item, ...((item.label?.length ?? 0) > 3 ? { longLabel: 1 } : {}) },
        classes: [
          item.kind,
          members.has(item.id) ? "core" : "",
          witness.has(item.id) && alert ? "traceEdge" : "",
          item.id === active ? "current" : "",
          historical.has(item.id) ? "historical" : "",
          ring.has(item.id) ? "ringMember" : "",
          item.id === "account:" + alert?.payment.receiver && highlighted ? "recipient" : "",
        ].join(" "),
      })),
      layout: replay
        ? { name: "preset", positions, padding: 26 }
        : { name: "circle", padding: 28, radius: Math.max(106, data.nodes.length * 14) },
      style: [
        {
          selector: "node",
          style: {
            "background-color": "#146860",
            "border-color": "#67e6c3",
            "border-width": 2,
            label: "data(label)",
            color: "#ebffff",
            "font-size": 15,
            "text-valign": "bottom",
            "text-margin-y": 7,
            width: 37,
            height: 37,
          },
        },
        {
          selector: "node.account",
          style: {
            "text-valign": "center",
            "text-margin-y": 0,
            "font-weight": "bold",
            "font-size": 16,
          },
        },
        {
          selector: "node.account[longLabel]",
          style: { "text-valign": "bottom", "text-margin-y": 6, "font-size": 13 },
        },
        {
          selector: "node.device",
          style: {
            shape: "round-rectangle",
            "background-color": "#394783",
            "border-color": "#acbaff",
          },
        },
        {
          selector: "node.beneficiary,node.exit",
          style: { shape: "diamond", "background-color": "#755391", "border-color": "#e4b2ff" },
        },
        {
          selector: "edge",
          style: {
            width: 2,
            "curve-style": "bezier",
            "line-color": "#659baf",
            "target-arrow-color": "#659baf",
            "target-arrow-shape": "triangle",
          },
        },
        {
          selector: "edge.device, edge.beneficiary",
          style: { "line-style": "dotted", "target-arrow-shape": "none", "line-color": "#c5a4fb" },
        },
        {
          selector: ".held,.verification_required,.pending",
          style: {
            "line-style": "dashed",
            "line-color": "#fbac69",
            "target-arrow-color": "#fbac69",
          },
        },
        {
          selector: ".traceEdge",
          style: { "line-color": "#ffd381", "target-arrow-color": "#ffd381", width: 4 },
        },
        { selector: ".core", style: { "border-width": 4, "border-color": "#ffd381" } },
        {
          selector: "node.recipient",
          style: { "background-color": "#b94d40", "border-color": "#ffab95" },
        },
        {
          selector: "edge.historical",
          style: {
            "line-color": "#ff996d",
            "target-arrow-color": "#ff996d",
            width: 4,
            "z-index": 9,
          },
        },
        { selector: "node.ringMember", style: { "border-width": 4, "border-color": "#ff996d" } },
        {
          selector: "edge.current",
          style: { width: 5, "z-index": 15, "line-dash-pattern": [12, 6], "arrow-scale": 1.4 },
        },
        {
          selector: "edge.held,edge.verification_required",
          style: { "line-color": "#ff596d", "target-arrow-color": "#ff596d" },
        },
        {
          selector: "edge.pending",
          style: { "line-color": "#ffbd39", "target-arrow-color": "#ffbd39" },
        },
        {
          selector: "edge.current.transfer",
          style: { "line-color": "#55e8c0", "target-arrow-color": "#55e8c0" },
        },
        {
          selector: "node.account[longLabel]",
          style: {
            "font-size": 15,
            "text-background-color": "#0a1c29",
            "text-background-opacity": 0.94,
            "text-background-padding": "3px",
          },
        },
        { selector: ":selected", style: { "overlay-color": "#82f6d8", "overlay-opacity": 0.22 } },
      ],
    });
    engine.current = cy;
    cy.on("tap", "node,edge", (e) => inspect(e.target.id(), e.target.isNode() ? "nodes" : "edges"));
    const resize = new ResizeObserver(() => {
      cy.resize();
      cy.fit(undefined, 28);
    });
    resize.observe(root.current!);
    let frame = 0;
    if (highlighted && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const edge = cy.getElementById(active);
      const draw = (now: number) => {
        edge.style("line-dash-offset", -(now / 22) % 18);
        frame = requestAnimationFrame(draw);
      };
      frame = requestAnimationFrame(draw);
    }
    return () => {
      cancelAnimationFrame(frame);
      serial.current++;
      resize.disconnect();
      cy.destroy();
    };
  }, [data, alert?.id, alert?.status]);
  useEffect(() => {
    select(undefined);
  }, [data]);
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
      <div className="canvas" ref={root} aria-label="Interactive network" />
      <div className="legend">
        → Settled　┄ Pending or held　··· Association　<span className="coral">Cycle</span>　
        <span className="rose">Elevated attempt</span>
      </div>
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
          {linked?.map((edge) => (
            <button key={edge.id} onClick={() => inspect(edge.id, "edges")}>
              {name(edge.source!.slice(8))} → {name(edge.target!.replace(/^account:/, ""))} ·{" "}
              {edge.kind}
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
      <p>Gold outlines mark candidates. A shared link alone does not establish fraud.</p>
      <details>
        <summary>Ordered paths and cycles ({paths.length})</summary>
        {evidence.truncated && <p>Search limit reached. Some paths may be missing.</p>}
        {paths.slice(0, 100).map((path, i) => (
          <p key={i}>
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
