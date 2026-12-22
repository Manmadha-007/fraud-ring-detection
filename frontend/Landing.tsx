import { useEffect, useRef, useState, type MouseEvent } from "react";
import "./landing.css";
// Five settled transfers in the World 038 teaching example.
const transfers = [
  {
    from: "E714",
    to: "A62A",
    time: "15:14",
    amount: "₹948",
    lines: ["₹948 leaves", "account E714."],
  },
  {
    from: "A62A",
    to: "56AA",
    time: "16:36",
    amount: "₹740",
    lines: ["A62A sends ₹740", "on to 56AA."],
  },
  { from: "56AA", to: "5D42", time: "16:45", amount: "₹663", lines: ["₹663 moves", "to 5D42."] },
  {
    from: "5D42",
    to: "9E32",
    time: "16:56",
    amount: "₹406.19",
    lines: ["9E32 receives", "₹406.19."],
  },
  {
    from: "9E32",
    to: "E714",
    time: "17:34",
    amount: "₹267",
    lines: ["₹948 went out.", "₹267 came back."],
  },
];
const arrows = {
  out: "M5 19L19 5M5 5H19V19",
  right: "M3 12H21M13 4L21 12L13 20",
  back: "M4 8H13A6 6 0 0 1 13 20H9 M9 3L4 8L9 13",
  down: "M12 3V21M4 13L12 21L20 13",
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
export function Landing() {
  useEffect(() => {
    const previous = document.title;
    document.title = "Threadturn · Payment investigations";
    return () => {
      document.title = previous;
    };
  }, []);
  const menu = useRef<HTMLDialogElement>(null);
  const [step, setStep] = useState(4);
  const [playing, setPlaying] = useState(false);
  const current = transfers[step]!;
  function select(i: number) {
    setPlaying(false);
    setStep(i);
  }
  function toggle() {
    if (step === 4) setStep(0);
    setPlaying(!playing);
  }
  useEffect(() => {
    if (!playing) return;
    const stop = () => setPlaying(false);
    const timer = setTimeout(() => {
      setStep(step + 1);
      if (step === 3) stop();
    }, 2000);
    document.addEventListener("visibilitychange", stop);
    return () => {
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", stop);
    };
  }, [playing, step]);
  function navigate(event: MouseEvent<HTMLDivElement>) {
    const link = (event.target as Element).closest("a");
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    menu.current?.close();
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
        <div className="right">
          <a href="#/cases" className="pill green">
            Explore case <Arrow direction="out" />
          </a>
          <a className="pill black" href="#/investigate">
            Sign in
          </a>
          <button
            className="toggle"
            aria-label="Open menu"
            aria-haspopup="dialog"
            onClick={() => {
              setPlaying(false);
              menu.current?.showModal();
            }}
          >
            <i></i>
            <i></i>
          </button>
        </div>
      </header>
      <dialog ref={menu} id="menu" aria-label="Navigation">
        <header>
          <a href="#top" className="siglogo">
            <Mark />
            threadturn
          </a>
          <div className="right">
            <a href="#/cases" className="pill green">
              Explore case <Arrow direction="out" />
            </a>
            <a className="pill black" href="#/investigate">
              Sign in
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
                Open the
                <br />
                return path
              </span>
              <div className="minipath">
                <Waves />
              </div>
              <Arrow direction="out" />
            </a>
            <a className="tile tile3" href="#history">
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
            <a className="tile tile4" href="#/cases">
              <span>
                Read the
                <br />
                ledger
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
            <a href="#/cases">World 038　↗</a>
            <a href="#history">Settlement history</a>
            <a href="#questions">Common questions</a>
            <small>Workspaces</small>
            <a href="#/pay">Payment User ↗</a>
            <a href="#/investigate">Fraud Investigator ↗</a>
            <a href="#/benchmark">Benchmark ↗</a>
          </div>
        </div>
      </dialog>
      <main className="signal">
        <div className="title">
          <h1>Where did the money go?</h1>
          <span className="status">Synthetic replay · World 038</span>
        </div>
        <div className="feature" id="story">
          <section className="stage" data-playing={playing}>
            <h2 aria-live="polite">
              <span key={step}>
                {current.lines[0]}
                <br />
                {current.lines[1]}
              </span>
            </h2>
            <span className="counter">0{step + 1} / 05</span>
            <Waves />
            <div className="bills" aria-hidden="true">
              <div className="slip back" hidden={step === 0}>
                <div className="topline">
                  <Mark plain />
                  <span>
                    Outgoing <Arrow direction="out" />
                  </span>
                </div>
                <div className="money">₹948</div>
                <div className="pairing">
                  <span>E714</span>
                  <Arrow direction="right" />
                  <span>A62A</span>
                </div>
                <div className="stub">
                  <span>15:14 UTC</span>
                  <b>Settled</b>
                </div>
                <div className="bars"></div>
              </div>
              <div key={step} className="slip front flash" data-long={current.amount.length > 5}>
                <div className="topline">
                  <Mark plain />
                  <span>
                    {step === 4 ? "Return" : step === 0 ? "Outgoing" : "Transfer"}{" "}
                    {step === 4 && <Arrow direction="back" />}
                  </span>
                </div>
                <div className="money">{current.amount}</div>
                <div className="pairing">
                  <span>{current.from}</span>
                  <Arrow direction="right" />
                  <span>{current.to}</span>
                </div>
                <div className="stub">
                  <span>{current.time} UTC</span>
                  <b>Settled</b>
                </div>
                <div className="bars"></div>
              </div>
            </div>
            <div className="controls">
              <button
                id="play"
                className={playing ? "playing" : ""}
                onClick={toggle}
                aria-label={playing ? "Pause transfer sequence" : "Play transfer sequence"}
              >
                <span className="playicon"></span>{" "}
                <span id="playtxt">{playing ? "Pause" : step === 4 ? "Replay" : "Play"}</span>
              </button>
              <div className="track" data-step={step}>
                <i></i>
              </div>
              <button id="next" onClick={() => select((step + 1) % 5)} aria-label="Next transfer">
                <Arrow direction="right" />
              </button>
            </div>
          </section>
          <section className="rail">
            <div>
              <h2>Follow the loop</h2>
              <p>Choose a transfer to see how five accounts connect.</p>
            </div>
            <div className="stepset">
              {transfers.map((row, i) => (
                <button
                  className="step"
                  key={row.time}
                  aria-pressed={step === i}
                  onClick={() => {
                    select(i);
                    if (matchMedia("(max-width:720px)").matches) {
                      document.querySelector(".edition .stage")?.scrollIntoView({
                        block: "center",
                        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
                          ? "instant"
                          : "smooth",
                      });
                    }
                  }}
                >
                  <span className="count">{i + 1}</span>
                  <span>
                    {row.from} → {row.to}
                    <small>{row.time} UTC</small>
                  </span>
                  <b>{row.amount}</b>
                </button>
              ))}
            </div>
            <a href="#/cases" className="pill black">
              Open ring queue <Arrow direction="out" />
            </a>
          </section>
        </div>
        <section id="compare">
          <div className="lead">
            <h2>
              One path.
              <br />
              Two explanations.
            </h2>
            <p>A loop can look suspicious. Earlier payments tell another part of the story.</p>
          </div>
          <div className="examples">
            <a href="#/cases">
              <div>
                <div className="tinyReceipts">
                  <i>₹948</i>
                  <i>₹267</i>
                </div>
              </div>
              Five linked transfers <Arrow direction="out" />
            </a>
            <a href="#history">
              <div>
                <div className="clock">
                  <b>17</b>
                  <b>34</b>
                </div>
              </div>
              Two earlier days <Arrow direction="down" />
            </a>
            <a href="#/cases">
              <div>
                <div className="minitable">
                  15:14　　 ₹948
                  <hr />
                  16:36　　 ₹740
                  <hr />
                  16:45　　 ₹663
                </div>
              </div>
              Seven ledger entries <Arrow direction="out" />
            </a>
          </div>
        </section>
        <section id="history">
          <h2>The same links showed up together on two earlier days.</h2>
          <p>
            Could this be a scheduled settlement? Check the transfer times and request invoices
            before escalating.
          </p>
          <a href="#/cases" className="pill black">
            Open ring queue <Arrow direction="out" />
          </a>
        </section>
        <section id="questions">
          <h2>Common questions</h2>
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
              No. The wallet uses simulated balances. Its history is separate from these frozen case
              records.
            </p>
          </details>
          <details>
            <summary>Who can record a decision?</summary>
            <p>
              Only an assigned investigator can save a reason in the live workspace. Judges have
              read-only access to the case review.
            </p>
          </details>
        </section>
        <section className="more">
          <h2>Choose a workspace</h2>
          <div className="tiles">
            <a className="tile tile0" href="#/pay">
              <span>
                Send a<br />
                payment
              </span>
              <div className="bigMoney">
                ₹948<span>.00</span>
              </div>
              <Arrow direction="out" />
            </a>
            <a className="tile tile2" href="#/investigate">
              <span>
                Investigate
                <br />
                payments
              </span>
              <div className="minipath">
                <Waves />
              </div>
              <Arrow direction="out" />
            </a>
            <a className="tile tile4" href="#/cases">
              <span>
                Review the
                <br />
                ring queue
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
          </div>
        </section>
      </main>
      <footer>
        <a href="#top" className="siglogo">
          <Mark />
          threadturn
        </a>
        <div>
          FraudShield · Payment investigations
          <br />
          Synthetic data only
        </div>
        <div>
          <a href="#/pay">Payment User</a>
          <br />
          <a href="#/investigate">Fraud Investigator</a>
          <br />
          <a href="#/status">Service status</a>
        </div>
      </footer>
    </div>
  );
}
