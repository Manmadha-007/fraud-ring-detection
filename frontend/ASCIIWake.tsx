/*! ASCII wake by Bencho (https://bencho.dev/licence), MIT. Adapted for Threadturn. */
import { useEffect, useRef } from "react";

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

const ridge = [
  0.36, 0.24, 0.37, 0.48, 0.53, 0.52, 0.59, 0.65, 0.66, 0.53, 0.41, 0.48, 0.56, 0.7, 0.74, 0.78,
  0.87, 0.99, 1, 0.98, 0.84, 0.82, 0.77, 0.72, 0.72, 0.59, 0.54, 0.6, 0.74, 0.75, 0.71, 0.6, 0.52,
  0.47, 0.47, 0.25, 0.2, 0.42, 0.59,
];

/* Normalized coordinates keep the same skyline at every width.
   Fade the radius at the crest, and the opacity at the foot. */
function wave(x: number, y: number) {
  // Smoothly interpolate the uneven ridge from the reference.
  const u = clamp(x, 0, 1) * (ridge.length - 1);
  const i = Math.min(Math.floor(u), ridge.length - 2);
  const t = u - i;
  const a = ridge[Math.max(i - 1, 0)]!,
    b = ridge[i]!;
  const c = ridge[i + 1]!,
    d = ridge[Math.min(i + 2, ridge.length - 1)]!;
  const height =
    b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)));
  return clamp((y - 1 + height) / 0.46, 0, 1);
}

/* how long a press's ring takes to spread and fade, s */
const RING_S = 1.65;

export function ASCIIWake({
  /* how big a character is, px */
  size = 20,
  /* how wide the wake is, 0..100 */
  reach = 63,
  /* seconds for the wake to cool */
  trail = 1.2,
  /* how far the glyphs lean toward the hand, 0..100 */
  pull = 18,
}: {
  size?: number;
  reach?: number;
  trail?: number;
  pull?: number;
} = {}) {
  const cv = useRef<HTMLCanvasElement>(null);
  const knobs = useRef({ reach, trail, pull });
  knobs.current = { reach, trail, pull };
  const st = useRef({
    cols: 0,
    rows: 0,
    cw: 0,
    ch: 0,
    ox: 0,
    oy: 0,
    font: "",
    /* the wake, one number per cell */
    blend: new Float32Array(0),
    heat: new Float32Array(0),
    /* how far inside the shape each cell is, 0 outside to 1 */
    mask: new Float32Array(0),
    /* the hand: where it is, where it was last stamped, and how
       present it is (for the lean, which follows it out) */
    hx: -999,
    hy: -999,
    lx: NaN,
    ly: NaN,
    near: 0,
    inside: false,
    /* rings going out from presses */
    rings: [] as { x: number; y: number; t: number }[],
    raf: 0,
    ratio: 1,
  });

  /* the grid for a character size, cut to the shape */
  const build = () => {
    const s = st.current;
    const c = cv.current;
    if (!c) return;
    const r = Math.min(2, window.devicePixelRatio || 1);
    s.ratio = r;
    const W = c.clientWidth,
      H = c.clientHeight;
    c.width = Math.round(W * r);
    c.height = Math.round(H * r);
    // Smaller cells keep silhouettes legible on phones.
    const pitch = Math.min(size, Math.max(10, W / 76));
    s.ch = pitch * 0.82;
    s.cw = pitch * 0.62;
    s.cols = Math.floor(W / s.cw - 0.5);
    s.rows = Math.floor(H / s.ch);
    s.font = `600 ${Math.max(10, Math.round(pitch * 0.56))}px "Segoe UI", Arial, sans-serif`;
    s.blend = new Float32Array(s.cols * s.rows);
    s.heat = new Float32Array(s.cols * s.rows);
    s.mask = new Float32Array(s.cols * s.rows);
    /* the grid centred in the block, whatever is left over split */
    const ox = (s.ox = (W - s.cols * s.cw) / 2),
      oy = (s.oy = (H - s.rows * s.ch) / 2);
    for (let j = 0; j < s.rows; j++) {
      for (let i = 0; i < s.cols; i++) {
        const x = ox + (i + 0.5 + (j & 1) * 0.5) * s.cw,
          y = oy + (j + 0.5) * s.ch;
        s.mask[j * s.cols + i] = wave(x / W, y / H);
      }
    }
  };

  /* heat dropped on the grid in a soft round at a point */
  const stamp = (x: number, y: number, rad: number, amt: number) => {
    const s = st.current;
    x -= s.ox;
    y -= s.oy;
    const c0 = Math.max(0, Math.floor((x - rad) / s.cw));
    const c1 = Math.min(s.cols - 1, Math.ceil((x + rad) / s.cw));
    const r0 = Math.max(0, Math.floor((y - rad) / s.ch));
    const r1 = Math.min(s.rows - 1, Math.ceil((y + rad) / s.ch));
    const R2 = rad * rad;
    for (let j = r0; j <= r1; j++) {
      const dy = (j + 0.5) * s.ch - y;
      for (let i = c0; i <= c1; i++) {
        const dx = (i + 0.5 + (j & 1) * 0.5) * s.cw - x;
        const q = (dx * dx + dy * dy) / R2;
        if (q >= 1) continue;
        const t = 1 - q;
        const k = j * s.cols + i;
        s.heat[k] = Math.max(s.heat[k]!, amt * t * t);
      }
    }
  };

  /* the wake's width: one cell's worth at 0, a broad swathe at 100 */
  const radius = () => 12 + (clamp(knobs.current.reach, 0, 100) / 100) * 58;

  const paint = (dt = 0) => {
    const rise = 1 - Math.exp(-dt / 0.042);
    const release = 1 - Math.exp(-dt / 0.095);
    let settling = false;
    const s = st.current;
    const c = cv.current;
    if (!c || !s.cols) return;
    const g = c.getContext("2d")!;
    g.setTransform(s.ratio, 0, 0, s.ratio, 0, 0);
    g.clearRect(0, 0, c.width / s.ratio, c.height / s.ratio);
    /* one ink for everything, the theme's own */
    const ink = getComputedStyle(c).color;
    const accent = getComputedStyle(c).getPropertyValue("--green").trim();
    /* the resting dot: a real circle rather than a full stop, so
       it can be bigger than the face draws one */
    /* a halftone: the dot's AREA follows the density, up to nearly
       touching its neighbours where the shape is fullest */
    const dot = Math.min(s.cw, s.ch) * 0.44;
    g.font = s.font;
    g.textAlign = "center";
    g.textBaseline = "middle";
    /* the lean: up to most of a cell toward the hand, fading with
       distance over twice the wake's width */
    const lean = (clamp(knobs.current.pull, 0, 100) / 100) * s.near;
    const rad = radius();
    const far = rad * 2;
    const far2 = far * far;
    /* the hand's own heat, worked out fresh each frame rather than
       stored, so it never cools: a hand at rest keeps its patch */
    const R2 = rad * rad;
    /* the rings, as a band that passes rather than heat that stays:
       a press leaves nothing behind it, only the wave going out */
    const rings = s.rings.map((r) => {
      /* slow and smooth: it eases out as it spreads, a soft wide band
         that fades over its whole life rather than snapping off */
      const p = r.t / RING_S;
      const e = 1 - Math.pow(1 - p, 3);
      return {
        x: r.x,
        y: r.y,
        R: 8 + e * rad * 4.1,
        amp: 0.52 * (1 - p) ** 2 * (1 - Math.exp(-12 * p)),
      };
    });
    for (let j = 0; j < s.rows; j++) {
      const y = s.oy + (j + 0.5) * s.ch;
      for (let i = 0; i < s.cols; i++) {
        const k = j * s.cols + i;
        const m = s.mask[k]!;
        if (m <= 0) continue;
        /* odd rows sit half a cell over: a halftone screen */
        const cx = s.ox + (i + 0.5 + (j & 1) * 0.5) * s.cw;
        let h = s.heat[k]!;
        if (s.near > 0.002) {
          const q = ((cx - s.hx) ** 2 + (y - s.hy) ** 2) / R2;
          if (q < 1) h = Math.max(h, 0.78 * s.near * (1 - q) * (1 - q));
        }
        for (const r of rings) {
          /* a wide band, so the ring is a soft swell rather than a line */
          const d = (Math.hypot(cx - r.x, y - r.y) - r.R) / 20;
          if (d > -2.5 && d < 2.5) h += r.amp * Math.exp(-d * d);
        }
        // Each cell keeps its currency through the entire crossfade.
        // Leave extra space on narrow screens to keep both strokes of ₹ clear.
        const spaced = s.cw < 9;
        const eligible = !spaced || (i % 2 === 0 && j % 2 === 0);
        const heat = h * (0.55 + 0.45 * m);
        const t = eligible ? clamp((heat - 0.06) / 0.29, 0, 1) : 0;
        const target = t * t * (3 - 2 * t);
        const prev = s.blend[k]!;
        const delta = target - prev;
        const changing = Math.abs(delta) > 0.003;
        const reveal = changing ? prev + delta * (delta > 0 ? rise : release) : target;
        s.blend[k] = reveal;
        settling ||= changing;
        let x = cx;
        let yy = y;
        if (lean > 0.002) {
          const dx = s.hx - x,
            dy = s.hy - yy;
          const d2 = dx * dx + dy * dy;
          if (d2 < far2) {
            const f = 1 - d2 / far2;
            const d = Math.sqrt(d2) || 1;
            /* toward the hand by a share of the gap, never past it */
            const m = Math.min(d * 0.24, 14 * lean * f * f);
            x += (dx / d) * m;
            yy += (dy / d) * m;
          }
        }
        if (reveal < 1) {
          g.fillStyle = ink;
          g.globalAlpha = 0.37 * (1 - reveal) * (1 - Math.pow(j / s.rows, 2));
          g.beginPath();
          g.arc(x, yy, Math.max(0.45, dot * Math.sqrt(m)), 0, Math.PI * 2);
          g.fill();
        }
        if (reveal > 0) {
          g.globalAlpha = 0.88 * reveal;
          g.fillStyle = accent;
          const parity = spaced ? (i + j) / 2 : i + j;
          g.fillText(parity % 2 ? "₹" : "$", x, yy);
        }
      }
    }
    g.globalAlpha = 1;
    return settling;
  };

  /* the loop runs only while the wake is warm or the hand is moving */
  const run = () => {
    const s = st.current;
    if (s.raf) return;
    let prev = performance.now();
    const step = (t: number) => {
      const dt = clamp((t - prev) / 1000, 0, 0.05);
      prev = t;
      /* the cooling: the same fraction off every cell, so a trail
         of seconds T is down to a twentieth after T */
      const keep = Math.exp((-dt * 3) / Math.max(0.1, knobs.current.trail));
      let warm = 0;
      for (let k = 0; k < s.heat.length; k++) {
        const h = s.heat[k]! * keep;
        s.heat[k] = h;
        if (h > 0.06) warm = h;
        else s.heat[k] = 0;
      }
      /* the rings run outward for RING_S and are gone */
      s.rings = s.rings.filter((r) => (r.t += dt) < RING_S);
      /* the lean follows the hand in and out */
      s.near += ((s.inside ? 1 : 0) - s.near) * (1 - Math.exp(-dt / (s.inside ? 0.085 : 0.18)));
      const settling = paint(dt);
      const still =
        !settling && warm === 0 && !s.rings.length && Math.abs((s.inside ? 1 : 0) - s.near) < 0.004;
      s.raf = still ? 0 : requestAnimationFrame(step);
    };
    s.raf = requestAnimationFrame(step);
  };

  useEffect(() => {
    const observer = new ResizeObserver(() => {
      build();
      paint();
    });
    observer.observe(cv.current!);
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const reset = () => {
      const s = st.current;
      cancelAnimationFrame(s.raf);
      s.raf = s.near = 0;
      s.inside = false;
      s.lx = NaN;
      s.rings = [];
      s.heat.fill(0);
      s.blend.fill(0);
      paint();
    };
    motion.addEventListener("change", reset);
    window.addEventListener("blur", reset);
    return () => {
      observer.disconnect();
      motion.removeEventListener("change", reset);
      window.removeEventListener("blur", reset);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [size]);
  useEffect(
    () => () => {
      cancelAnimationFrame(st.current.raf);
      st.current.raf = 0;
    },
    [],
  );
  useEffect(() => {
    /* a theme flip turns the shading round, so the field is rebuilt */
    const mo = new MutationObserver(() => {
      build();
      paint();
    });
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => mo.disconnect();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /* the pointer in the block's own units — the wall zooms cards */
  const where = (e: React.PointerEvent) => {
    const r = e.currentTarget.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  };

  /* the hand stamps along the whole line since its last frame, a
     stamp every third of a radius, so a flick is one stroke */
  const move = (e: React.PointerEvent) => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const s = st.current;
    const { x, y } = where(e);
    const rad = radius();
    if (Number.isNaN(s.lx)) {
      s.lx = x;
      s.ly = y;
    }
    const d = Math.hypot(x - s.lx, y - s.ly);
    const n = Math.max(1, Math.ceil(d / (rad / 3)));
    for (let k = 1; k <= n; k++) {
      const f = k / n;
      stamp(s.lx + (x - s.lx) * f, s.ly + (y - s.ly) * f, rad, 0.42);
    }
    s.lx = x;
    s.ly = y;
    s.hx = x;
    s.hy = y;
    s.inside = true;
    run();
  };

  return (
    <div
      className="asc"
      onPointerEnter={(e) => {
        const s = st.current;
        s.lx = NaN;
        move(e);
      }}
      onPointerMove={move}
      onPointerCancel={() => {
        st.current.inside = false;
        st.current.lx = NaN;
        run();
      }}
      onPointerLeave={() => {
        const s = st.current;
        s.inside = false;
        s.lx = NaN;
        run();
      }}
      onPointerDown={(e) => {
        if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
        const { x, y } = where(e);
        if (st.current.rings.length >= 5) st.current.rings.shift();
        st.current.rings.push({ x, y, t: 0 });
        run();
      }}
      aria-hidden="true"
    >
      <canvas ref={cv} className="asc-canvas" aria-hidden="true" />
    </div>
  );
}
