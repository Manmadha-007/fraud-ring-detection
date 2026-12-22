import cytoscape, { type Core } from "cytoscape";
import type { Element, Attempt, Replay } from "./client";

const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
export function mount(
  root: HTMLDivElement,
  canvas: HTMLCanvasElement,
  onPick: (id: string) => void,
) {
  const cy = cytoscape({
    container: root,
    minZoom: 0.16,
    maxZoom: 3.5,
    wheelSensitivity: 0.24,
    style: [
      {
        selector: "node",
        style: {
          shape: "round-rectangle",
          width: 45,
          height: 45,
          "background-color": "#192430",
          "border-width": 1.7,
          "border-color": "data(tint)",
          label: "data(title)",
          "text-valign": "bottom",
          "text-margin-y": 8,
          "font-size": 14,
          "font-family": "Segoe UI",
          "font-weight": 600,
          color: "#edf4ff",
          "text-background-color": "#101821",
          "text-background-opacity": 0.92,
          "text-background-padding": "2px",
        },
      },
      {
        selector: "edge",
        style: {
          width: 1.5,
          "curve-style": "bezier",
          "control-point-step-size": 46,
          "line-color": "data(tint)",
          "target-arrow-color": "data(tint)",
          "target-arrow-shape": "triangle",
          "arrow-scale": 0.95,
        },
      },
      { selector: "edge.context", style: { "line-style": "dotted", "target-arrow-shape": "none" } },
      { selector: "edge.trace", style: { width: 2.8 } },
      { selector: "edge.active", style: { width: 3.8, "z-index": 10 } },
      {
        selector: "edge.attempt",
        style: {
          "line-style": "dashed",
          "line-dash-pattern": [6, 6],
          "target-arrow-shape": "tee",
          "target-distance-from-node": 12,
        },
      },
      {
        selector: "edge.held",
        style: { "target-arrow-shape": "square", "arrow-scale": 1.35, "line-dash-pattern": [3, 7] },
      },
      { selector: "node.hot", style: { "border-width": 3 } },
      { selector: ".dim", style: { opacity: 0.18 } },
      {
        selector: ".picked",
        style: { "overlay-color": "#fff", "overlay-opacity": 0.18, "overlay-padding": 7 },
      },
      {
        selector: "node.picked",
        style: { "outline-width": 2, "outline-color": "white", "outline-offset": 5 },
      },
    ],
  });
  cy.on("tap", "node,edge", (e) => onPick(e.target.id()));
  cy.on("tap", (e) => {
    if (e.target === cy) onPick("");
  });
  const ctx = canvas.getContext("2d")!;
  let frame = 0,
    last = 0,
    visible = true;
  function draw(now: number) {
    frame = requestAnimationFrame(draw);
    if (!visible || document.hidden || now - last < 30) return;
    last = now;
    const ratio = Math.min(devicePixelRatio, 2),
      zoom = cy.zoom();
    const w = Math.round(cy.width() * ratio),
      h = Math.round(cy.height() * ratio);
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const still = reduced();
    cy.edges().forEach((e, i) => {
      if (
        e.hasClass("context") ||
        e.hasClass("dim") ||
        still ||
        (!e.hasClass("trace") && !e.hasClass("active") && i % 3)
      )
        return;
      const a = e.renderedSourceEndpoint(),
        b = e.renderedTargetEndpoint();
      const cp = e.controlPoints()?.[0];
      const control = cp
        ? { x: cp.x * zoom + cy.pan().x, y: cp.y * zoom + cy.pan().y }
        : { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
      const stop = e.hasClass("attempt");
      const trace = e.scratch("_trace") as
        | { start: number; rank: number; length: number }
        | undefined;
      const progress = trace ? ((now - trace.start) / 1750) * trace.length - trace.rank : 0;
      if (trace && progress < 0) return;
      const t = trace && progress < 1 ? progress : (now / (stop ? 1380 : 2350) + i * 0.237) % 1;
      const f = stop ? t * 0.67 : t;
      const point = (v: number) => ({
        x: (1 - v) ** 2 * a.x + 2 * v * (1 - v) * control.x + v * v * b.x,
        y: (1 - v) ** 2 * a.y + 2 * v * (1 - v) * control.y + v * v * b.y,
      });
      const p = point(f),
        q = point(Math.max(0, f - 0.22));
      if (!Number.isFinite(p.x + p.y + q.x + q.y)) return;
      const color = e.hasClass("active") || e.hasClass("trace") ? e.data("tint") : "#98cbff";
      const g = ctx.createLinearGradient(q.x, q.y, p.x, p.y);
      g.addColorStop(0, "transparent");
      g.addColorStop(1, color);
      ctx.globalAlpha = Math.min(1, 6 * t, 6 * (1 - t)) * Number(e.style("opacity"));
      ctx.beginPath();
      ctx.moveTo(q.x, q.y);
      for (let k = 1; k <= 8; k++) {
        const r = point(Math.max(0, f - 0.22 * (1 - k / 8)));
        ctx.lineTo(r.x, r.y);
      }
      ctx.lineWidth = 2 * zoom;
      ctx.strokeStyle = g;
      ctx.stroke();
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(p.x, p.y, 2.6 * zoom, 0, 7);
      ctx.fill();
    });
    cy.nodes().forEach((n) => {
      const p = n.renderedPosition(),
        tint = n.data("tint");
      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.scale(zoom, zoom);
      ctx.globalAlpha = Number(n.style("opacity"));
      if (n.hasClass("hot")) {
        const halo = n.data("halo") || tint;
        ctx.strokeStyle = halo;
        ctx.lineWidth = 3;
        ctx.shadowColor = halo;
        ctx.shadowBlur = 15;
        ctx.globalAlpha *= still ? 0.55 : 0.45 + 0.2 * Math.sin(now / 400);
        ctx.beginPath();
        ctx.roundRect(-27, -27, 54, 54, 10);
        ctx.stroke();
        ctx.globalAlpha = Number(n.style("opacity"));
        ctx.shadowBlur = 0;
      }
      ctx.fillStyle = tint;
      ctx.font = "bold 18px Segoe UI";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(n.data("symbol"), 0, 0);
      if (n.hasClass("member")) {
        ctx.fillStyle = "#ffc974";
        ctx.beginPath();
        ctx.arc(20, -20, 8, 0, 7);
        ctx.fill();
        ctx.fillStyle = "#132332";
        ctx.font = "bold 12px Segoe UI";
        ctx.fillText("↻", 20, -20);
      }
      ctx.restore();
    });
    ctx.globalAlpha = 1;
  }
  const observer = new IntersectionObserver(([entry]) => {
    visible = !!entry?.isIntersecting;
  });
  observer.observe(root);
  const resize = new ResizeObserver(() => {
    cy.resize();
    cy.fit(undefined, 34);
  });
  resize.observe(root);
  frame = requestAnimationFrame(draw);
  return {
    cy,
    dispose: () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      resize.disconnect();
      cy.destroy();
    },
  };
}

// Relax a bounded neighborhood with damped springs and a short-range collision force.
function settle(cy: Core) {
  const nodes = cy.nodes().toArray();
  const pts = nodes.map((n) => ({ ...n.position(), vx: 0, vy: 0 }));
  const index = new Map(nodes.map((n, i) => [n.id(), i]));
  const pairs = cy
    .edges()
    .map((e) => [index.get(e.source().id())!, index.get(e.target().id())!] as const);
  function push(
    a: (typeof pts)[number],
    b: (typeof pts)[number],
    length: number,
    strength: number,
  ) {
    const x = b.x - a.x || 0.05,
      y = b.y - a.y || 0.03,
      d = Math.hypot(x, y),
      force = ((d - length) * strength) / d;
    a.vx += x * force;
    a.vy += y * force;
    b.vx -= x * force;
    b.vy -= y * force;
  }
  for (let step = 0; step < 100; step++) {
    for (const [i, j] of pairs) push(pts[i]!, pts[j]!, 151, 0.027);
    pts.forEach((a, i) => {
      for (const b of pts.slice(i + 1)) {
        const d = Math.hypot(a.x - b.x, a.y - b.y);
        if (d < 145) push(a, b, 145, 0.18);
      }
    });
    for (const a of pts) {
      a.vx = (a.vx - a.x * 0.0015) * 0.74;
      a.vy = (a.vy - a.y * 0.003) * 0.74;
      a.x += a.vx;
      a.y += a.vy;
    }
  }
  nodes.forEach((n, i) => {
    const { x, y } = pts[i]!;
    n.position({ x, y });
  });
}

export const palette = {
  normal: ["#4cdda6", "✓"],
  unknown: ["#8ba6c5", "○"],
  review: ["#ffc362", "!"],
  high: ["#ff5873", "!!"],
  payer: ["#49dfff", "X"],
} as const;
export function rating(id: string, item?: Attempt) {
  const a = item?.assessment,
    s = a?.account_scores[id];
  if (!a || s === undefined) return "unknown";
  return s >= a.policy.hold ? "high" : s >= a.policy.verify ? "review" : "normal";
}

export function update(
  cy: Core,
  nodes: Element[],
  edges: Element[],
  item: Attempt | undefined,
  replay: Replay | null,
  marked: Set<string>,
  cycle: Set<string>,
  selection: string,
  focus: boolean,
) {
  const ids = new Set([...nodes, ...edges].map((n) => n.id));
  const initial = !cy
    .nodes()
    .toArray()
    .some((n) => ids.has(n.id()));
  const added: string[] = [];
  const affected = new Set<string>();
  const members = new Set<string>();
  const active = item && (item.status === "settled" ? "event:" : "attempt:") + item.id;
  for (const e of edges) {
    if (cycle.has(e.id)) {
      members.add(e.source!);
      members.add(e.target!);
    }
    if (marked.has(e.id) || e.id === active) {
      affected.add(e.id);
      affected.add(e.source!);
      affected.add(e.target!);
    }
  }
  const colors: Record<string, string> = {
    pending: "#ffbf4f",
    held: "#ff506d",
    verification_required: "#ff506d",
    device: "#a490cc",
    beneficiary: "#a490cc",
  };
  const fade = marked.size > 0;
  cy.batch(() => {
    cy.elements()
      .filter((el) => !ids.has(el.id()))
      .remove();
    for (const [i, n] of nodes.entries()) {
      const key = n.id.slice(8),
        payer = key === replay?.payer;
      const [tint, symbol] = palette[payer ? "payer" : rating(key, item)];
      const title = n.label ?? key;
      const props = {
        id: n.id,
        halo: key === item?.payment.receiver ? colors[item.status] : undefined,
        title: title.length > 14 ? title.slice(0, 10) + "…" : title,
        tint: n.kind === "account" ? tint : "#c6a9ff",
        symbol: n.kind === "account" ? symbol : n.kind === "device" ? "▣" : "◇",
      };
      let el = cy.getElementById(n.id);
      if (el.empty()) {
        const angle = i * 2.4;
        el = cy.add({
          group: "nodes",
          data: props,
          position: {
            x: Math.cos(angle) * Math.sqrt(i + 1) * 101,
            y: Math.sin(angle) * Math.sqrt(i + 1) * 88,
          },
        });
        added.push(n.id);
      }
      el.data(props);
      el.classes(
        [
          members.has(n.id) ? "member" : "",
          selection === n.id ? "picked" : "",
          fade && !affected.has(n.id) && selection !== n.id ? "dim" : "",
          item?.payment.receiver === key &&
          item.status !== "settled" &&
          item.status !== "declined" &&
          item.status !== "failed"
            ? "hot"
            : "",
        ].join(" "),
      );
    }
    for (const e of edges) {
      const isActive = e.id === active;
      const context = ["device", "beneficiary"].includes(e.kind);
      const attempt = e.id.startsWith("attempt:");
      const tint =
        colors[e.kind] ??
        (isActive
          ? "#48e8b2"
          : cycle.has(e.id)
            ? "#ff946f"
            : marked.has(e.id)
              ? "#ffd081"
              : "#486078");
      let el = cy.getElementById(e.id);
      if (el.empty()) {
        el = cy.add({
          group: "edges",
          data: { id: e.id, source: e.source, target: e.target, tint },
        });
        added.push(e.id);
      }
      if (marked.has(e.id) && !el.hasClass("trace")) {
        el.scratch("_trace", {
          start: performance.now(),
          rank: [...marked].indexOf(e.id),
          length: marked.size,
        });
      } else if (!marked.has(e.id)) el.removeScratch("_trace");
      el.data("tint", tint);
      el.classes(
        [
          context ? "context" : "",
          attempt ? "attempt" : "",
          e.kind === "held" ? "held" : "",
          isActive ? "active" : "",
          marked.has(e.id) ? "trace" : "",
          selection === e.id ? "picked" : "",
          fade && !affected.has(e.id) && selection !== e.id ? "dim" : "",
        ].join(" "),
      );
    }
  });
  // Place a new payer in the clearest gap beside its recipient.
  if (item && replay && added.includes("account:" + replay.payer)) {
    const payer = cy.getElementById("account:" + replay.payer);
    const recipient = cy.getElementById("account:" + item.payment.receiver);
    if (recipient.length) {
      const center = recipient.position();
      const others = cy
        .nodes()
        .toArray()
        .filter((n) => n.id() !== payer.id() && n.id() !== recipient.id());
      let best = -Infinity;
      for (let i = 0; i < 24; i++) {
        const x = center.x + Math.cos((i * Math.PI) / 12) * 192;
        const y = center.y + Math.sin((i * Math.PI) / 12) * 165;
        const space =
          Math.min(
            180,
            ...others.map((n) => Math.hypot(x - n.position("x"), y - n.position("y"))),
          ) -
          Math.hypot(x, y) * 0.08;
        if (space > best) {
          best = space;
          payer.position({ x, y });
        }
      }
    }
  }
  const group = cy.elements().filter((e) => affected.has(e.data("id")));
  const target =
    group.length &&
    item?.status !== "pending" &&
    (marked.size > 0 || cy.nodes().length > 8 || item?.status !== "settled")
      ? group
      : cy.elements();
  let box = target.boundingBox();
  if (added.some((id) => cy.getElementById(id).isNode())) {
    const old = new Map(cy.nodes().map((n) => [n.id(), { ...n.position() }] as const));
    settle(cy);
    box = target.boundingBox();
    if (!initial && !reduced())
      cy.nodes().forEach((n) => {
        const target = { ...n.position() };
        n.stop()
          .position(old.get(n.id())!)
          .animate({ position: target }, { duration: 420, easing: "ease-out" });
      });
  }
  if (!reduced())
    for (const id of added) {
      const el = cy.getElementById(id);
      el.style("opacity", 0).animate(
        { style: { opacity: el.hasClass("dim") ? 0.18 : 1 } },
        { duration: 320, queue: false, complete: () => el.removeStyle("opacity") },
      );
    }
  if (initial) cy.stop().fit(undefined, 36);
  else if (focus && target.length) {
    const zoom = Math.min(
      1.65,
      (cy.width() - 70) / Math.max(1, box.w),
      (cy.height() - 76) / Math.max(1, box.h),
    );
    const pan = {
      x: cy.width() / 2 - (zoom * (box.x1 + box.x2)) / 2,
      y: cy.height() / 2 - (zoom * (box.y1 + box.y2)) / 2,
    };
    cy.stop().animate({ zoom, pan }, { duration: reduced() ? 0 : 480, easing: "ease-in-out" });
  }
}
