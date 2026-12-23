/*! Label input by Bencho (https://bencho.dev/licence), MIT. Adapted for Threadturn. */
import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { Eye, EyeOff } from "lucide-react";

/* ══ Label input ══════════════════════════════════════════
   A field whose label is its placeholder until you are in it.
   On focus the label lifts into the top edge with a small hop
   running along its letters, the outline darkens in place, and
   the top line parts under the label from its middle outward.

   ── ONE THING MOVES ─────────────────────────────────────
   It used to DRAW its outline out of the notch, both ways
   round the field — and that was the field performing, which
   is too much for a thing you focus forty times a day. Now the
   outline is always whole; focus only changes its ink and
   opens the gap. The label is the event, and the line makes
   room for it.

   The gap is two short paths across the notch, each from the
   middle to one side, retracted from the middle outward by a
   negative dash offset. */

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

const H = 52;
/* the lifted label's size, against its resting one */
const S = 0.78;
/* the stroke sits half a stroke inside the box so none of it
   is clipped by the svg's own edge */
const IN = 0.75;

export function LabelInput({
  field = "Email",
  /* the field's corner, px — at half the height it is a pill */
  corner = 13,
  newPassword = false,
  /* a showcase, not a form: on a touch screen, keep the device's
     keyboard down. Off by default — a real field wants its
     keyboard — and the bench turns it on for its feed */
  demo = false,
  suppressKeyboard = false,
}: {
  field?: "Email" | "Password";
  newPassword?: boolean;
  corner?: number;
  demo?: boolean;
  suppressKeyboard?: boolean;
} = {}) {
  const r = clamp(corner, 0, H / 2);
  const secret = field === "Password";
  const label = field;
  const id = `lbi-${useId().replace(/:/g, "")}`;

  const [focus, setFocus] = useState(false);
  const [error, setError] = useState("");
  const [quiet] = useState(
    () =>
      demo &&
      suppressKeyboard &&
      typeof window !== "undefined" &&
      window.matchMedia("(pointer: coarse)").matches,
  );
  const [value, setValue] = useState("");
  const [show, setShow] = useState(false);
  const [flip, setFlip] = useState(0);

  /* the notch is the label's own width, so it is measured */
  const lab = useRef<HTMLLabelElement | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const [W, setWidth] = useState(280);
  const [lw, setLw] = useState(40);
  useLayoutEffect(() => {
    const frame = box.current!,
      text = lab.current!;
    const measure = () => {
      setWidth(frame.getBoundingClientRect().width);
      setLw(text.offsetWidth);
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(frame);
    observer.observe(text);
    return () => observer.disconnect();
  }, [label]);

  /* a different kind of field starts empty — an email left in
     a password box would be shown in the clear */
  useEffect(() => {
    setValue("");
    setShow(false);
  }, [field]);

  const up = focus || value.length > 0;

  /* ── where the label sits, and the gap it leaves ─────────
     Never inside the corner's curve: the notch has to open on
     the straight part of the top edge, so a rounder field
     starts its label further in. */
  const lx = Math.max(14, r + 4);
  const x0 = Math.max(r * 0.6, lx - 5);
  const x1 = lx + lw * S + 5;
  const a = r - IN;
  const R = W - IN;
  const B = H - IN;
  const mid = W / 2;
  /* the gap, as two halves from its middle to each side */
  const nm = (x0 + x1) / 2;
  const gapL = `M${nm},${IN} L${x0},${IN}`;
  const gapR = `M${nm},${IN} L${x1},${IN}`;
  /* right: from the notch, clockwise, to the bottom middle */
  const right =
    r > 0
      ? `M${x1},${IN} L${W - r},${IN} A${a},${a} 0 0 1 ${R},${r} L${R},${H - r} A${a},${a} 0 0 1 ${W - r},${B} L${mid},${B}`
      : `M${x1},${IN} L${R},${IN} L${R},${B} L${mid},${B}`;
  /* left: from the notch, the other way round, to the same point */
  const left =
    r > 0
      ? `M${x0},${IN} L${r},${IN} A${a},${a} 0 0 0 ${IN},${r} L${IN},${H - r} A${a},${a} 0 0 0 ${r},${B} L${mid},${B}`
      : `M${x0},${IN} L${IN},${IN} L${IN},${B} L${mid},${B}`;

  const reveal = () => {
    setShow((s) => !s);
    setFlip((f) => f + 1);
  };

  return (
    <div className="lbi" data-up={up} data-focus={focus} data-filled={value.length > 0}>
      <div
        ref={box}
        className="lbi-box"
        style={
          { width: "100%", height: H, borderRadius: r, "--lbi-x": `${lx}px` } as React.CSSProperties
        }
      >
        <svg className="lbi-ring" width={W} height={H} viewBox={`0 0 ${W} ${H}`} aria-hidden="true">
          <path d={right} />
          <path d={left} />
          <path className="lbi-gap" d={gapL} pathLength={1} />
          <path className="lbi-gap" d={gapR} pathLength={1} />
        </svg>

        <label className="lbi-label" htmlFor={id} ref={lab}>
          {[...label].map((ch, i) => (
            <span key={i} style={{ "--i": i } as React.CSSProperties}>
              {ch}
            </span>
          ))}
        </label>

        <input
          id={id}
          className="lbi-field"
          data-flip={flip ? flip % 2 : undefined}
          /* ── no autofill, when it is only being shown ───────
             An email or password box is an invitation: the browser
             drops its saved addresses under it, a password manager
             pins its badge in it, the phone offers a contact. On
             the bench it is a preview, not a form, so it is a plain
             text field — a hidden password masked by the font
             rather than by the type — named so Safari takes it for
             a search, and marked off for the managers that read
             their own attribute. A real use keeps the real types. */
          /* The local demo keeps native input types but omits names from FormData. */
          type={secret ? (show ? "text" : "password") : "email"}
          name={demo ? undefined : secret ? "password" : "email"}
          aria-label={label}
          required
          pattern={demo ? (secret ? String.raw`.*\S.*` : String.raw`.+@[^@]+\.[^@.]+`) : undefined}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `${id}-error` : undefined}
          onInvalid={
            demo
              ? (event) => {
                  event.preventDefault();
                  setError(
                    secret
                      ? "Enter a password that isn't just spaces."
                      : "Enter a valid email, such as demo@example.test.",
                  );
                  const field = event.currentTarget;
                  if (field.form?.querySelector(":invalid") === field) field.focus();
                }
              : undefined
          }
          data-1p-ignore={demo || undefined}
          data-lpignore={demo ? "true" : undefined}
          data-bwignore={demo || undefined}
          data-form-type={demo ? "other" : undefined}
          autoCorrect="off"
          autoCapitalize="off"
          value={value}
          onChange={(e) => {
            setValue(e.target.value);
            if (e.target.validity.valid) setError("");
          }}
          onFocus={() => setFocus(true)}
          onBlur={() => setFocus(false)}
          autoComplete={
            demo ? "off" : !secret ? "username" : newPassword ? "new-password" : "current-password"
          }
          spellCheck={false}
          /* ── no keyboard, when it is only being shown ─────
             In a feed you are scrolling on a phone, a tap that
             lands on the field threw the keyboard up over the
             page. inputMode "none" keeps everything the block is
             about — the focus, the label lifting, the gap
             opening — and only tells the device not to raise its
             keyboard. A mouse and a hardware keyboard are
             untouched, and so is any real use of this field. */
          inputMode={quiet ? "none" : undefined}
          style={{ paddingRight: secret ? 48 : lx }}
        />

        {secret && (
          <button
            className="lbi-eye"
            type="button"
            title={show ? "Hide password" : "Show password"}
            aria-controls={id}
            /* keep focus in the field: the eye is a toggle on
               what you are typing, not somewhere to go */
            onPointerDown={(e) => e.preventDefault()}
            onClick={reveal}
            aria-label={show ? "Hide password" : "Show password"}
          >
            {show ? (
              <EyeOff size={19} strokeWidth={1.8} aria-hidden="true" />
            ) : (
              <Eye size={19} strokeWidth={1.8} aria-hidden="true" />
            )}
          </button>
        )}
      </div>
      {error && (
        <span className="lbi-error" id={`${id}-error`} role="alert">
          {error}
        </span>
      )}
    </div>
  );
}
