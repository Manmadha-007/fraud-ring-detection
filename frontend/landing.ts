import "./landing.css";

type Point = { x: number; y: number; id: number };
type Lane = { left: number; right: number; top: number; bottom: number; nodes: Point[] };
type Transfer = {
  lane: Lane;
  color: string;
  label: string;
  from: Point;
  to: Point;
  start: number;
  duration: number;
  amount: string;
};
const hero = document.querySelector<HTMLCanvasElement>(".launch canvas");
if (hero && !document.querySelector('meta[name="ring-preview"]')) {
  const context = hero.getContext("2d");
  if (context) animate(hero, context);
}

function animate(canvas: HTMLCanvasElement, ctx: CanvasRenderingContext2D) {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const random = (low: number, high: number) => low + Math.random() * (high - low);
  const pick = <T>(values: T[]) => values[Math.floor(Math.random() * values.length)]!;
  const money = new Intl.NumberFormat("en-IN");
  const teal = "#087F72",
    green = "#059669",
    amber = "#D97706",
    red = "#DC2626";
  const intro = canvas.parentElement!.querySelector<HTMLElement>(".intro")!;
  const roles = canvas.parentElement!.querySelector<HTMLElement>(".roles")!;
  const label = (p: Point) => "Account " + String(p.id).padStart(2, "0");
  let w = 0,
    h = 0,
    compact = false,
    nextHigh = 0,
    visible = false,
    frame = 0,
    last = 0,
    time = 0,
    nextCycle = 0;
  let nodes: Point[] = [],
    links: [Point, Point][] = [],
    trips: Transfer[] = [],
    ring: Point[] = [];
  let ringStart = 0;
  const lanes: Lane[] = [];
  function transfer(lane: Lane, from: Point, to: Point, start: number, cycle = false): Transfer {
    const high = !cycle && time >= nextHigh;
    if (high) nextHigh = time + random(29000, 42000);
    return {
      lane,
      label: label(from) + " → " + label(to),
      color: cycle ? amber : high ? red : green,
      from,
      to,
      start,
      duration: cycle ? 2300 : random(4400, 6400),
      amount: "₹" + money.format(Math.round(random(5, 350)) * 100),
    };
  }
  function spawn(region: Lane, start: number) {
    const lane = region.nodes;
    const a = pick(lane);
    const targets = lane.filter((b) => Math.hypot(a.x - b.x, a.y - b.y) > Math.min(120, w * 0.3));
    const b = pick(targets.length ? targets : lane.filter((b) => a !== b));
    trips.push(transfer(region, a, b, start));
  }
  function cycle(region: Lane) {
    const lane = region.nodes;
    const a = pick(lane);
    const b = lane.reduce((best, p) => (distance(a, p) > distance(a, best) ? p : best));
    const area = (p: Point) => Math.abs((b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x));
    const c = lane.reduce((best, p) => (area(p) > area(best) ? p : best));
    ring = [a, b, c];
    ringStart = time;
    ring.forEach((node, i) =>
      trips.push(transfer(region, node, ring[(i + 1) % 3]!, time + i * 2200, true)),
    );
    nextCycle = time + random(15500, 22000);
  }
  function distance(a: Point, b: Point) {
    return Math.hypot(a.x - b.x, a.y - b.y);
  }
  function layout() {
    const width = canvas.clientWidth,
      height = canvas.clientHeight;
    if (!width || !height) return;
    w = width;
    h = height;
    compact = w <= 740;
    const scale = Math.min(devicePixelRatio, 2);
    canvas.width = Math.round(w * scale);
    canvas.height = Math.round(h * scale);
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    const top = intro.offsetTop - canvas.offsetTop - 12;
    const bottom = roles.offsetTop + roles.offsetHeight - canvas.offsetTop + 12;
    const side = (w - Math.max(intro.offsetWidth, roles.offsetWidth)) / 2 - 12;
    nodes = [];
    lanes.length = 0;
    // Only route transfers through rectangles wholly outside the foreground.
    function region(
      left: number,
      right: number,
      top: number,
      bottom: number,
      cols: number,
      rows: number,
      active = true,
    ) {
      const group: Point[] = [];
      // Leave room above each active path for its floating label.
      const inset = active && bottom - top >= 112 ? (compact ? 63 : 71) : 14;
      const space = Math.max(0, bottom - top - inset - 10);
      const firstY = Math.min(top + inset, bottom - 12);
      for (let i = 0; i < cols * rows; i++) {
        const x = left + 14 + (((i % cols) + random(0.1, 0.9)) * (right - left - 28)) / cols;
        const y = firstY + ((Math.floor(i / cols) + random(0.1, 0.9)) * space) / rows;
        const point = { x, y, id: nodes.length + 1 };
        nodes.push(point);
        group.push(point);
      }
      if (active) lanes.push({ left, right, top, bottom, nodes: group });
    }
    if (side >= 186) {
      for (const left of [0, w - side]) {
        region(left, left + side, 0, h / 2, 3, 3);
        region(left, left + side, h / 2, h, 3, 3);
      }
      region(side, w - side, 0, top, 6, 1, false);
      region(side, w - side, bottom, h, 6, 1, false);
    } else {
      const cols = compact ? 5 : 8;
      region(0, w, 0, top, cols, 2);
      region(0, w, bottom, h, cols, 2);
      for (const left of [0, w - Math.max(side, 28)])
        region(left, left + Math.max(side, 28), top, bottom, 1, compact ? 3 : 5, false);
    }
    links = [];
    for (const a of nodes) {
      const nearby = nodes.filter((b) => a !== b).sort((u, v) => distance(a, u) - distance(a, v));
      for (const b of nearby.slice(0, 3)) {
        if (distance(a, b) < Math.min(380, w * 0.5) && !links.some(([u, v]) => u === b && v === a))
          links.push([a, b]);
      }
    }
    trips = [];
    nextHigh = time + 11000;
    ring = [];
    nextCycle = time + 3200;
    lanes.forEach((lane, i) => spawn(lane, time - 900 - i * 700));
    draw();
  }
  function line(a: Point, b: Point, color: string, opacity: number, width = 1) {
    ctx.globalAlpha = opacity;
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
  }
  function circle(
    p: Pick<Point, "x" | "y">,
    r: number,
    color: string,
    opacity: number,
    fill = false,
  ) {
    ctx.globalAlpha = opacity;
    ctx.beginPath();
    ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
    if (fill) {
      ctx.fillStyle = color;
      ctx.fill();
    } else {
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }
  }
  function card(t: Transfer) {
    const f = (time - t.start) / t.duration;
    if (f < 0 || f > 1) return;
    const k = f * f * (3 - 2 * f),
      color = t.color;
    const opacity = Math.min(1, f * 7, (1 - f) * 7);
    const x = t.from.x + (t.to.x - t.from.x) * k,
      y = t.from.y + (t.to.y - t.from.y) * k;
    line(t.from, t.to, color, opacity * 0.76, 1.8);
    const wave = ((time - t.start) % 2000) / 2000;
    const glint = {
      x: t.from.x + (t.to.x - t.from.x) * wave,
      y: t.from.y + (t.to.y - t.from.y) * wave,
    };
    circle(glint, 2.4, color, opacity * Math.sin(Math.PI * wave), true);
    for (const node of [t.from, t.to]) {
      circle(node, 8, color, opacity * 0.18, true);
      circle(node, 8, color, opacity);
      circle(node, 9 + wave * 11, color, opacity * 0.45 * (1 - wave));
    }
    const width = compact ? 142 : 162,
      height = compact ? 48 : 56;
    const lane = t.lane;
    const left = Math.max(lane.left + 8, Math.min(lane.right - width - 8, x - width / 2));
    const top = Math.max(lane.top + 6, Math.min(lane.bottom - height - 6, y - height - 12));
    circle({ x, y }, 8, color, opacity * 0.14, true);
    circle({ x, y }, 3.5, color, opacity, true);
    ctx.globalAlpha = opacity;
    ctx.beginPath();
    ctx.roundRect(left, top, width, height, 10);
    ctx.shadowBlur = 9;
    ctx.shadowOffsetY = 3;
    ctx.shadowColor = "rgba(16,44,50,.09)";
    ctx.fillStyle = "rgba(255,255,255,.95)";
    ctx.fill();
    ctx.shadowColor = "transparent";
    ctx.strokeStyle = "#DCE7E5";
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = "#526375";
    ctx.font = (compact ? 11 : 12) + "px Segoe UI, sans-serif";
    ctx.fillText(t.label, left + 12, top + height * 0.38, width - 24);
    ctx.fillStyle = color;
    ctx.font = "600 " + (compact ? 15 : 17) + "px Segoe UI, sans-serif";
    ctx.fillText(t.amount, left + 12, top + height * 0.81);
  }
  function draw() {
    ctx.clearRect(0, 0, w, h);
    trips = trips.filter((t) => time < t.start + t.duration);
    for (const lane of lanes) {
      if (trips.some((t) => t.lane === lane)) continue;
      if (time >= nextCycle) cycle(lane);
      else spawn(lane, time);
    }
    for (const [a, b] of links) line(a, b, "#B4C7CC", 0.55);
    for (const n of nodes) {
      circle(n, 6, "#F4F9F8", 1, true);
      circle(n, 6, teal, 0.7);
      circle(n, 3, teal, 0.22, true);
    }
    const elapsed = time - ringStart;
    if (elapsed < 8000)
      ring.forEach((a, i) => {
        const alpha = Math.min(1, elapsed / 600, (8000 - elapsed) / 1100);
        line(a, ring[(i + 1) % 3]!, amber, alpha * 0.73, 1.6);
        circle(a, 6, amber, alpha);
        circle(a, 12 + 3 * Math.sin(time / 360), amber, alpha * 0.24, true);
      });
    for (const t of trips) card(t);
  }
  function tick(now: number) {
    if (!last) last = now;
    if (now - last >= 1000 / 60 - 1) {
      time += Math.min(80, now - last);
      last = now;
      draw();
    }
    frame = requestAnimationFrame(tick);
  }
  function sync() {
    cancelAnimationFrame(frame);
    last = 0;
    if (!visible || document.hidden) return;
    if (!w) layout();
    if (!reduced.matches) frame = requestAnimationFrame(tick);
  }
  const resize = new ResizeObserver(layout);
  for (const element of [canvas, intro, roles]) resize.observe(element);
  new IntersectionObserver(([entry]) => {
    visible = !!entry?.isIntersecting;
    sync();
  }).observe(canvas);
  document.addEventListener("visibilitychange", sync);
  reduced.addEventListener("change", sync);
}
