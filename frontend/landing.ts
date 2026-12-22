import "./landing.css";

type Point = { x: number; y: number; id: number };
type Transfer = {
  from: Point;
  to: Point;
  start: number;
  duration: number;
  amount: string;
  cycle: boolean;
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
  const teal = "#50ead5",
    amber = "#ffb452";
  let w = 0,
    h = 0,
    compact = false,
    lowerBound = 0,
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
  const lanes: Point[][] = [];
  function transfer(from: Point, to: Point, start: number, cycle = false): Transfer {
    return {
      from,
      to,
      start,
      cycle,
      duration: cycle ? 2300 : random(4400, 6400),
      amount: "₹" + money.format(Math.round(random(5, 350)) * 100),
    };
  }
  function spawn(lane: Point[], start: number) {
    const a = pick(lane);
    const targets = lane.filter((b) => Math.hypot(a.x - b.x, a.y - b.y) > Math.min(120, w * 0.3));
    const b = pick(targets.length ? targets : lane.filter((b) => a !== b));
    trips.push(transfer(a, b, start));
  }
  function cycle(lane: Point[]) {
    const a = pick(lane);
    const b = lane.reduce((best, p) => (distance(a, p) > distance(a, best) ? p : best));
    const area = (p: Point) => Math.abs((b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x));
    const c = lane.reduce((best, p) => (area(p) > area(best) ? p : best));
    ring = [a, b, c];
    ringStart = time;
    ring.forEach((node, i) =>
      trips.push(transfer(node, ring[(i + 1) % 3]!, time + i * 2200, true)),
    );
    nextCycle = time + random(15500, 22000);
  }
  function distance(a: Point, b: Point) {
    return Math.hypot(a.x - b.x, a.y - b.y);
  }
  function layout() {
    const width = canvas.clientWidth,
      height = canvas.clientHeight;
    if (!width || !height || (width === w && height === h)) return;
    w = width;
    h = height;
    compact = w <= 740;
    const roles = canvas.parentElement!.querySelector<HTMLElement>(".roles")!;
    lowerBound = roles.offsetTop + roles.offsetHeight + 8;
    const scale = Math.min(devicePixelRatio, 2);
    canvas.width = Math.round(w * scale);
    canvas.height = Math.round(h * scale);
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    const inset = Math.min(76, h * 0.12);
    const cols = compact ? 6 : 8,
      rows = 48 / cols;
    nodes = Array.from({ length: 48 }, (_, i) => ({
      x: (((i % cols) + random(0.14, 0.86)) * w) / cols,
      y: inset + ((Math.floor(i / cols) + random(0.13, 0.87)) * (h - inset)) / rows,
      id: i + 1,
    }));
    links = [];
    for (const a of nodes) {
      const nearby = nodes.filter((b) => a !== b).sort((u, v) => distance(a, u) - distance(a, v));
      for (const b of nearby.slice(0, 3)) {
        if (!links.some(([u, v]) => u === b && v === a)) links.push([a, b]);
      }
    }
    lanes.length = 0;
    // Route cards around the copy, with separate traffic above and below on phones.
    for (let side = 0; side < 2; side++) {
      const outer = nodes.filter((n) =>
        compact ? (side ? n.y > h * 0.76 : n.y < h * 0.29) : side ? n.x > w * 0.74 : n.x < w * 0.26,
      );
      if (compact) lanes.push(outer);
      else
        for (let half = 0; half < 2; half++)
          lanes.push(outer.filter((n) => (half ? n.y >= h / 2 : n.y < h / 2)));
    }
    trips = [];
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
      color = t.cycle ? amber : teal;
    const opacity = Math.min(1, f * 7, (1 - f) * 7);
    const x = t.from.x + (t.to.x - t.from.x) * k,
      y = t.from.y + (t.to.y - t.from.y) * k;
    line(t.from, t.to, color, opacity * 0.47, 1.3);
    circle(t.from, 8, color, opacity * 0.4);
    circle(t.to, 10, color, opacity * 0.45);
    const width = compact ? 130 : 154,
      height = compact ? 44 : 52;
    const left = Math.max(6, Math.min(w - width - 6, x - width / 2));
    const minTop = compact && y > h / 2 ? lowerBound : 58;
    const top = Math.min(h - height - 6, Math.max(minTop, y - height - 9));
    circle({ x, y }, 4, color, opacity, true);
    circle({ x, y }, 9, color, opacity * 0.16, true);
    ctx.globalAlpha = opacity * 0.94;
    ctx.beginPath();
    ctx.roundRect(left, top, width, height, 9);
    ctx.fillStyle = t.cycle ? "#302820f5" : "#0b2639f5";
    ctx.fill();
    ctx.strokeStyle = color + "83";
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = "#d0e2ee";
    ctx.font = (compact ? 10 : 12) + "px Segoe UI, sans-serif";
    const label = (p: Point) => "Account " + String(p.id).padStart(2, "0");
    ctx.fillText(label(t.from) + " → " + label(t.to), left + 10, top + height * 0.38, width - 20);
    ctx.fillStyle = color;
    ctx.font = "600 " + (compact ? 13 : 16) + "px Segoe UI, sans-serif";
    ctx.fillText(t.amount, left + 10, top + height * 0.8);
  }
  function draw() {
    ctx.clearRect(0, 0, w, h);
    trips = trips.filter((t) => time < t.start + t.duration);
    for (const lane of lanes) {
      if (trips.some((t) => lane.includes(t.from))) continue;
      if (time >= nextCycle) cycle(lane);
      else spawn(lane, time);
    }
    for (const [a, b] of links) line(a, b, "#61bbd8", 0.16);
    for (const n of nodes) {
      circle(n, compact ? 3.5 : 5, "#081c2e", 1, true);
      circle(n, compact ? 3.5 : 5, "#79d9df", 0.58);
      if (n.id % 3 === 0) circle(n, 1.7, teal, 0.8, true);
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
    layout();
    if (!reduced.matches) frame = requestAnimationFrame(tick);
  }
  new ResizeObserver(layout).observe(canvas);
  new IntersectionObserver(([entry]) => {
    visible = !!entry?.isIntersecting;
    sync();
  }).observe(canvas);
  document.addEventListener("visibilitychange", sync);
  reduced.addEventListener("change", sync);
}
