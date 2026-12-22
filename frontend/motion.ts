import cytoscape, { type Core } from "cytoscape";
import type { Element, Attempt, Replay } from "./client";

const motionPreference = matchMedia("(prefers-reduced-motion: reduce)");
const reduced = () => motionPreference.matches;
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
          shape: "ellipse",
          width: 52,
          height: 52,
          "background-color": "data(fill)",
          "border-width": 1.7,
          "border-color": "data(tint)",
          label: "data(title)",
          "text-valign": "bottom",
          "text-margin-y": 8,
          "font-size": 15,
          "font-family": "Segoe UI",
          "font-weight": 600,
          color: "#183442",
          "text-background-color": "#f7fafc",
          "text-background-opacity": 0.92,
          "text-background-padding": "2px",
        },
      },
      {
        selector: "edge",
        style: {
          width: 2,
          "curve-style": "bezier",
          "control-point-step-size": 46,
          "line-color": "data(tint)",
          "target-arrow-color": "data(tint)",
          "target-arrow-shape": "triangle",
          "arrow-scale": 1.22,
        },
      },
      { selector: "edge.context", style: { "line-style": "dotted", "target-arrow-shape": "none" } },
      {
        selector: "node.member",
        style: {
          "background-color": "#fff7e6",
          "border-color": graphColors.candidate,
          "border-width": 2.6,
          "outline-width": 3,
          "outline-offset": 3,
          "outline-color": graphColors.candidate,
          "outline-opacity": 0.2,
        },
      },
      { selector: "edge.trace", style: { width: 3.4 } },
      { selector: "edge.cycleEdge", style: { width: 5 } },
      { selector: "edge.active", style: { width: 4, "z-index": 10 } },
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
        style: {
          width: 5,
          "target-arrow-shape": "square",
          "arrow-scale": 1.35,
          "line-dash-pattern": [3, 7],
        },
      },

      { selector: "node.hot", style: { "border-width": 3 } },
      { selector: "node.dim", style: { opacity: 0.74 } },
      { selector: ".isolated", style: { opacity: 0.075 } },
      {
        selector: ".picked",
        style: { "overlay-color": "#64748b", "overlay-opacity": 0.18, "overlay-padding": 7 },
      },
      {
        selector: "node.picked",
        style: {
          "outline-opacity": 1,
          "outline-width": 2,
          "outline-color": "#122f47",
          "outline-offset": 5,
        },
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
    if (!visible || document.hidden || now - last < 16) return;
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
    const pan = cy.pan();
    if (!still)
      cy.edges().forEach((e, i) => {
        if (!e.data("flow") || e.hasClass("isolated")) return;
        const a = e.renderedSourceEndpoint(),
          b = e.renderedTargetEndpoint();
        const cp = e.controlPoints()?.[0];
        const control = cp
          ? { x: cp.x * zoom + pan.x, y: cp.y * zoom + pan.y }
          : { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
        const stop = e.hasClass("attempt");
        const trace = e.scratch("_trace") as
          | { start: number; rank: number; length: number }
          | undefined;
        const progress = trace ? ((now - trace.start) / 1750) * trace.length - trace.rank : 0;
        if (trace && progress < 0) return;
        const duration = stop ? 1700 : 2600;
        const t = trace
          ? progress < 1
            ? progress
            : (((progress - 1) * 1750) / trace.length / duration) % 1
          : (now / duration + i * 0.237) % 1;
        const f = stop ? t * 0.67 : t;
        const point = (v: number) => ({
          x: (1 - v) ** 2 * a.x + 2 * v * (1 - v) * control.x + v * v * b.x,
          y: (1 - v) ** 2 * a.y + 2 * v * (1 - v) * control.y + v * v * b.y,
        });
        const p = point(f),
          q = point(Math.max(0, f - 0.22));
        if (!Number.isFinite(p.x + p.y + q.x + q.y)) return;
        const color = e.data("tint");
        const g = ctx.createLinearGradient(q.x, q.y, p.x, p.y);
        g.addColorStop(0, "transparent");
        g.addColorStop(1, color);
        ctx.globalAlpha = Math.min(1, 6 * t, 6 * (1 - t)) * Number(e.style("opacity"));
        ctx.beginPath();
        ctx.moveTo(q.x, q.y);
        // Restrict the original quadratic curve to the short trail behind the particle.
        const start = Math.max(0, f - 0.22);
        const mid = point((start + f) / 2);
        ctx.quadraticCurveTo(2 * mid.x - (q.x + p.x) / 2, 2 * mid.y - (q.y + p.y) / 2, p.x, p.y);
        ctx.lineWidth = 2 * zoom;
        ctx.strokeStyle = g;
        ctx.stroke();
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, 3.3 * zoom, 0, 7);
        ctx.fill();
        ctx.lineWidth = 1.25 * zoom;
        ctx.strokeStyle = "#fff";
        ctx.stroke();
      });
    cy.nodes().forEach((n) => {
      const p = n.renderedPosition(),
        tint = n.data("tint");
      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.scale(zoom, zoom);
      const radius = n.width() / 2,
        badge = radius * 0.75;
      ctx.globalAlpha = Number(n.style("opacity"));
      if (n.hasClass("member") || n.data("risk") === "high" || n.data("risk") === "review") {
        const halo = n.data("risk") === "high" ? tint : graphColors.candidate;
        ctx.strokeStyle = halo;
        ctx.lineWidth = 3;
        ctx.shadowColor = halo;
        ctx.shadowBlur = 6;
        ctx.globalAlpha *= still ? 0.24 : 0.26 + 0.13 * Math.sin(now / 500);
        ctx.beginPath();
        ctx.arc(0, 0, radius + 5, 0, Math.PI * 2);
        ctx.stroke();
        ctx.globalAlpha = Number(n.style("opacity"));
        ctx.shadowBlur = 0;
      }
      ctx.fillStyle = n.data("ink");
      ctx.font = radius >= 29 ? "bold 22px Segoe UI" : "bold 18px Segoe UI";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(n.data("symbol"), 0, 0);
      if (n.data("risk") && n.data("risk") !== "unknown") {
        ctx.fillStyle = tint;
        ctx.beginPath();
        ctx.arc(badge, badge, 9, 0, 7);
        ctx.fill();
        ctx.fillStyle = "#fff";
        ctx.font = "bold 12px Segoe UI";
        ctx.fillText(n.data("badge"), badge, badge);
      }
      if (n.hasClass("member")) {
        ctx.fillStyle = graphColors.candidate;
        ctx.beginPath();
        ctx.arc(badge, -badge, 8, 0, 7);
        ctx.fill();
        ctx.fillStyle = "#fff";
        ctx.font = "bold 12px Segoe UI";
        ctx.fillText("↻", badge, -badge);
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
    const narrow = cy.width() < 500;
    if (cy.scratch("_narrow") !== undefined && cy.scratch("_narrow") !== narrow) {
      cy.nodes().forEach((n) => {
        const { x, y } = n.position();
        n.stop(true).removeStyle("opacity").position({ x: y, y: x });
      });
    }
    cy.scratch("_narrow", narrow);
    spread(cy);
    positionLabels(cy);
    cy.stop().fit(undefined, 15);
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
  const narrow = cy.width() < 500;
  const stretch = cy.scratch("_stretch") || 1;
  const pts = nodes.map((n) => ({
    x: n.position(narrow ? "y" : "x") / (1.14 * stretch),
    y: n.position(narrow ? "x" : "y") / 0.66,
    vx: 0,
    vy: 0,
  }));
  cy.scratch("_stretch", 1);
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
    // Keep unrelated account centers clear of long transfer segments.
    for (const [i, j] of pairs) {
      const a = pts[i]!,
        b = pts[j]!,
        dx = b.x - a.x,
        dy = b.y - a.y;
      const length = Math.hypot(dx, dy);
      if (length < 160) continue;
      for (const p of pts) {
        if (p === a || p === b) continue;
        const along = ((p.x - a.x) * dx + (p.y - a.y) * dy) / length;
        const offset = ((p.y - a.y) * dx - (p.x - a.x) * dy) / length;
        if (along < 30 || along > length - 30 || Math.abs(offset) > 62) continue;
        const push = (62 - Math.abs(offset)) * Math.sign(offset || 1) * 0.1;
        p.vx -= (dy / length) * push;
        p.vy += (dx / length) * push;
      }
    }
    for (const a of pts) {
      a.vx = (a.vx - a.x * 0.0015) * 0.74;
      a.vy = (a.vy - a.y * 0.003) * 0.74;
      a.x += a.vx;
      a.y += a.vy;
    }
  }
  nodes.forEach((n, i) => {
    const { x, y } = pts[i]!;
    n.position(narrow ? { x: y * 0.66, y: x * 1.14 } : { x: x * 1.14, y: y * 0.66 });
  });
}

// Adapt the long axis without restarting the simulation on viewport changes.
function spread(cy: Core) {
  const axis = cy.width() < 500 ? "y" : "x";
  const nodes = cy.nodes().toArray();
  if (nodes.length < 3) return;
  const previous = cy.scratch("_stretch") || 1;
  const extents = nodes.map((n) => n.position(axis));
  const span = (Math.max(...extents) - Math.min(...extents)) / previous;
  const cross = nodes.map((n) => n.position(axis === "x" ? "y" : "x"));
  const ratio = axis === "x" ? cy.width() / cy.height() : cy.height() / cy.width();
  const next = Math.min(
    1.5,
    Math.max(1, ((Math.max(...cross) - Math.min(...cross) + 85) * ratio - 140) / Math.max(1, span)),
  );
  if (Math.abs(previous - next) < 0.015) return;
  cy.batch(() =>
    nodes.forEach((n) => {
      n.position(axis, (n.position(axis) * next) / previous);
    }),
  );
  cy.scratch("_stretch", next);
}

// Use the clearer side of each account for its label after layout settles.
function positionLabels(cy: Core) {
  const segments = cy
    .edges()
    .map(
      (e) =>
        [
          e.source().position(),
          e.target().position(),
          e.hasClass("active") || e.hasClass("cycleEdge") || e.hasClass("trace") ? 8 : 1,
        ] as const,
    );
  const nodes = cy.nodes().toArray();
  const labels: { x: number; y: number; half: number }[] = [];
  nodes
    .sort((a, b) => b.width() - a.width())
    .forEach((node) => {
      const { x, y } = node.position();
      const half = Math.max(25, node.data("title").length * 4.4);
      const distance = node.height() / 2 + 16;
      const side = node.width() / 2 + half + 9;
      function crossings(offset: number, shift = 0) {
        const hits = labels.filter(
          (l) => Math.abs(l.x - x - shift) < half + l.half + 5 && Math.abs(l.y - y - offset) < 23,
        ).length;
        const near = nodes.filter(
          (n) =>
            n !== node &&
            Math.abs(n.position("x") - x - shift) < half + n.width() / 2 &&
            Math.abs(n.position("y") - y - offset) < n.height() / 2 + 15,
        ).length;
        return (
          hits * 100 +
          near * 50 +
          segments.reduce<number>((total, [a, b, weight]) => {
            const dx = b.x - a.x,
              dy = b.y - a.y;
            const t = Math.max(
              0,
              Math.min(
                1,
                ((x + shift - a.x) * dx + (y + offset - a.y) * dy) / (dx * dx + dy * dy || 1),
              ),
            );
            return (
              total +
              (Math.abs(x + shift - a.x - t * dx) < half && Math.abs(y + offset - a.y - t * dy) < 13
                ? weight
                : 0)
            );
          }, 0)
        );
      }
      const options = [distance, -distance].flatMap((offset) =>
        [0, -half * 0.6, half * 0.6].map((shift) => ({
          offset,
          shift,
          cost: crossings(offset, shift) + (shift ? 2 : 0),
        })),
      );
      for (const shift of [-side, side]) {
        options.push({ offset: 0, shift, cost: crossings(0, shift) + 3 });
      }
      const best = options.sort((a, b) => a.cost - b.cost)[0]!;
      node.toggleClass("above", best.offset < 0);
      node.style({
        "text-margin-x": best.shift,
        "text-valign": best.offset === 0 ? "center" : best.offset < 0 ? "top" : "bottom",
        "text-margin-y": best.offset === 0 ? 0 : best.offset < 0 ? -7 : 8,
      });
      labels.push({ x: x + best.shift, y: y + best.offset, half });
    });
}
export const graphColors = {
  normal: "#0D9488",
  allowed: "#16A34A",
  candidate: "#D97706",
  high: "#DC2626",
  history: "#CBD5E1",
  pending: "#64748b",
} as const;
export const palette = {
  normal: [graphColors.normal, "✓", "Normal"],
  unknown: ["#8293a7", "○", "Unscored"],
  review: [graphColors.candidate, "!", "Verify range"],
  high: [graphColors.high, "!!", "High risk"],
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
  payments: Attempt[],
  item: Attempt | undefined,
  replay: Replay | null,
  marked: Set<string>,
  cycle: Set<string>,
  selection: string,
  focus: boolean,
  explicit: boolean,
  isolate: boolean,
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
  const byId = new Map(payments.map((payment) => [payment.id, payment]));
  const fade = marked.size > 0;
  const traceOrder = new Map([...marked].map((id, i) => [id, i]));
  cy.batch(() => {
    cy.elements()
      .filter((el) => !ids.has(el.id()))
      .remove();
    for (const [i, n] of nodes.entries()) {
      const key = n.id.slice(8),
        account = n.kind === "account";
      const payer = account && key === (item?.payment.sender ?? replay?.payer),
        recipient = account && key === (item?.payment.receiver ?? replay?.recipient);
      const risk = account ? rating(key, item) : "unknown";
      const [tint, badge] = palette[risk];
      const score = item?.assessment?.account_scores[key];
      const title = n.label ?? key;
      const props = {
        fill: payer ? graphColors.normal : recipient ? "#475569" : account ? "#ffffff" : "#f1f5f9",
        ink: members.has(n.id) ? "#783f09" : payer || recipient ? "#ffffff" : "#314b61",
        risk,
        badge,
        info: account
          ? title +
            " · " +
            (score === undefined ? "Unscored" : risk + " " + score.toFixed(1) + "/100") +
            " · " +
            edges.filter((e) => e.source === n.id || e.target === n.id).length +
            " visible links" +
            (n.exposure_hops
              ? " · Current cycle exposure: " +
                n.exposure_hops +
                (n.exposure_hops === 1 ? " hop" : " hops")
              : "")
          : title,
        id: n.id,
        title: title.length > 14 ? title.slice(0, 10) + "…" : title,
        tint: account ? tint : "#64748b",
        symbol: account
          ? (title.match(/^Account (\d+|[A-Z])$/)?.[1] ?? title.slice(0, 1).toUpperCase())
          : n.kind === "device"
            ? "▣"
            : "◇",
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
          fade && !affected.has(n.id) && selection !== n.id ? (isolate ? "isolated" : "dim") : "",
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
      const payment = byId.get(e.id.slice(e.id.indexOf(":") + 1));
      const status = payment?.status ?? e.kind;
      const decision = payment?.assessment?.decision;
      const high = status === "held" || decision === "hold";
      const candidate = cycle.has(e.id);
      const normal = !attempt && status === "settled" && decision === "allow";
      const verify = status === "verification_required" || decision === "verify";
      const tint = context
        ? graphColors.history
        : high
          ? graphColors.high
          : candidate || verify
            ? graphColors.candidate
            : normal
              ? graphColors.allowed
              : attempt
                ? graphColors.pending
                : graphColors.history;
      // Only live attempts may approach the stop bar. Never animate a blocked transfer.
      const flow =
        !context &&
        !high &&
        status !== "blocked" &&
        (attempt
          ? status === "pending" || status === "verification_required"
          : (!payment || status === "settled") &&
            (candidate || normal || verify || marked.has(e.id)));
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
          rank: traceOrder.get(e.id),
          length: marked.size,
        });
      } else if (!marked.has(e.id)) el.removeScratch("_trace");
      el.data({ tint, flow });
      el.classes(
        [
          context ? "context" : "",
          attempt ? "attempt" : "",
          high && attempt ? "held" : "",
          cycle.has(e.id) ? "cycleEdge" : "",
          isActive ? "active" : "",
          marked.has(e.id) ? "trace" : "",
          selection === e.id ? "picked" : "",
          fade && !affected.has(e.id) && selection !== e.id && !isActive
            ? isolate
              ? "isolated"
              : "dim"
            : "",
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
    (cy.nodes().length > 14 || explicit) &&
    item?.status !== "pending" &&
    (marked.size > 0 || cy.nodes().length > 8 || item?.status !== "settled")
      ? group
      : cy.elements();
  if (focus) positionLabels(cy);
  let box = target.boundingBox();
  if (added.some((id) => cy.getElementById(id).isNode())) {
    const old = new Map(cy.nodes().map((n) => [n.id(), { ...n.position() }] as const));
    settle(cy);
    spread(cy);
    positionLabels(cy);
    box = target.boundingBox();
    if (!initial && !reduced())
      cy.nodes().forEach((n) => {
        const target = { ...n.position() };
        n.stop(true)
          .removeStyle("opacity")
          .position(old.get(n.id())!)
          .animate({ position: target }, { duration: 420, easing: "ease-out" });
      });
  }
  if (!reduced())
    for (const id of added) {
      const el = cy.getElementById(id);
      el.style("opacity", 0).animate(
        { style: { opacity: el.hasClass("dim") && el.isNode() ? 0.74 : 1 } },
        { duration: 320, queue: false, complete: () => el.removeStyle("opacity") },
      );
    }
  if (initial) cy.stop().fit(undefined, 15);
  else if (focus && target.length) {
    const zoom = Math.min(
      1.65,
      (cy.width() - 36) / Math.max(1, box.w),
      (cy.height() - 30) / Math.max(1, box.h),
    );
    const pan = {
      x: cy.width() / 2 - (zoom * (box.x1 + box.x2)) / 2,
      y: cy.height() / 2 - (zoom * (box.y1 + box.y2)) / 2,
    };
    cy.stop().animate({ zoom, pan }, { duration: reduced() ? 0 : 480, easing: "ease-in-out" });
  }
}
