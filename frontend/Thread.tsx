import { useState } from "react";
// A continuous five-leg path. Draw the lower passes before the bridges.
const stops = [0, 4, 10.6, 13.4, 20, 24];
const paper = "#f7f6ef";
function point(u: number, offset = 0) {
  const t = (u * Math.PI) / 12;
  const x = 350 + 92 * (Math.sin(t) + 2 * Math.sin(2 * t));
  const y = 303 + 77 * (Math.cos(t) - 2 * Math.cos(2 * t));
  const a = Math.atan2(
    77 * (-Math.sin(t) + 4 * Math.sin(2 * t)),
    92 * (Math.cos(t) + 4 * Math.cos(2 * t)),
  );
  const twist = 2 * t + 0.65;
  const w = offset * (41 + 18 * Math.cos(3 * t + 0.5));
  return [
    x - w * Math.sin(a) + offset * 22 * Math.cos(twist),
    y + w * Math.cos(a) + offset * 18 * Math.sin(twist),
  ] as const;
}
function line(start: number, end: number, offset = 0) {
  const n = Math.ceil((end - start) * 16);
  return Array.from({ length: n + 1 }, (_, i) =>
    point(start + ((end - start) * i) / n, offset)
      .map((v) => v.toFixed(1))
      .join(","),
  ).join(" ");
}
const passes = [0, 8, 16, 4, 12, 20].map((u) => {
  const a = u - 0.025,
    b = u + 4.025;
  return (
    <g key={u}>
      <polygon
        fill={paper}
        stroke="none"
        points={line(a, b, -1) + " " + line(a, b, 1).split(" ").reverse().join(" ")}
      />
      {Array.from({ length: 39 }, (_, i) => (
        <polyline
          key={i}
          points={line(a, b, i / 19 - 1)}
          stroke="#101a15"
          strokeWidth={0.85 + 1.22 * Math.pow(i / 38, 2)}
        />
      ))}
    </g>
  );
});
const legs = stops.slice(0, 5).map((s, i) => line(s, stops[i + 1]!));
export function Thread({
  rows,
  step,
  select,
  running,
  advance,
}: {
  rows: { from: string; amount: string }[];
  step: number;
  select: (i: number) => void;
  running: boolean;
  advance: () => void;
}) {
  const [completed, setCompleted] = useState<ReadonlySet<number>>(() => new Set());
  function finish() {
    if (!completed.has(step)) setCompleted((previous) => new Set(previous).add(step));
    advance();
  }
  return (
    <div className="thread" data-running={running}>
      <svg viewBox="0 0 700 540" fill="none" aria-hidden="true">
        {passes}
        <g
          className="route"
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth="8"
          stroke="#42f786"
        >
          {legs.map((points, i) => (
            <polyline key={i} points={points} data-complete={completed.has(i)} />
          ))}
          <polyline
            key={"active" + step}
            className="currentLeg"
            points={legs[step]}
            pathLength="1"
            stroke={completed.has(step) ? "#00c965" : "#42f786"}
            onAnimationEnd={finish}
          />
        </g>
      </svg>
      {rows.map((row, i) => {
        const [x, y] = point(stops[i]!);
        return (
          <button
            key={row.from}
            style={{ left: x / 7 + "%", top: y / 5.4 + "%" }}
            aria-label={"Trace " + row.amount + " from " + row.from}
            data-arrival={i === (step + 1) % 5}
            aria-pressed={i === step}
            onClick={() => select(i)}
          >
            <span>{row.from}</span>
            {step === i && <strong key={step}>{row.amount}</strong>}
          </button>
        );
      })}
    </div>
  );
}
