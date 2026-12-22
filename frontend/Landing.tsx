import { Thread } from "./Thread";

import { useEffect, useRef, useState, type MouseEvent } from "react";
import "./landing.css";
// Five settled transfers in the World 038 teaching example.
const transfers = [
  {
    from: "E714",
    to: "A62A",
    time: "15:14",
    amount: "₹948",
  },
  {
    from: "A62A",
    to: "56AA",
    time: "16:36",
    amount: "₹740",
  },
  { from: "56AA", to: "5D42", time: "16:45", amount: "₹663" },
  {
    from: "5D42",
    to: "9E32",
    time: "16:56",
    amount: "₹406.19",
  },
  {
    from: "9E32",
    to: "E714",
    time: "17:34",
    amount: "₹267",
  },
];
const arrows = {
  out: "M5 19L19 5M5 5H19V19",
  right: "M3 12H21M13 4L21 12L13 20",
  back: "M4 8H13A6 6 0 0 1 13 20H9 M9 3L4 8L9 13",
};
function Arrow({ direction }: { direction: keyof typeof arrows }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
      <path
        d={arrows[direction]}
        stroke="currentColor"
        strokeWidth="2.1"
        fill="none"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
function Mark({ plain = false }: { plain?: boolean }) {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true">
      {!plain && <rect width="48" height="48" fill="#55f58a" rx="13" />}
      <path
        d="M2 15Q2 3 14 3H35L26 12H15Q11 12 11 16V30L2 39ZM15 19L24 10V32Q24 36 28 36H35Q38 36 38 32V18L47 9V33Q47 45 35 45H27Q15 45 15 33ZM28 16L37 7V25L28 34Z"
        transform={plain ? undefined : "translate(6 6)scale(.75)"}
        fill={plain ? "currentColor" : "black"}
      />
    </svg>
  );
}
const curves = Array.from({ length: 48 }, (_, i) => {
  const a = i / 47;
  return (
    <path
      key={i}
      d={`M-60 ${420 + 153 * a} C ${229 - 120 * a} ${486 + 175 * a} ${261 - 88 * a} ${112 - 96 * a} 540 ${172 + 149 * a} S ${825 + 164 * a} ${569 - 281 * a} 1160 ${188 - 165 * a}`}
    />
  );
});
function Waves() {
  return (
    <svg
      className="filaments"
      aria-hidden="true"
      viewBox="0 0 1060 650"
      fill="none"
      stroke="#55f58a"
      strokeWidth="1.35"
    >
      {curves}
    </svg>
  );
}
// One fifth of the ring per transfer, read clockwise from the top.
const thread = Array.from({ length: 32 }, (_, i) => {
  const t = i / 31;
  return (
    <ellipse
      key={i}
      cx="300"
      cy="300"
      rx={161 + 61 * t}
      ry={222 - 61 * t}
      transform={"rotate(" + t * 150 + " 300 300)"}
    />
  );
});
function Loop({
  step: selected,
  choose,
  history,
}: {
  step: number;
  choose: (i: number) => void;
  history: boolean;
}) {
  const [preview, setPreview] = useState<number | null>(null);
  const step = preview ?? selected;
  const transfer = transfers[step]!;
  return (
    <div className="loop" data-history={history}>
      <svg viewBox="0 0 600 600" aria-hidden="true" fill="none">
        <g className="strands" stroke="currentColor" strokeWidth="1.15">
          {thread}
        </g>
        <g className="echo" stroke="currentColor" strokeDasharray="2 6">
          <circle cx="300" cy="300" r="248" />
          <circle cx="300" cy="300" r="276" />
        </g>
        <g transform={"rotate(" + (step * 72 - 90) + " 300 300)"}>
          <circle
            key={step}
            className="segment"
            cx="300"
            cy="300"
            r="193"
            pathLength="100"
            stroke="currentColor"
            strokeWidth="8"
            strokeDasharray="20 80"
          />
          <path
            d="M 8 -16 L -4 0 L -16 -16"
            transform="rotate(36 300 300) translate(497 303)"
            stroke="currentColor"
            strokeWidth="8"
          />
        </g>
      </svg>
      {transfers.map((row, i) => (
        <button
          key={row.from}
          aria-label={"Show transfer from " + row.from}
          onPointerEnter={(event) => {
            if (event.pointerType === "mouse") setPreview(i);
          }}
          onPointerLeave={() => setPreview(null)}
          onFocus={() => setPreview(i)}
          onBlur={() => setPreview(null)}
          aria-pressed={i === selected}
          data-current={i === step}
          onClick={() => choose(i)}
        >
          {row.from}
        </button>
      ))}
      <div className="readout" key={step} aria-live="polite">
        <small>{transfer.time} UTC</small>
        <strong>{transfer.amount}</strong>
        <span>
          {transfer.from} → {transfer.to}
        </span>
      </div>
    </div>
  );
}
function Desks() {
  return (
    <section id="workspaces">
      <h2>Choose a workspace.</h2>
      <div className="desks">
        <a href="#/pay">
          <h3>Send a payment</h3>
          <p>Pick a wallet and respond to verification requests.</p>
          <Arrow direction="out" />
          <div className="art" aria-hidden="true">
            <div className="bankCard">
              <Mark plain />
              <Waves />
              <b>₹10,000</b>
              <small>DEMO WALLET</small>
            </div>
          </div>
        </a>
        <a href="#/investigate">
          <h3>Investigate activity</h3>
          <p>Inspect a payment network and review flagged transfers.</p>
          <Arrow direction="out" />
          <div className="art" aria-hidden="true">
            <svg className="connections" viewBox="0 0 360 230">
              {Array.from({ length: 28 }, (_, i) => {
                const a = (i * Math.PI) / 14,
                  r = 78 + ((i * 47) % 85),
                  x = 180 + r * Math.sin(a),
                  y = 118 + r * 0.63 * Math.cos(a);
                return (
                  <g key={i} style={{ animationDelay: (i % 7) * 38 + "ms" }}>
                    <path
                      d={"M180 118Q" + (x - 28) + " 110 " + x + " " + y}
                      fill="none"
                      stroke="currentColor"
                    />
                    <path
                      className="signalPath"
                      d={"M180 118Q" + (x - 28) + " 110 " + x + " " + y}
                      pathLength="1"
                      fill="none"
                      stroke="white"
                      strokeWidth="2"
                    />
                    <circle cx={x} cy={y} r={i % 3 ? 4 : 9} />
                  </g>
                );
              })}
              <circle
                className="pulse"
                cx="180"
                cy="118"
                r="32"
                stroke="currentColor"
                strokeWidth="2"
                fill="none"
              />
              <circle cx="180" cy="118" r="32" fill="#55f58a" />
              <circle cx="180" cy="118" r="21" fill="#090b09" />
            </svg>
          </div>
        </a>
        <a href="#/cases">
          <h3>Review a ring</h3>
          <p>Compare candidate groups and check the underlying ledger.</p>
          <Arrow direction="out" />
          <div className="art" aria-hidden="true">
            <div className="sheet">
              <b>Transfer ledger</b>
              {transfers.slice(0, 4).map((t) => (
                <span key={t.time}>
                  {t.time}　{t.from}
                  <strong>{t.amount}</strong>
                </span>
              ))}
            </div>
          </div>
        </a>
      </div>
    </section>
  );
}
function Wordmark() {
  const word = useRef<HTMLAnchorElement>(null);
  useEffect(() => {
    const node = word.current!;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (!entry) return;
        if (entry.intersectionRatio >= 0.14) node.classList.add("revealed");
        else if (!entry.isIntersecting) node.classList.remove("revealed");
      },
      { threshold: [0, 0.14] },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  return (
    <a className="word" href="#top" ref={word} aria-label="Threadturn, back to top">
      <Mark plain />
      <span aria-hidden="true">
        {"threadturn".split("").map((char, i) => (
          <span key={i} style={{ transitionDelay: (i + 1) * 46 + "ms" }}>
            {char}
          </span>
        ))}
      </span>
    </a>
  );
}
export function Landing() {
  useEffect(() => {
    const previous = document.title;
    document.title = "Threadturn · Payment investigations";
    return () => {
      document.title = previous;
    };
  }, []);

  const [history, showHistory] = useState(false);
  const menu = useRef<HTMLDialogElement>(null);
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(
    () => !matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  const [visible, setVisible] = useState(true);
  const [menuOpen, setMenuOpen] = useState(false);
  const visual = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const respectMotion = () => {
      if (motion.matches) setPlaying(false);
    };
    let onScreen = true;
    const update = () => setVisible(onScreen && !document.hidden);
    const observer = new IntersectionObserver(([entry]) => {
      onScreen = !!entry?.isIntersecting;
      update();
    });
    observer.observe(visual.current!);
    document.addEventListener("visibilitychange", update);
    motion.addEventListener("change", respectMotion);
    return () => {
      observer.disconnect();
      document.removeEventListener("visibilitychange", update);
      motion.removeEventListener("change", respectMotion);
    };
  }, []);
  function select(i: number) {
    setPlaying(false);
    setStep(i);
  }
  function navigate(event: MouseEvent<HTMLDivElement>) {
    const link = (event.target as Element).closest("a");
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    menu.current?.close();
    if (link.hasAttribute("data-history")) showHistory(true);
    if (!link.hash.startsWith("#/")) {
      event.preventDefault();
      const target = document.getElementById(link.hash.slice(1));
      target?.setAttribute("tabindex", "-1");
      target?.focus({ preventScroll: true });
      target?.scrollIntoView({
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
      });
    }
  }
  return (
    <div className="edition" id="top" onClick={navigate}>
      <header>
        <a href="#top" className="siglogo">
          <Mark />
          threadturn
        </a>
        <nav aria-label="Page sections">
          <a href="#compare">The case</a>
          <a href="#workspaces">Workspaces</a>
          <a href="#questions">FAQ</a>
        </nav>
        <div className="right">
          <a href="#/investigate" className="pill green">
            Sign in <Arrow direction="out" />
          </a>

          <button
            className="toggle"
            aria-label="Open menu"
            aria-haspopup="dialog"
            onClick={() => {
              setMenuOpen(true);
              menu.current?.showModal();
            }}
          >
            <i></i>
            <i></i>
          </button>
        </div>
      </header>
      <dialog onClose={() => setMenuOpen(false)} ref={menu} id="menu" aria-label="Navigation">
        <header>
          <a href="#top" className="siglogo">
            <Mark />
            threadturn
          </a>
          <div className="right">
            <a href="#/investigate" className="pill green">
              Sign in <Arrow direction="out" />
            </a>

            <button
              className="toggle"
              aria-label="Close menu"
              onClick={() => menu.current?.close()}
            >
              <i></i>
              <i></i>
            </button>
          </div>
        </header>
        <div className="menubody">
          <div className="tiles">
            <a className="tile tile0" href="#story">
              <span>
                Trace a<br />
                payment
              </span>
              <div className="bigMoney">
                ₹948<span>.00</span>
              </div>
              <Arrow direction="out" />
            </a>
            <a className="tile tile1" href="#compare">
              <span>
                Compare
                <br />
                transfers
              </span>
              <div className="tinyReceipts">
                <i>₹948</i>
                <i>₹267</i>
              </div>
              <Arrow direction="out" />
            </a>
            <a className="tile tile2" href="#/cases">
              <span>
                Review the
                <br />
                ring queue
              </span>
              <div className="minipath">
                <Waves />
              </div>
              <Arrow direction="out" />
            </a>
            <a className="tile tile3" href="#compare" data-history="yes">
              <span>
                Check earlier
                <br />
                activity
              </span>
              <div className="clock">
                <b>17</b>
                <b>34</b>
              </div>
              <Arrow direction="out" />
            </a>
            <a className="tile tile4" href="#/pay">
              <span>
                Open the
                <br />
                wallet
              </span>
              <div className="minitable">
                15:14　　 ₹948
                <hr />
                16:36　　 ₹740
                <hr />
                16:45　　 ₹663
              </div>
              <Arrow direction="out" />
            </a>
            <a className="tile tile5" href="#/investigate">
              <span>
                Sign in to
                <br />
                your workspace
              </span>
              <div className="miniBrand">
                <Mark plain />
              </div>
              <Arrow direction="out" />
            </a>
          </div>
          <div className="links">
            <small>Inside the case</small>
            <a href="#/cases">Ring queue　↗</a>
            <a href="#compare" data-history="yes">
              Settlement history
            </a>
            <a href="#questions">Common questions</a>
            <small>Workspaces</small>
            <a href="#/pay">Payment User ↗</a>
            <a href="#/investigate">Fraud Investigator ↗</a>
            <a href="#/benchmark">Benchmark ↗</a>
          </div>
        </div>
      </dialog>

      <main className="signal">
        <div className="feature" id="story">
          <section className="stage">
            <div className="storyCopy">
              <h1>
                Follow the <em>money.</em>
              </h1>
              <p>
                Five accounts. Five transfers. What looks like a fraud ring could be a routine
                settlement. Trace the payments and decide.
              </p>
              <div className="actions">
                <a href="#compare" className="pill">
                  Explore the case
                </a>
              </div>
            </div>
            <div className="visual" ref={visual}>
              <Thread
                rows={transfers}
                step={step}
                select={select}
                running={playing && visible && !menuOpen}
                advance={() => setStep((i) => (i + 1) % transfers.length)}
              />
              <button
                id="play"
                onClick={() => setPlaying((active) => !active)}
                aria-label={playing ? "Pause transfers" : "Resume transfers"}
              >
                <svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">
                  {playing ? (
                    <path d="M5 4h5v16H5zM14 4h5v16h-5z" />
                  ) : (
                    <path d="M6 3.5 21 12 6 20.5Z" />
                  )}
                </svg>
              </button>
            </div>
          </section>
        </div>
        <section id="compare">
          <Loop step={step} choose={select} history={history} />
          <div className="evidence">
            <div className="switch" role="group" aria-label="Evidence view">
              <button aria-pressed={!history} onClick={() => showHistory(false)}>
                The loop
              </button>
              <button aria-pressed={history} onClick={() => showHistory(true)}>
                Earlier activity
              </button>
            </div>
            <div className="finding" key={Number(history)} aria-live="polite">
              {history ? (
                <>
                  <h2>
                    Same loop.
                    <br />
                    Two earlier days.
                  </h2>
                  <p>
                    All five links appeared together twice before. A scheduled settlement could
                    explain the pattern. Check the timing against invoices before escalating.
                  </p>
                </>
              ) : (
                <>
                  <h2>
                    ₹948 out.
                    <br />
                    ₹267 back.
                  </h2>
                  <p>
                    At 15:14 UTC, E714 sent ₹948. Two hours and twenty minutes later, the fifth
                    transfer brought ₹267 back to E714. Would you flag this loop?
                  </p>
                </>
              )}
            </div>
            {history ? (
              <a href="#/cases" className="pill black">
                Open ring queue <Arrow direction="out" />
              </a>
            ) : (
              <button className="pill black" onClick={() => showHistory(true)}>
                Check earlier activity <Arrow direction="right" />
              </button>
            )}
          </div>
        </section>
        <Desks />
        <section id="questions">
          <h2>
            Common
            <br /> questions.
          </h2>
          <div>
            <details>
              <summary>Is a returning payment evidence of fraud?</summary>
              <p>
                A return path gives an investigator a reason to look closer. Here, all the links
                appeared together on two earlier days. A routine settlement is a plausible
                explanation.
              </p>
            </details>
            <details>
              <summary>Why does the ledger show seven transfers?</summary>
              <p>
                Five transfers form the loop. The ledger also shows ₹1,381 arriving before the loop
                and ₹250.12 leaving afterward.
              </p>
            </details>
            <details>
              <summary>Does the demo move real money?</summary>
              <p>
                No. The wallet uses simulated balances. Its history is separate from these frozen
                case records.
              </p>
            </details>
            <details>
              <summary>Who can record a decision?</summary>
              <p>
                Only an assigned investigator can save a reason in the live workspace. Judges have
                read-only access to the case review.
              </p>
            </details>
          </div>
        </section>
      </main>
      <footer>
        <div className="footlinks">
          <a href="#/pay">Payment User</a>
          <a href="#/investigate">Fraud Investigator</a>
          <a href="#/status">Service status</a>
          <a href="#top">Back to top ↑</a>
        </div>
        <Wordmark />
      </footer>
    </div>
  );
}
