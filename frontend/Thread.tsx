import { useMoneyRoll } from "./MoneyRoll";
import { useEffect, useState } from "react";
// A continuous five-leg path. Draw the lower passes before the bridges.
const stops = [0, 4, 10.6, 13.4, 20, 24];
const passStarts = [0, 8, 16, 4, 12, 20];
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
const legs = stops.slice(0, 5).map((s, i) => line(s, stops[i + 1]!));
const passGeometry = passStarts.map((u) => {
  const a = u - 0.025,
    b = u + 4.025;
  return {
    u,
    maskId: `thread-pass-${u}`,
    maskPath: line(u - 0.03, u + 4.03),
    backing: line(a, b, -1) + " " + line(a, b, 1).split(" ").reverse().join(" "),
    strands: Array.from({ length: 39 }, (_, i) => ({
      points: line(a, b, i / 19 - 1),
      width: 0.85 + 1.22 * Math.pow(i / 38, 2),
    })),
    overlappingLegs: stops
      .slice(0, 5)
      .map((s, i) => ({ i, overlaps: stops[i + 1]! > u && s < u + 4 }))
      .filter((entry) => entry.overlaps)
      .map((entry) => entry.i),
  };
});
const primaryPassForLeg = stops
  .slice(0, 5)
  .map((s) => passStarts.find((u) => u <= s && s < u + 4) ?? passStarts[0]!);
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
  const money = useMoneyRoll(rows[step]!.amount);
  const [completed, setCompleted] = useState<ReadonlySet<number>>(() => new Set());
  const [resetting, setResetting] = useState(false);

  useEffect(() => {
    if (!resetting || !running) return;
    const timer = window.setTimeout(() => {
      setCompleted(new Set());
      setResetting(false);
      advance();
    }, 520);
    return () => window.clearTimeout(timer);
  }, [resetting, running, advance]);

  function choose(i: number) {
    if (resetting) {
      setResetting(false);
      setCompleted(new Set());
    }
    select(i);
  }

  function finish() {
    if (resetting) return;
    // Manual selection can start halfway around the ring. Finish the missing
    // legs before clearing the route at the end of a pass.
    if (step === rows.length - 1 && rows.every((_, i) => i === step || completed.has(i))) {
      setCompleted((previous) => new Set(previous).add(step));
      setResetting(true);
      return;
    }
    if (!completed.has(step)) setCompleted((previous) => new Set(previous).add(step));
    advance();
  }

  return (
    <div className="thread" data-running={running} data-resetting={resetting}>
      <svg viewBox="0 0 700 540" fill="none" aria-hidden="true">
        <defs>
          {passGeometry.map((pass) => (
            <mask
              key={pass.maskId}
              id={pass.maskId}
              maskUnits="userSpaceOnUse"
              x="0"
              y="0"
              width="700"
              height="540"
            >
              <polyline
                points={pass.maskPath}
                stroke="white"
                strokeWidth="16"
                strokeLinecap="butt"
                strokeLinejoin="round"
              />
            </mask>
          ))}
        </defs>
        {passGeometry.map((pass) => (
          <g key={pass.u}>
            <polygon fill={paper} stroke="none" points={pass.backing} />
            {pass.strands.map((strand, i) => (
              <polyline
                key={i}
                points={strand.points}
                stroke="#101a15"
                strokeWidth={strand.width}
              />
            ))}
            <g
              className="route"
              mask={`url(#${pass.maskId})`}
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth="8"
              stroke="#42f786"
            >
              {pass.overlappingLegs.map((legIndex) => {
                const isPrimary = primaryPassForLeg[legIndex] === pass.u;
                return (
                  <polyline
                    key={legIndex}
                    points={legs[legIndex]}
                    className={completed.has(legIndex) ? "legComplete" : "legPending"}
                    data-complete={isPrimary ? completed.has(legIndex) : undefined}
                  />
                );
              })}
              {!resetting && pass.overlappingLegs.includes(step) && (
                <polyline
                  key={"active" + step}
                  className="currentLeg"
                  points={legs[step]}
                  pathLength="1"
                  stroke="#42f786"
                  onAnimationEnd={primaryPassForLeg[step] === pass.u ? finish : undefined}
                />
              )}
            </g>
          </g>
        ))}
      </svg>
      {rows.map((row, i) => {
        const [x, y] = point(stops[i]!);
        const isArrival = !resetting && i === (step + 1) % rows.length;
        return (
          <button
            key={row.from}
            style={{ left: x / 7 + "%", top: y / 5.4 + "%" }}
            aria-label={"Trace " + row.amount + " from " + row.from}
            data-arrival={isArrival}
            data-reached={completed.has(i)}
            aria-pressed={!resetting && i === step}
            onClick={() => choose(i)}
          >
            <span key={isArrival ? `arr-${step}` : row.from}>{row.from}</span>
            {step === i && !resetting && money}
          </button>
        );
      })}
    </div>
  );
}
