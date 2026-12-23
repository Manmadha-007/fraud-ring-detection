import { origin } from "./client";
import { Arrow } from "./Arrow";
import { SignOut } from "./WorkspaceHeader";
import { Mark } from "./Mark";
import { useMoneyRoll } from "./MoneyRoll";
import { ASCIIWake } from "./ASCIIWake";
import { Thread } from "./Thread";

import { useEffect, useRef, useState, type MouseEvent } from "react";
import "./threadturn.css";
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
    <g key={i} transform={"rotate(" + t * 150 + " 300 300)"}>
      <ellipse cx="300" cy="300" rx={161 + 61 * t} ry={222 - 61 * t} />
    </g>
  );
});
function Loop({ history }: { history: boolean }) {
  const diagram = useRef<HTMLDivElement>(null);
  const [progress, setProgress] = useState(0);
  const [target, setTarget] = useState(0);
  const [preview, setPreview] = useState<number | null>(null);
  const [selection, setSelection] = useState<number | null>(null);
  useEffect(() => {
    // The extra height after the sticky panel is the five-transfer scroll range.
    const panel = diagram.current!.parentElement!;
    const track = panel.parentElement!;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    let frame = 0;
    let lastY = window.scrollY;
    let drawFrame = 0;
    let drawn = 0;
    let destination = 0;

    // A scroll selects a whole leg. Its animation finishes even if scrolling stops.
    function drawTo(next: number) {
      if (next === destination && !motion.matches) return;
      cancelAnimationFrame(drawFrame);
      destination = next;
      setTarget(next);
      if (motion.matches || drawn === next) {
        drawn = next;
        setProgress(next);
        return;
      }
      const from = drawn;
      const start = performance.now();
      const duration = Math.min(600, 260 + Math.abs(next - from) * 120);
      function tick(now: number) {
        const t = Math.min(1, Math.max(0, (now - start) / duration));
        drawn = from + (next - from) * t * t * (3 - 2 * t);
        setProgress(drawn);
        if (t < 1) drawFrame = requestAnimationFrame(tick);
      }
      drawFrame = requestAnimationFrame(tick);
    }
    function measure() {
      frame = 0;
      const top = track.getBoundingClientRect().top;
      const start = parseFloat(getComputedStyle(panel).top) || 0;
      const distance = track.offsetHeight - panel.offsetHeight;
      const fraction = distance > 0 ? Math.min(1, Math.max(0, (start - top) / distance)) : 1;
      drawTo(Math.ceil(fraction * transfers.length));
      if (lastY !== window.scrollY) {
        setPreview(null);
        setSelection(null);
        lastY = window.scrollY;
      }
    }
    function schedule() {
      if (!frame) frame = requestAnimationFrame(measure);
    }
    const observer = new ResizeObserver(schedule);
    observer.observe(track);
    observer.observe(panel);
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    motion.addEventListener("change", schedule);
    measure();
    return () => {
      observer.disconnect();
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
      motion.removeEventListener("change", schedule);
      cancelAnimationFrame(frame);
      cancelAnimationFrame(drawFrame);
    };
  }, []);
  const manual = preview ?? selection;
  const position = manual === null ? progress : manual + 1;
  const scrollStep = Math.max(0, target - 1);
  const step = manual ?? scrollStep;
  const degrees = 360 / transfers.length;
  const transfer = transfers[step]!;
  const money = useMoneyRoll(transfer.amount);
  return (
    <div className="loop" ref={diagram} data-history={history}>
      <svg viewBox="0 0 600 600" aria-hidden="true" fill="none">
        <g className="strands" stroke="currentColor" strokeWidth="1.05" opacity="0.42">
          {thread}
        </g>
        <g className="echo" stroke="currentColor" strokeWidth="1.25" strokeDasharray="3 7">
          <circle cx="300" cy="300" r="248" />
          <circle cx="300" cy="300" r="276" />
        </g>
        <g
          className="activeArc"
          stroke="currentColor"
          strokeWidth="8"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <circle
            cx="300"
            cy="300"
            r="193"
            pathLength={transfers.length}
            transform="rotate(-90 300 300)"
            strokeDasharray={position + " " + transfers.length}
          />
          {transfers.map((row, i) => {
            const fraction = Math.min(1, Math.max(0, position - i));
            if (fraction === 0) return null;
            // Keep the arrowhead clear of the account labels as each leg closes.
            const angle = (i + Math.min(0.7, fraction)) * degrees - 90;
            return (
              <path
                key={row.from}
                opacity={Math.min(1, fraction * 4)}
                transform={"rotate(" + angle + " 300 300) translate(493 300)"}
                d="M-12 -16 L0 0 L12 -16"
              />
            );
          })}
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
          aria-pressed={i === (selection ?? scrollStep)}
          data-current={i === step}
          onClick={() => setSelection(i)}
        >
          {row.from}
        </button>
      ))}
      <div className="readout" aria-live="polite">
        <small>{transfer.time} UTC</small>
        {money}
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
export function Landing({ logout }: { logout?: () => void }) {
  const [history, showHistory] = useState(false);
  const menu = useRef<HTMLDialogElement>(null);
  const [step, setStep] = useState(0);
  const [visible, setVisible] = useState(true);
  const [menuOpen, setMenuOpen] = useState(false);
  function setMenuOrigin(toggle: HTMLButtonElement) {
    const rect = toggle.getBoundingClientRect();
    menu.current?.style.setProperty("--menu-x", rect.left + rect.width / 2 + "px");
    menu.current?.style.setProperty("--menu-y", rect.top + rect.height / 2 + "px");
  }
  useEffect(() => {
    if (!menuOpen) return;
    const toggle = menu.current?.querySelector<HTMLButtonElement>(".toggle");
    if (!toggle) return;
    const align = () => setMenuOrigin(toggle);
    window.addEventListener("resize", align);
    return () => window.removeEventListener("resize", align);
  }, [menuOpen]);
  const visual = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let onScreen = true;
    const update = () => setVisible(onScreen && !document.hidden);
    const observer = new IntersectionObserver(([entry]) => {
      onScreen = !!entry?.isIntersecting;
      update();
    });
    observer.observe(visual.current!);
    document.addEventListener("visibilitychange", update);
    return () => {
      observer.disconnect();
      document.removeEventListener("visibilitychange", update);
    };
  }, []);
  function select(i: number) {
    setStep(i);
  }
  async function closeMenu(afterClose?: () => void) {
    const dialog = menu.current;
    if (!dialog?.open || !dialog.hasAttribute("data-expanded")) return;
    dialog.removeAttribute("data-expanded");
    // Keep the modal in the top layer until its actual clip transition ends.
    // Reduced motion and browsers without a reveal have no transition to await.
    const wipe = dialog
      .getAnimations()
      .find(
        (animation) =>
          animation instanceof CSSTransition && animation.transitionProperty === "clip-path",
      );
    if (wipe) await Promise.allSettled([wipe.finished]);
    if (!dialog.isConnected || !dialog.open) return;
    dialog.close();
    afterClose?.();
  }
  function navigate(event: MouseEvent<HTMLDivElement>) {
    const link = (event.target as Element).closest("a");
    if (
      !link ||
      link.origin !== location.origin ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey ||
      event.altKey
    )
      return;
    const inMenu = menu.current?.contains(link);
    const route = link.hash.startsWith("#/");
    if (!inMenu && route) return;
    event.preventDefault();
    function follow() {
      if (!link) return;
      if (route) {
        location.hash = link.hash;
        return;
      }
      if (link.hasAttribute("data-history")) showHistory(true);
      const target = document.getElementById(link.hash.slice(1));
      target?.setAttribute("tabindex", "-1");
      target?.focus({ preventScroll: true });
      target?.scrollIntoView({
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
      });
    }
    if (inMenu) void closeMenu(follow);
    else follow();
  }
  const signInHref = origin ? "#/investigate" : "#/signin";
  const sessionAction = logout ? (
    <SignOut
      className="pill green"
      logout={() => {
        if (menu.current?.open) void closeMenu(logout);
        else logout();
      }}
    />
  ) : (
    <a href={signInHref} className="pill green">
      Sign in <Arrow direction="out" />
    </a>
  );
  return (
    <div className="edition" id="top" onClick={navigate}>
      <header aria-hidden={menuOpen || undefined}>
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
          {sessionAction}

          <button
            className="toggle"
            aria-label="Open menu"
            aria-haspopup="dialog"
            aria-controls="menu"
            aria-expanded={menuOpen}
            onClick={(event) => {
              setMenuOrigin(event.currentTarget);
              // Preserve the header alignment when scroll locking removes a classic scrollbar.
              const gap = window.innerWidth - document.documentElement.clientWidth;
              menu.current?.style.setProperty("--menu-gap", gap + "px");
              setMenuOpen(true);
              menu.current?.setAttribute("data-expanded", "");
              menu.current?.showModal();
              menu.current?.querySelector<HTMLElement>(".menubody")?.scrollTo(0, 0);
            }}
          >
            <i></i>
            <i></i>
          </button>
        </div>
      </header>
      <dialog
        onCancel={(event) => {
          event.preventDefault();
          void closeMenu();
        }}
        onClose={() => setMenuOpen(false)}
        ref={menu}
        id="menu"
        aria-label="Navigation"
      >
        <header>
          <a href="#top" className="siglogo">
            <Mark />
            threadturn
          </a>
          <div className="right">
            {sessionAction}

            <button className="toggle" aria-label="Close menu" onClick={() => void closeMenu()}>
              <span className="menuBars" aria-hidden="true">
                <i></i>
                <i></i>
              </span>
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
            <a className="tile tile5" href={logout ? "#/investigate" : signInHref}>
              <span>
                {logout ? "Open" : "Sign in to"}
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
            <a href="#/cases">
              Ring queue <Arrow direction="out" />
            </a>
            <a href="#compare" data-history="yes">
              Settlement history
            </a>
            <a href="#questions">Common questions</a>
            <small>Workspaces</small>
            <a href="#/pay">
              Payment User <Arrow direction="out" />
            </a>
            <a href="#/investigate">
              Fraud Investigator <Arrow direction="out" />
            </a>
            <a href="#/benchmark">
              Benchmark <Arrow direction="out" />
            </a>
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
                  Explore the case <Arrow direction="right" />
                </a>
              </div>
            </div>
            <div className="visual" ref={visual}>
              <Thread
                rows={transfers}
                step={step}
                select={select}
                running={visible && !menuOpen}
                advance={() => setStep((i) => (i + 1) % transfers.length)}
              />
            </div>
          </section>
        </div>
        <section id="compare">
          <div className="casePanel">
            <Loop history={history} />
            <div className="evidence">
              <div
                className="switch"
                role="group"
                aria-label="Evidence view"
                data-active={history ? "history" : "loop"}
              >
                <i className="switchThumb" aria-hidden="true" />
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
          </div>
        </section>
        <Desks />
        <section id="questions">
          <h2>
            Common
            <br /> questions.
          </h2>
          <div>
            <details name="threadturn-faq">
              <summary>Is a returning payment evidence of fraud?</summary>
              <p>
                A return path gives an investigator a reason to look closer. Here, all the links
                appeared together on two earlier days. A routine settlement is a plausible
                explanation.
              </p>
            </details>
            <details name="threadturn-faq">
              <summary>Why does the ledger show seven transfers?</summary>
              <p>
                Five transfers form the loop. The ledger also shows ₹1,381 arriving before the loop
                and ₹250.12 leaving afterward.
              </p>
            </details>
            <details name="threadturn-faq">
              <summary>Does the demo move real money?</summary>
              <p>
                No. The wallet uses simulated balances. Payments you make there won’t change the
                seven transfers in this case.
              </p>
            </details>
            <details name="threadturn-faq">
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
        <div className="footTop">
          <div className="identity">
            <a className="siglogo" href="#top">
              <Mark />
              threadturn
            </a>
            <a
              className="repository"
              href="https://github.com/Manmadha-007/fraud-ring-detection"
              target="_blank"
              rel="noopener noreferrer"
            >
              GitHub <Arrow direction="out" />
            </a>
          </div>
          <div className="footlinks">
            <div>
              <b>Workspaces</b>
              <a href="#/pay">Payment User</a>
              <a href="#/investigate">Fraud Investigator</a>
            </div>
            <div>
              <b>Navigation</b>
              <a href="#/status">Service status</a>
              <a href="#top">
                Back to top <Arrow direction="up" />
              </a>
            </div>
          </div>
        </div>
        <ASCIIWake />
      </footer>
    </div>
  );
}
