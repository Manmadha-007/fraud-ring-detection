import cytoscape from "cytoscape";
import { useEffect, useRef, useState } from "react";
import { api, type Graph, type Element, type Attempt } from "./client";

export function Network({ data, alert }: { data: Graph; alert?: Attempt }) {
  const root = useRef<HTMLDivElement>(null);
  const engine = useRef<cytoscape.Core | null>(null);
  const [selected, select] = useState<Element>();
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
    const cy = cytoscape({
      container: root.current!,
      minZoom: 0.15,
      maxZoom: 4,
      elements: [...data.nodes, ...data.edges].map((item) => ({
        data: { ...item, ...((item.label?.length ?? 0) > 3 ? { longLabel: 1 } : {}) },
        classes: [
          item.kind,
          members.has(item.id) ? "core" : "",
          witness.has(item.id) && alert ? "traceEdge" : "",
          alert &&
          ("account:" + alert.payment.sender === item.id || "attempt:" + alert.id === item.id)
            ? "flag"
            : "",
        ].join(" "),
      })),
      layout: { name: "circle", padding: 28, radius: Math.max(106, data.nodes.length * 14) },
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
          selector: "node.flag",
          style: { "background-color": "#b94d40", "border-color": "#ffab95" },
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
    return () => {
      serial.current++;
      resize.disconnect();
      cy.destroy();
    };
  }, [data, alert?.id]);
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
      <div className="canvas" ref={root} aria-label="Interactive network" />
      <div className="legend">
        ● Account　▣ Device　◆ Payee / exit　→ Settled　┄ Attempt　··· Association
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
          {[...data.nodes, ...data.edges].map((el) => (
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
          {Object.entries(selected.record).map(([k, v]) => (
            <div key={k}>
              {k} <strong>{String(v ?? "—")}</strong>
            </div>
          ))}
        </div>
      )}
      <h3>Candidate rings · {evidence.candidates.length}</h3>
      {evidence.candidates.map((group) => (
        <p key={JSON.stringify(group)}>Core · {group.join(" / ")}</p>
      ))}
      <p>Gold outlines mark candidates. A shared link alone does not establish fraud.</p>
      <details>
        <summary>Ordered paths and cycles ({paths.length})</summary>
        {evidence.truncated && <p>Search limit reached. Some paths may be missing.</p>}
        {paths.slice(0, 100).map((path, i) => (
          <p key={i}>
            {path[0]?.sender} → {path.map((p) => p.receiver ?? "Exit").join(" → ")}
            <br />
            {path.map((p) => p.id).join(" · ")}
          </p>
        ))}
        {paths.length > 100 && <p>Showing the first 100 paths.</p>}
      </details>
    </section>
  );
}
