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
const dots = continents();
// Illustrative anchors in account order. No geolocation is inferred from the replay.
const anchors = [sphere(0, 51), sphere(77, 28), sphere(104, 1), sphere(28, -26), sphere(-17, 15)];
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
const routes = anchors.map((a, i) => arc(a, anchors[(i + 1) % 5]!));
const network = [
  ...anchors,
  sphere(-74, 41),
  sphere(-122, 38),
  sphere(-46, -23),
  sphere(139, 36),
  sphere(151, -34),
  sphere(-99, 19),
];
const contextRoutes = [
  [0, 5],
  [5, 7],
  [6, 5],
  [4, 7],
  [6, 8],
  [8, 9],
  [9, 2],
  [7, 10],
  [10, 6],
  [8, 1],
  [3, 0],
  [4, 1],
].map(([a, b]) => arc(network[a!]!, network[b!]!));
const tilt = 17 * rad,
  sin = Math.sin(tilt),
  cos = Math.cos(tilt);
function draw(
  ctx: CanvasRenderingContext2D,
  angle: number,
  elapsed: number,
  active: number,
  amount: string,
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
  const glow = ctx.createRadialGradient(0, 0, R - 1, 0, 0, 350);
  glow.addColorStop(0, "#42ff9426");
  glow.addColorStop(1, "#42ff9400");
  circle(0, 0, 350, glow);
  const sea = ctx.createRadialGradient(-64, -88, 0, 0, 0, R);
  sea.addColorStop(0, "#122b20");
  sea.addColorStop(0.85, "#07130e");
  sea.addColorStop(1, "#143124");
  circle(0, 0, R, sea);
  ctx.strokeStyle = "#70ffa452";
  ctx.lineWidth = 1;
  ctx.stroke();
  ctx.lineWidth = 0.65;
  ctx.strokeStyle = "#91f1b432";
  ctx.beginPath();
  for (let lon = 0; lon < 360; lon += 15) {
    let front = false;
    for (let lat = -90; lat <= 90; lat += 3) {
      const [x, y, z] = project(sphere(lon, lat));
      if (z > 0) {
        if (front) ctx.lineTo(x, y);
        else ctx.moveTo(x, y);
      }
      front = z > 0;
    }
  }
  for (let lat = -75; lat <= 75; lat += 15) {
    let front = false;
    for (let lon = -180; lon <= 180; lon += 3) {
      const [x, y, z] = project(sphere(lon, lat));
      if (z > 0) {
        if (front) ctx.lineTo(x, y);
        else ctx.moveTo(x, y);
      }
      front = z > 0;
    }
  }
  ctx.stroke();
  const light = ctx.createLinearGradient(-120, -230, 125, 265);
  light.addColorStop(0, "#98ffc2");
  light.addColorStop(0.53, "#52ee87");
  light.addColorStop(1, "#178751");
  ctx.beginPath();
  for (const dot of dots) {
    const [x, y, z] = project(dot);
    if (z <= 0) continue;
    const r = 0.54 + 1.06 * Math.sqrt(z);
    ctx.moveTo(x + r, y);
    ctx.arc(x, y, r, 0, Math.PI * 2);
  }
  ctx.fillStyle = light;
  ctx.fill();
  function route(path: Point[], idx: number, selected: boolean, ambient: boolean) {
    const phase = selected ? Math.min(1, elapsed / 1.75) : (elapsed * 0.38 + idx * 0.381) % 1;
    ctx.beginPath();
    let visible = false;
    for (let i = 0; i < path.length; i++) {
      const [x, y, z] = project(path[i]!);
      if (z < 0 && x * x + y * y < R * R) {
        visible = false;
        continue;
      }
      if (visible) ctx.lineTo(x, y);
      else ctx.moveTo(x, y);
      visible = true;
    }
    ctx.lineWidth = selected ? 2.6 : ambient ? 1 : 1.45;
    ctx.strokeStyle = selected ? "#fff" : ambient ? "#8dfdb35e" : "#a3ffbfce";
    ctx.stroke();
    const pos = phase * (path.length - 1);
    const k = Math.min(Math.floor(pos), path.length - 2);
    const a = path[k]!,
      b = path[k + 1]!,
      f = pos - k;
    const [x, y, z] = project([
      a[0] + (b[0] - a[0]) * f,
      a[1] + (b[1] - a[1]) * f,
      a[2] + (b[2] - a[2]) * f,
    ]);
    if (z < 0 && x * x + y * y < R * R) return;
    const radius = selected ? 6 : ambient ? 2.6 : 3.4;
    ctx.shadowColor = "#55ff98";
    ctx.shadowBlur = 14;
    circle(x, y, radius, selected ? "white" : "#9dffbc");
    ctx.shadowBlur = 0;
  }
  contextRoutes.forEach((p, i) => route(p, i, false, true));
  routes.forEach((p, i) => route(p, i, i === active, false));
  anchors.forEach((p, i) => {
    const [x, y, z] = project(p);
    if (z <= 0) return;
    const hot = i === active || i === (active + 1) % 5;
    circle(x, y, hot ? 15 : 10, "#71ff9e4f");
    circle(x, y, hot ? 8 : 5, "#03150b");
    circle(x, y, hot ? 5 : 3, "#fff");
  });
  // Keep the amount anchored to the visible section of the highlighted arc.
  const [x, y, z] = project(routes[active]![40]!);
  if (z > 0) {
    ctx.save();
    ctx.globalAlpha = Math.min(1, z * 5);
    ctx.font = "600 22px Fig, sans-serif";
    const w = ctx.measureText(amount).width + 34;
    const tx = Math.min(294 - w / 2, Math.max(-294 + w / 2, x));
    const ty = Math.min(265, Math.max(-260, y - 32));
    ctx.fillStyle = "#fff";
    ctx.shadowBlur = 22;
    ctx.shadowColor = "#0008";
    ctx.beginPath();
    ctx.roundRect(tx - w / 2, ty - 20, w, 40, 20);
    ctx.fill();
    ctx.fillStyle = "#07100a";
    ctx.shadowBlur = 0;
    ctx.textAlign = "center";
    ctx.fillText(amount, tx, ty + 7);
    ctx.restore();
  }
}
export function Globe({
  step,
  playing,
  amount,
}: {
  step: number;
  playing: boolean;
  amount: string;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [paused, pause] = useState(false);
  const state = useRef({ angle: 38 * rad, time: 0, step });
  useEffect(() => {
    const canvas = ref.current!,
      ctx = canvas.getContext("2d");
    if (!ctx) return;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const v = state.current;
    if (v.step !== step) {
      v.step = step;

      v.time = 0;
      if (paused) v.angle = 38 * rad;
    }
    let frame = 0,
      last = 0,
      visible = false;
    function tick(now: number) {
      if (!ctx) return;
      const dt = last ? Math.min(0.08, (now - last) / 1000) : 0;
      if (dt > 0 && dt < 1 / 35) {
        frame = requestAnimationFrame(tick);
        return;
      }
      last = now;
      if (motion.matches) {
        v.angle = 38 * rad;
        v.time = 1.75;
      } else if (!paused) {
        v.time += dt;
        if (playing || v.time < 2) {
          const d = 38 * rad - v.angle;
          v.angle += Math.atan2(Math.sin(d), Math.cos(d)) * (1 - Math.exp(-dt * 4));
        } else v.angle -= dt * (Math.PI / 30);
      }
      draw(ctx, v.angle, v.time, step, amount);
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
      observer.disconnect();
      resize.disconnect();
      motion.removeEventListener("change", refresh);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, [step, playing, paused, amount]);
  return (
    <div className="earth">
      <canvas ref={ref} aria-hidden="true" />
      <button
        className="orbitToggle"
        onClick={() => pause(!paused)}
        aria-label={paused ? "Resume globe animation" : "Pause globe animation"}
      >
        <span aria-hidden="true">{paused ? "▶" : "Ⅱ"}</span>
      </button>
      <small>Illustrative routes</small>
    </div>
  );
}
