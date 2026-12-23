import { useEffect, useRef, useState } from "react";
import { api, type Client, type Attempt } from "./client";
import "./capture.css";

const size = 192;
const rsa = { name: "RSA-OAEP", hash: "SHA-256" };
const bytes = (text: string) => Uint8Array.from(atob(text), (ch) => ch.charCodeAt(0));
function encode(buffer: ArrayBuffer) {
  const data = new Uint8Array(buffer);
  let result = "";
  for (let i = 0; i < data.length; i += 8192)
    result += String.fromCharCode(...data.subarray(i, i + 8192));
  return btoa(result);
}
function binding(item: Attempt) {
  return new TextEncoder().encode(
    JSON.stringify([
      item.id,
      item.payment.sender,
      item.payment.receiver,
      item.payment.amount_paise,
    ]),
  );
}
type Envelope = { iv: string; wrapped: string; image: string };
async function seal(canvas: HTMLCanvasElement, item: Attempt, publicKey: string) {
  const publicPart = await crypto.subtle.importKey("spki", bytes(publicKey), rsa, false, [
    "wrapKey",
  ]);
  const key = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, true, ["encrypt"]);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const pixels = canvas.getContext("2d")!.getImageData(0, 0, size, size);
  try {
    const image = await crypto.subtle.encrypt(
      { name: "AES-GCM", iv, additionalData: binding(item) },
      key,
      pixels.data,
    );
    return {
      consent: true,
      iv: encode(iv.buffer),
      image: encode(image),
      wrapped: encode(await crypto.subtle.wrapKey("raw", key, publicPart, rsa)),
    };
  } finally {
    pixels.data.fill(0);
  }
}

export function CaptureSheet({
  item,
  client,
  amount,
  recipient,
  close,
  approve,
}: {
  item: Attempt;
  client: Client;
  amount: string;
  recipient: string;
  close: () => void;
  approve: () => void;
}) {
  const [consent, agree] = useState(false);
  const [stage, step] = useState<"intro" | "opening" | "live" | "review" | "sending" | "confirm">(
    "intro",
  );
  const [error, fail] = useState("");
  const video = useRef<HTMLVideoElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const generation = useRef(0);
  const panel = useRef<HTMLDivElement>(null);
  const submitted = item.verification?.capture_status === "submitted";
  const busy = client.busy || stage === "sending";
  const config = client.state.capture_public;
  const unavailable = !config
    ? "Camera verification is not configured on this server."
    : item.verification
      ? "A photo has already been handled for this payment."
      : !client.state.capture_eligible?.includes(item.id)
        ? "Open this payment in the browser where you sent it. For a payment from an earlier server session, start a new payment."
        : !window.isSecureContext
          ? "Open FraudShield over HTTPS or localhost to use your camera."
          : !navigator.mediaDevices?.getUserMedia
            ? "Open FraudShield in a browser with camera support."
            : "";
  const canPhoto = !unavailable;
  function stop() {
    generation.current++;
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
    if (video.current) video.current.srcObject = null;
  }
  function clear() {
    stop();
    canvas.current?.getContext("2d")?.clearRect(0, 0, size, size);
  }
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    panel.current?.focus();
    const hide = () => {
      if (document.hidden) {
        clear();
        step("intro");
        agree(false);
      }
    };
    document.addEventListener("visibilitychange", hide);
    return () => {
      document.removeEventListener("visibilitychange", hide);
      clear();
      previous?.focus();
    };
  }, []);
  async function open() {
    if (!consent || !canPhoto) return;
    clear();
    fail("");
    step("opening");
    const id = generation.current;
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "user" }, width: { ideal: 640 }, height: { ideal: 480 } },
        audio: false,
      });
      if (id !== generation.current) {
        media.getTracks().forEach((t) => t.stop());
        return;
      }
      stream.current = media;
      media.getVideoTracks()[0]!.onended = () => {
        if (id === generation.current) {
          clear();
          step("intro");
          fail("Camera stopped. Reconnect or continue without a photo.");
        }
      };
      video.current!.srcObject = media;
      await video.current!.play();
      if (id === generation.current) step("live");
    } catch (e) {
      if (id !== generation.current) return;
      clear();
      step("intro");
      fail(
        e instanceof DOMException && e.name === "NotAllowedError"
          ? "Camera permission denied. Continue without a photo or allow camera access and retry."
          : "Camera unavailable. Reconnect it or continue without a photo.",
      );
    }
  }
  function take() {
    const v = video.current!;
    const side = Math.min(v.videoWidth, v.videoHeight);
    const track = stream.current?.getVideoTracks()[0];
    if (
      !track ||
      track.readyState !== "live" ||
      track.muted ||
      v.paused ||
      v.readyState < HTMLMediaElement.HAVE_CURRENT_DATA ||
      !side
    ) {
      fail("Waiting for a live camera frame. Check the camera and try again.");
      return;
    }
    canvas
      .current!.getContext("2d")!
      .drawImage(
        v,
        (v.videoWidth - side) / 2,
        (v.videoHeight - side) / 2,
        side,
        side,
        0,
        0,
        size,
        size,
      );
    stop();
    step("review");
    fail("");
  }
  async function submit() {
    if (!config || !consent || stage !== "review") return;
    step("sending");
    fail("");
    const id = generation.current;
    try {
      const body = await seal(canvas.current!, item, config);
      if (id !== generation.current) return;
      await api("captures?key=" + encodeURIComponent(item.id), body, client.state.active);
      clear();
      step("confirm");
    } catch {
      if (id === generation.current) {
        step("review");
        fail(
          "Upload could not be confirmed. Retry or continue without a photo. No payment was approved.",
        );
      }
    }
  }
  async function cancel() {
    if (busy) return;
    clear();
    if (submitted || stage === "confirm") {
      if (!(await client.run("captures/" + item.id + "/remove", {}))) {
        fail("Could not confirm removal. Retry or wait for automatic deletion.");
        return;
      }
    }
    close();
  }
  const confirmed = submitted || stage === "confirm";
  useEffect(() => {
    if (confirmed) clear();
  }, [confirmed]);
  return (
    <div className="photoShade">
      <div
        className="photoSheet"
        role="dialog"
        aria-modal="true"
        aria-label="Verify payment"
        ref={panel}
        tabIndex={-1}
        onKeyDown={(e) => {
          if (e.key === "Escape") void cancel();
          if (e.key === "Tab") {
            const focus = panel.current!.querySelectorAll<HTMLElement>(
              "button:enabled,input:enabled",
            );
            const first = focus[0],
              last = focus[focus.length - 1];
            if (!first) {
              e.preventDefault();
              return;
            }
            if (
              e.shiftKey &&
              (document.activeElement === first || document.activeElement === panel.current)
            ) {
              e.preventDefault();
              last?.focus();
            } else if (!e.shiftKey && document.activeElement === last) {
              e.preventDefault();
              first.focus();
            }
          }
        }}
      >
        <h3>Verify payment</h3>
        <strong>{amount}</strong>
        <p>To {recipient}</p>
        {confirmed ? (
          <p>
            Photo submitted for review. This does not verify identity or approve the payment.
            Confirm only if you recognize it.
          </p>
        ) : (
          <>
            {stage === "intro" && (
              <>
                <p>Confirm only if you recognize this simulated payment.</p>
                {canPhoto ? (
                  <>
                    <p>
                      Your device’s camera will open for a live photo. You can review it before
                      sharing. Only authorized investigators with the demo key can view it for
                      payment review. It is deleted when the demo resets or stops, or after 15
                      minutes, whichever comes first. No face matching.
                    </p>
                    <label>
                      <input
                        type="checkbox"
                        checked={consent}
                        onChange={(e) => agree(e.target.checked)}
                      />
                      I consent to taking and sharing a live photo for review. Only consenting
                      adults or synthetic test images may appear.
                    </label>
                    <button className="primary" disabled={!consent || busy} onClick={open}>
                      Open camera
                    </button>
                  </>
                ) : (
                  <p>{unavailable} You can still confirm this payment without a photo.</p>
                )}
              </>
            )}
            {stage === "opening" && <p>Waiting for camera permission…</p>}
            <div className="photoFrame" hidden={stage === "intro"}>
              <video
                ref={video}
                aria-label="Live camera preview"
                muted
                playsInline
                hidden={stage !== "opening" && stage !== "live"}
              />
              <canvas
                ref={canvas}
                width={size}
                height={size}
                hidden={stage === "live" || stage === "opening"}
                aria-label="Captured photo preview"
              />
            </div>
            {stage === "live" && (
              <button className="primary" onClick={take}>
                Capture
              </button>
            )}
            {(stage === "review" || stage === "sending") && (
              <>
                <p>Review the photo before sharing. You’ll confirm the payment separately.</p>
                <div className="photoActions">
                  <button disabled={busy} onClick={open}>
                    Retake
                  </button>
                  <button className="primary" disabled={busy} onClick={submit}>
                    {busy ? "Submitting…" : "Submit photo"}
                  </button>
                </div>
              </>
            )}
          </>
        )}
        {error && <p role="status">{error}</p>}
        <button
          className={confirmed ? "primary" : undefined}
          disabled={busy}
          onClick={() => {
            clear();
            approve();
          }}
        >
          {confirmed ? "Confirm payment" : "Confirm without photo"}
        </button>
        <button className="photoCancel" disabled={busy} onClick={cancel}>
          {confirmed ? "Cancel and remove photo" : "Cancel"}
        </button>
      </div>
    </div>
  );
}

export function CaptureEvidence({ item, available }: { item: Attempt; available: boolean }) {
  const record = item.verification;
  const canvas = useRef<HTMLCanvasElement>(null);
  const [open, setOpen] = useState(false);
  const [shown, show] = useState(false);
  const [error, fail] = useState("");
  const [expired, expire] = useState(false);
  const generation = useRef(0);
  function clear() {
    generation.current++;
    canvas.current?.getContext("2d")?.clearRect(0, 0, size, size);
    setOpen(false);
    show(false);
    fail("");
  }
  const until = record?.expires_at;
  useEffect(() => {
    const hide = () => {
      if (document.hidden) clear();
    };
    document.addEventListener("visibilitychange", hide);
    const timer = until
      ? window.setTimeout(
          () => {
            clear();
            expire(true);
          },
          Math.max(0, Date.parse(until) - Date.now()),
        )
      : undefined;
    return () => {
      generation.current++;
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", hide);
    };
  }, [until, available]);
  useEffect(() => {
    if (!available) clear();
  }, [available]);
  useEffect(() => {
    if (shown) {
      const timer = window.setTimeout(clear, 30000);
      return () => window.clearTimeout(timer);
    }
  }, [shown]);
  async function unlock(file: File) {
    const id = ++generation.current;
    fail("");
    try {
      if (file.size > 8192) throw Error();
      const { privateKey, token } = JSON.parse(await file.text());
      const key = await crypto.subtle.importKey("pkcs8", bytes(privateKey), rsa, false, [
        "unwrapKey",
      ]);
      const data = await api<Envelope>("captures/" + item.id + "/view", { token });
      const raw = await crypto.subtle.unwrapKey(
        "raw",
        bytes(data.wrapped),
        key,
        rsa,
        "AES-GCM",
        false,
        ["decrypt"],
      );
      const pixels = await crypto.subtle.decrypt(
        { name: "AES-GCM", iv: bytes(data.iv), additionalData: binding(item) },
        raw,
        bytes(data.image),
      );
      const rgba = new Uint8ClampedArray(pixels);
      try {
        if (
          generation.current !== id ||
          document.hidden ||
          !until ||
          Date.parse(until) <= Date.now()
        )
          return;
        canvas.current!.getContext("2d")!.putImageData(new ImageData(rgba, size, size), 0, 0);
        show(true);
      } finally {
        rgba.fill(0);
      }
    } catch {
      if (generation.current === id)
        fail("Cannot open capture. Check the investigator key or session expiry.");
    }
  }
  return (
    <section className="photoEvidence">
      <h3>Verification Evidence</h3>
      {record ? (
        <>
          <p>
            {record.outcome.replaceAll("_", " ")} · {new Date(record.recorded_at).toLocaleString()}
          </p>
          {record.capture_status === "submitted" ? (
            available && !expired ? (
              <>
                {!open ? (
                  <button onClick={() => setOpen(true)}>View Capture</button>
                ) : (
                  <>
                    {!shown && (
                      <label>
                        Investigator key file
                        <input
                          type="file"
                          accept=".json"
                          onChange={(e) => {
                            const file = e.target.files?.[0];
                            e.target.value = "";
                            if (file) void unlock(file);
                          }}
                        />
                      </label>
                    )}
                    <canvas
                      ref={canvas}
                      hidden={!shown}
                      width={size}
                      height={size}
                      aria-label="Submitted capture"
                    />
                    <button onClick={clear}>Close capture</button>
                    {error && <p role="status">{error}</p>}
                  </>
                )}
              </>
            ) : (
              <p>Photo deleted or expired.</p>
            )
          ) : (
            <p>{record.capture_status === "removed" ? "Photo removed." : "No photo submitted."}</p>
          )}
        </>
      ) : (
        <p>Awaiting sender confirmation.</p>
      )}
    </section>
  );
}
