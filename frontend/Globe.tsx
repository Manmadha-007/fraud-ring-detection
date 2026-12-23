import { useEffect, useRef, useState } from "react";
import { land } from "./land";

const rad = Math.PI / 180;
type Point = [number, number, number];
function sphere(lon: number, lat: number): Point {
  const r = Math.cos(lat * rad);
  return [r * Math.sin(lon * rad), Math.sin(lat * rad), r * Math.cos(lon * rad)];
}
function continents() {
  const mask = atob(land),
    points: Point[] = [];
  let bit = 0;
  for (let lat = -89; lat <= 89; lat++) {
    const n = Math.round(360 * Math.cos(lat * rad));
    for (let j = 0; j < n; j++, bit++)
      if (mask.charCodeAt(bit >> 3) & (1 << (bit % 8)))
        points.push(sphere((360 * j) / n - 180, lat));
  }
  return points;
}
// Illustrative hubs only. No account locations are used.
const hubs = [
  sphere(-0.13, 51.51),
  sphere(55.27, 25.2),
  sphere(103.82, 1.35),
  sphere(28.05, -26.2),
  sphere(-17, 15),
  sphere(-74, 41),
  sphere(-122, 38),
  sphere(-46, -23),
  sphere(139, 36),
  sphere(151, -34),
  sphere(-99, 19),
  sphere(-70, -33),
  sphere(-158, 21),
  sphere(174, -37),
  sphere(121, 31),
];
function arc(a: Point, b: Point) {
  return Array.from({ length: 81 }, (_, i): Point => {
    const t = i / 80,
      x = a[0] * (1 - t) + b[0] * t,
      y = a[1] * (1 - t) + b[1] * t,
      z = a[2] * (1 - t) + b[2] * t;
    const scale = (1 + 0.24 * Math.sin(t * Math.PI)) / Math.hypot(x, y, z);
    return [x * scale, y * scale, z * scale];
  });
}

function transactions() {
  return hubs.map((start, i) => {
    // Keep routes regional or transoceanic, avoiding nearly antipodal pairs.
    const ends = hubs.filter((end) => {
      const distance = Math.hypot(start[0] - end[0], start[1] - end[1], start[2] - end[2]);
      return distance > 0.45 && distance < 1.65;
    });
    const path = () => arc(start, ends[Math.floor(Math.random() * ends.length)]!);
    return { path, points: path(), phase: i / hubs.length, speed: 0.14 + Math.random() * 0.09 };
  });
}
const tilt = 17 * rad,
  sin = Math.sin(tilt),
  cos = Math.cos(tilt);
function draw(
  ctx: CanvasRenderingContext2D,
  angle: number,
  dt: number,
  dots: Point[],
  routes: ReturnType<typeof transactions>,
  wake: { x: number; y: number; heat: Float32Array },
  still: boolean,
) {
  const size = ctx.canvas.width;
  ctx.setTransform(size / 720, 0, 0, size / 720, size / 2, size / 2);
  ctx.clearRect(-360, -360, 720, 720);
  const c = Math.cos(angle),
    s = Math.sin(angle),
    R = 271;
  function project([x, y, z]: Point): Point {
    const depth = z * c + x * s;
    return [(x * c - z * s) * R, (depth * sin - y * cos) * R, depth * cos + y * sin];
  }
  function circle(x: number, y: number, r: number, color: string | CanvasGradient) {
    ctx.beginPath();
    ctx.arc(x, y, r, 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();
  }

  const sea = ctx.createRadialGradient(-94, -116, 15, 0, 0, R);
  sea.addColorStop(0, "#ffffff");
  sea.addColorStop(0.75, "#eef1ef");
  sea.addColorStop(0.96, "#dce2df");
  sea.addColorStop(1, "#e6ebe8");
  circle(0, 0, R, sea);

  // Match the footer's fast reveal and softer release, attached to the rotating surface.
  const rise = still ? 1 : 1 - Math.exp(-dt / 0.042);
  const release = still ? 1 : 1 - Math.exp(-dt / 0.095);
  function intensity(i: number, x: number, y: number) {
    const t = Math.max(0, 1 - ((x - wake.x) ** 2 + (y - wake.y) ** 2) / 8100);
    const target = t * t * (3 - 2 * t);
    const prev = wake.heat[i]!;
    return (wake.heat[i] = prev + (target - prev) * (target > prev ? rise : release));
  }
  const shade = ctx.createLinearGradient(-140, -210, 140, 210);
  shade.addColorStop(0, "#aab1af");
  shade.addColorStop(1, "#798481");
  ctx.fillStyle = shade;
  const lit: Point[] = [];
  ctx.beginPath();
  for (let i = 0; i < dots.length; i++) {
    const [x, y, z] = project(dots[i]!);
    if (z <= 0) {
      wake.heat[i] = 0;
      continue;
    }
    const r = 0.72 + 0.8 * Math.sqrt(z);
    const h = intensity(i, x, y);
    if (h > 0.01) lit.push([x, y, h]);
    // Small batches keep canvas tessellation cheap on software renderers.
    if (i % 128 === 0) {
      ctx.fill();
      ctx.beginPath();
    }
    ctx.moveTo(x + r, y);
    ctx.arc(x, y, r, 0, Math.PI * 2);
  }
  ctx.fill();
  for (const [x, y, h] of lit) {
    ctx.globalAlpha = h;
    circle(x, y, 1.5 + h, "#55f58a");
  }
  ctx.globalAlpha = 1;

  for (const route of routes) {
    route.phase += dt * route.speed;
    if (route.phase >= 1) {
      route.phase -= 1;
      route.points = route.path();
    }
    const phase = route.phase;
    ctx.globalAlpha = Math.min(1, phase * 8, (1 - phase) * 8);
    ctx.beginPath();
    let visible = false;
    const head = Math.round(phase * (route.points.length - 1));
    let marker: Point | undefined;
    for (let i = 0; i < route.points.length; i++) {
      const point = project(route.points[i]!);
      const [x, y, z] = point;
      if (z < 0 && x * x + y * y < R * R) {
        visible = false;
        continue;
      }
      if (visible) ctx.lineTo(x, y);
      else ctx.moveTo(x, y);
      visible = true;
      if (i === head) marker = point;
    }
    ctx.lineWidth = 1.2;
    ctx.strokeStyle = "#59666299";
    ctx.stroke();
    if (marker) circle(marker[0], marker[1], 3.5, "#596662");
  }
  ctx.globalAlpha = 1;
  hubs.forEach((hub, i) => {
    const [x, y, z] = project(hub);
    if (z <= 0) return;
    const h = intensity(dots.length + i, x, y);
    circle(x, y, 6.5, "#ffffffd9");
    circle(x, y, 4.6, "#535e5b");
    ctx.globalAlpha = h;
    circle(x, y, 5, "#55f58a");
    ctx.globalAlpha = 1;
  });
}

export function Globe() {
  const [wide, setWide] = useState(() => matchMedia("(min-width: 1025px)").matches);
  useEffect(() => {
    const query = matchMedia("(min-width: 1025px)");
    const update = () => setWide(query.matches);
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);
  return wide ? <RotatingGlobe /> : null;
}

function RotatingGlobe() {
  const [dots] = useState(continents);
  const [routes] = useState(transactions);
  const ref = useRef<HTMLCanvasElement>(null);
  const clock = useRef(0);
  const [paused, pause] = useState(false);
  useEffect(() => {
    const canvas = ref.current!;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const wake = { x: Infinity, y: Infinity, heat: new Float32Array(dots.length + hubs.length) };
    function move(event: PointerEvent) {
      const box = canvas.getBoundingClientRect();
      wake.x = ((event.clientX - box.left) / box.width - 0.5) * 720;
      wake.y = ((event.clientY - box.top) / box.height - 0.5) * 720;
      if (paused || motion.matches) refresh();
    }
    function leave() {
      wake.x = wake.y = Infinity;
      if (paused || motion.matches) {
        wake.heat.fill(0);
        refresh();
      }
    }
    canvas.addEventListener("pointermove", move);
    canvas.addEventListener("pointerleave", leave);
    canvas.addEventListener("pointercancel", leave);
    let frame = 0,
      last = 0,
      visible = false;
    function tick(now: number) {
      if (!ctx) return;
      const dt = last ? (now - last) / 1000 : 0;
      if (!last || dt >= 1 / 32) {
        last = now;

        const still = paused || motion.matches;
        const delta = still ? 0 : dt;
        clock.current += delta;
        draw(ctx, (32 + clock.current * 4) * rad, delta, dots, routes, wake, still);
      }
      if (!paused && !motion.matches && visible && !document.hidden)
        frame = requestAnimationFrame(tick);
    }
    function refresh() {
      cancelAnimationFrame(frame);
      last = 0;
      if (visible && !document.hidden) tick(performance.now());
    }
    const resize = new ResizeObserver(() => {
      canvas.width = canvas.height = Math.min(
        1600,
        Math.round(canvas.clientWidth * devicePixelRatio),
      );
      refresh();
    });
    const observer = new IntersectionObserver(([entry]) => {
      visible = !!entry?.isIntersecting;
      refresh();
    });
    observer.observe(canvas);
    resize.observe(canvas);
    motion.addEventListener("change", refresh);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      cancelAnimationFrame(frame);
      canvas.removeEventListener("pointermove", move);
      canvas.removeEventListener("pointerleave", leave);
      canvas.removeEventListener("pointercancel", leave);
      observer.disconnect();
      resize.disconnect();
      motion.removeEventListener("change", refresh);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, [paused, dots, routes]);
  return (
    <section className="networkStage" aria-label="Simulated payment network">
      <canvas ref={ref} aria-hidden="true" />
      <button
        type="button"
        onClick={() => pause(!paused)}
        aria-label={paused ? "Resume globe animation" : "Pause globe animation"}
      >
        <svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
          <path d={paused ? "M3 1L15 8L3 15Z" : "M3 2H6V14H3ZM10 2H13V14H10Z"} />
        </svg>
      </button>
    </section>
  );
}
