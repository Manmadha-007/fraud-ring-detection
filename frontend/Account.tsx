import { LabelInput } from "./LabelInput";
import { Arrow } from "./Arrow";
import { createPortal } from "react-dom";
import { Landing } from "./Threadturn";
import { destinations, WorkspaceHeader, SignOut } from "./WorkspaceHeader";
import { Globe } from "./Globe";
import { Mark } from "./Mark";
import "./signin.css";
import { createClient } from "@supabase/supabase-js";
import { useEffect, useState, type ReactNode } from "react";
import { origin, signIn, api, endLocalDemo, unlock } from "./client";
const meta = (key: string) =>
  document.querySelector<HTMLMetaElement>('meta[name="ring-' + key + '"]')?.content;
const url = meta("auth"),
  key = meta("key");
// The SDK also uses storageKey for cross-tab broadcasts. Give each page its
// own channel while keeping the persisted keys stable across reloads in this tab.
function tabStorage(project: string) {
  const channel = "ring-" + crypto.randomUUID();
  const prefix = "ring-" + new URL(project).hostname;
  const localKey = (name: string) => name.replace(channel, prefix);
  return {
    storageKey: channel,
    storage: {
      getItem: (name: string) => sessionStorage.getItem(localKey(name)),
      setItem: (name: string, value: string) => sessionStorage.setItem(localKey(name), value),
      removeItem: (name: string) => sessionStorage.removeItem(localKey(name)),
    },
  };
}
const client =
  origin && url && key
    ? createClient(url, key, {
        auth: {
          ...tabStorage(url),
          persistSession: true,
          autoRefreshToken: true,
          detectSessionInUrl: true,
          flowType: "pkce",
        },
      })
    : null;
const juryKey = "threadturn.jury";
const juryName = "guest · Jury demo";
const demoState = "threadturn.local-demo";
export function Account({ children, route }: { children: ReactNode; route: string }) {
  const localSignIn = !origin && route === "signin";
  const [juryOpen, setJuryOpen] = useState(false);
  function openDemo(target: string) {
    setJuryOpen(false);
    localStorage.setItem(demoState, "active");
    setDemo("active");
    show("");
    if (target !== route) location.replace("#/" + target);
  }
  const [demo, setDemo] = useState(() => (origin ? null : localStorage.getItem(demoState)));
  useEffect(() => {
    if (origin) return;
    if (children && !demo) {
      localStorage.setItem(demoState, "active");
      setDemo("active");
    }
    function sync(event: StorageEvent) {
      if (event.key !== demoState || event.newValue !== "out") return;
      unlock("");
      setDemo("out");
    }
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, [demo, children]);

  const [user, set] = useState(""),
    [message, show] = useState(""),
    [busy, wait] = useState(false),
    [reset, recover] = useState(new URLSearchParams(location.search).has("recovery"));
  useEffect(() => {
    if (!client) return;
    let disposed = false,
      revision = 0;
    if (location.search.includes("recovery=")) sessionStorage.removeItem(juryKey);
    function expire() {
      revision++;
      sessionStorage.removeItem(juryKey);
      signIn("");
      set("");
      show("Session unavailable. Sign in again.");
    }
    window.addEventListener("ring-expired", expire);
    const { data } = client.auth.onAuthStateChange((kind, s) => {
      if (kind === "TOKEN_REFRESHED") window.dispatchEvent(new Event("ring-refresh"));
      const rev = ++revision;
      if (!s) {
        const token = sessionStorage.getItem(juryKey);
        if (token && kind === "INITIAL_SESSION") {
          signIn(token);
          set(juryName);
          return;
        }
        sessionStorage.removeItem(juryKey);
        set("");
        signIn("");
        return;
      }
      sessionStorage.removeItem(juryKey);
      if (kind === "PASSWORD_RECOVERY") recover(true);
      signIn(s.access_token);
      void api<{ role: string }>("session")
        .then((r) => {
          if (!disposed && revision === rev) {
            set(s.user.id + " · " + r.role);
            show("");
          }
        })
        .catch(() => {
          if (!disposed && revision === rev) expire();
        });
    });
    return () => {
      disposed = true;
      data.subscription.unsubscribe();
      window.removeEventListener("ring-expired", expire);
    };
  }, []);
  const signedIn = origin ? !!user && !reset : demo !== "out";
  useEffect(() => {
    if (!children && !localSignIn) return;
    const title =
      signedIn && !localSignIn
        ? destinations.find(([path]) => path === route)?.[1]
        : user && reset
          ? "Update password"
          : "Sign in";
    document.title = (title || "Workspace") + " · Threadturn";
  }, [route, signedIn, user, reset, children]);

  async function enterJury(target: string) {
    if (!origin) return openDemo(target);
    wait(true);
    show("Opening your jury workspace…");
    try {
      const { token } = await api<{ token: string }>("jury", {});
      if (!token?.startsWith("jury_")) throw new Error();
      sessionStorage.setItem(juryKey, token);
      signIn(token);
      setJuryOpen(false);
      location.hash = "/" + target;
      set(juryName);
      show("");
    } catch {
      show("Could not open a jury workspace. Please try again in a moment.");
    } finally {
      wait(false);
    }
  }

  async function logout() {
    if (!origin) {
      setDemo("out");
      localStorage.setItem(demoState, "out");
      if (!children) location.hash = "/investigate";
      wait(true);
      show("");
      try {
        await endLocalDemo();
      } catch {
        show("The local workspace closed, but the server could not confirm sign-out.");
      } finally {
        wait(false);
      }
      return;
    }
    if (!client) return;
    if (user === juryName) {
      sessionStorage.removeItem(juryKey);
      const closing = api("jury/logout", {});
      signIn("");
      set("");
      wait(true);
      try {
        await closing;
      } catch {
        show("Signed out here. The temporary workspace expires within an hour.");
      } finally {
        wait(false);
      }
      return;
    }
    set("");
    signIn("");
    recover(false);
    show("");
    if (location.search.includes("recovery=")) {
      history.replaceState(null, "", "/#/investigate");
      window.dispatchEvent(new HashChangeEvent("hashchange"));
    }
    try {
      const { error } = await client.auth.signOut({ scope: "local" });
      if (error) throw error;
    } catch {
      show("Could not confirm sign-out. Close this tab.");
      if (!children) location.hash = "/investigate";
    }
  }
  const active = origin ? !!user : demo === "active";
  if (route === "status") {
    return active
      ? createPortal(<SignOut logout={logout} />, document.getElementById("statusSession")!)
      : null;
  }
  if (!children && !localSignIn) return <Landing logout={active ? logout : undefined} />;

  if (!origin && signedIn && !localSignIn)
    return (
      <div className="workArea">
        <WorkspaceHeader route={route} logout={logout} />
        {children}
      </div>
    );
  if (origin && !client)
    return (
      <main className="shell">
        <h1>Hosted sign-in unavailable</h1>
        <p>Auth configuration is missing. Contact the demo operator.</p>
      </main>
    );
  if (user && !reset)
    return (
      <div className="workArea" key={user}>
        <WorkspaceHeader route={route} role={user.split(" · ")[1]} logout={logout} />
        {children}
      </div>
    );
  const slides = (credentials: ReactNode) => (
    <>
      {" "}
      <div className="accessSlides" data-jury={juryOpen}>
        <div className="credentialSlide" inert={juryOpen} aria-hidden={juryOpen}>
          {credentials}{" "}
        </div>
        <div className="juryOptions" id="jury-options" inert={!juryOpen} aria-hidden={!juryOpen}>
          <h1>Jury demo</h1>
          <p className="accessIntro">
            {origin ? "Choose a private workspace for one hour." : "Choose a workspace to explore."}
          </p>
          <div role="group" aria-label="Choose a jury workspace">
            {destinations
              .filter(([path]) => ["pay", "investigate", "evaluation"].includes(path))
              .map(([path, label]) => (
                <button key={path} type="button" disabled={busy} onClick={() => enterJury(path)}>
                  {label} <Arrow direction="out" />
                </button>
              ))}
          </div>
        </div>
      </div>
      <div className="accessDivider">
        <button
          type="button"
          className="juryShortcut"
          disabled={busy}
          aria-expanded={juryOpen}
          aria-controls="jury-options"
          onClick={() => setJuryOpen(!juryOpen)}
        >
          <span aria-hidden={juryOpen}>
            Continue as jury <Arrow direction="right" />
          </span>
          <span aria-hidden={!juryOpen}>
            <Arrow direction="back" /> Back to sign in
          </span>
        </button>
      </div>
    </>
  );
  const brand = (
    <a className="accessBrand" href="/#top" aria-label="Threadturn home">
      <Mark />
      threadturn
    </a>
  );
  return (
    <main className="accessPage">
      <Globe />
      <div className="accessPanel">
        {user && <SignOut logout={logout} />}
        {!origin ? (
          <form
            onSubmit={(event) => {
              event.preventDefault();
              openDemo(localSignIn ? "investigate" : route);
            }}
          >
            {brand}
            {localSignIn ? (
              slides(
                <>
                  <h1>Sign in</h1>
                  <p className="accessIntro">
                    Use a sample email and password, or continue as jury without signing in.
                  </p>
                  <LabelInput field="Email" demo />
                  <LabelInput field="Password" demo />
                  <button className="accessSubmit" disabled={busy}>
                    Sign in
                  </button>
                </>,
              )
            ) : (
              <>
                {" "}
                <h1>Signed out</h1>
                <p className="accessIntro">
                  This local demo uses simulated accounts. No password is required.
                </p>
                <button className="accessSubmit" disabled={busy}>
                  Continue local demo <Arrow direction="out" />
                </button>
              </>
            )}{" "}
            <p role="status">{message}</p>
          </form>
        ) : (
          client && (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                const input = new FormData(e.currentTarget),
                  email = String(input.get("email")).trim(),
                  password = String(input.get("password"));
                const action = (e.nativeEvent as SubmitEvent).submitter?.id;
                wait(true);
                show("");
                try {
                  if (action === "recover") {
                    const { error } = await client.auth.resetPasswordForEmail(email, {
                      redirectTo: location.origin + "/?recovery=1",
                    });
                    if (error) throw error;
                    show("Check your email if recovery is available for this account.");
                  } else if (user && reset) {
                    const { error } = await client.auth.updateUser({ password });
                    if (error) throw error;
                    history.replaceState(null, "", "/#/investigate");
                    recover(false);
                  } else {
                    const { error } = await client.auth.signInWithPassword({ email, password });
                    if (error) throw error;
                  }
                } catch {
                  show("Unable to complete this request. Check your account or try again later.");
                } finally {
                  wait(false);
                }
              }}
            >
              {brand}
              {!reset ? (
                slides(
                  <>
                    <h1>Sign in</h1>
                    <p className="accessIntro">Use your account or continue as jury.</p>
                    <LabelInput field="Email" />
                    <LabelInput field="Password" />
                    <button className="accessSubmit" disabled={busy}>
                      {busy ? "Please wait…" : "Sign in"}
                    </button>
                    <button id="recover" formNoValidate disabled={busy}>
                      Send recovery link <Arrow direction="right" />
                    </button>
                  </>,
                )
              ) : (
                <>
                  {" "}
                  <h1>{user && reset ? "Update password" : "Sign in"}</h1>
                  <p className="accessIntro">
                    {user && reset
                      ? "Choose a new password for your account."
                      : "Explore synthetic payments without a password."}
                  </p>
                  {!(user && reset) && (
                    <label>
                      Email
                      <input required name="email" type="email" autoComplete="username" />
                    </label>
                  )}
                  <label>
                    Password
                    <input
                      type="password"
                      name="password"
                      required
                      autoComplete={reset ? "new-password" : "current-password"}
                    />
                  </label>
                  <button className="accessSubmit" disabled={busy}>
                    {busy ? "Please wait…" : user && reset ? "Save password" : "Sign in"}
                    <Arrow direction="out" />
                  </button>
                </>
              )}{" "}
              <p role="status">{message}</p>{" "}
              {!reset && !juryOpen && (
                <details className="accessHelp">
                  <summary>Need an account?</summary>
                  <p>
                    Public sign-up is closed. Ask the person who shared this demo for an account. If
                    you already have one, enter your email above and select “Send recovery link”.
                  </p>
                </details>
              )}
            </form>
          )
        )}
        <p className="accessNote">
          {origin
            ? "Synthetic data only · Jury changes are temporary."
            : "Synthetic data only · Local demo"}
        </p>
      </div>
    </main>
  );
}
