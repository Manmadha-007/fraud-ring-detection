import { createClient } from "@supabase/supabase-js";
import { useEffect, useState, type ReactNode } from "react";
import { origin, signIn, api } from "./client";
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
export function Account({ children }: { children: ReactNode }) {
  const [user, set] = useState(""),
    [message, show] = useState(""),
    [busy, wait] = useState(false),
    [reset, recover] = useState(new URLSearchParams(location.search).has("recovery"));
  useEffect(() => {
    if (!client) return;
    let disposed = false,
      revision = 0;
    function expire() {
      revision++;
      signIn("");
      set("");
      show("Session unavailable. Sign in again.");
    }
    window.addEventListener("ring-expired", expire);
    const { data } = client.auth.onAuthStateChange((kind, s) => {
      if (kind === "TOKEN_REFRESHED") window.dispatchEvent(new Event("ring-refresh"));
      const rev = ++revision;
      if (!s) {
        set("");
        signIn("");
        return;
      }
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
  if (!origin) return <>{children}</>;
  if (!client)
    return (
      <main className="shell">
        <h1>Hosted sign-in unavailable</h1>
        <p>Auth configuration is missing. Contact the demo operator.</p>
      </main>
    );
  if (user && !reset)
    return (
      <>
        <div className="accountBar">
          Synthetic workspace · {user.split(" · ")[1]}{" "}
          <button
            onClick={async () => {
              set("");
              signIn("");
              const { error } = await client.auth.signOut({ scope: "local" });
              if (error) show("Could not confirm logout. Close this tab.");
            }}
          >
            Sign out of this tab
          </button>
        </div>
        <div key={user}>{children}</div>
      </>
    );
  return (
    <main className="shell login">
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
        <small>◈ FraudShield / Synthetic data only</small>
        <h1>{user && reset ? "Update password" : "Sign in"}</h1>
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
        <button disabled={busy}>{user && reset ? "Save password" : "Sign in"}</button>
        {!reset && (
          <button id="recover" formNoValidate disabled={busy}>
            Send recovery link
          </button>
        )}
        <p role="status">{message}</p>
        <p>Use an approved demo account. Investigator access is assigned separately.</p>
      </form>
    </main>
  );
}
