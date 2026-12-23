import { useLayoutEffect, useRef } from "react";
import { Arrow } from "./Arrow";
import { origin } from "./client";
import { Mark } from "./Mark";

export const destinations = [
  ["pay", "Payments"],
  ["investigate", "Investigation"],
  ["cases", "Ring queue"],
  ["evaluation", "Evaluation"],
  ["benchmark", "Model comparison"],
] as const;

export function WorkspaceHeader({
  route,
  role,
  logout,
}: {
  route: string;
  role?: string;
  logout: () => void;
}) {
  const nav = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    const bar = nav.current!;
    const active = bar.querySelector<HTMLElement>("[aria-current]");
    if (!active) return;
    const align = () => {
      bar.style.setProperty("--tab-x", active.offsetLeft + "px");
      bar.style.setProperty("--tab-y", active.offsetTop + "px");
      bar.style.setProperty("--tab-width", active.offsetWidth + "px");
      bar.style.setProperty("--tab-height", active.offsetHeight + "px");
    };
    align();
    const observer = new ResizeObserver(align);
    observer.observe(bar);
    bar.querySelectorAll("a").forEach((link) => observer.observe(link));
    return () => observer.disconnect();
  }, [route]);

  return (
    <header className="workHeader">
      <a href="#top" aria-label="Threadturn home" className="workBrand">
        <Mark />
        threadturn
      </a>
      <nav ref={nav} aria-label="Workspaces">
        {destinations.map(([path, label]) => (
          <a key={path} href={"#/" + path} aria-current={route === path ? "page" : undefined}>
            <span>{label}</span>
          </a>
        ))}
      </nav>
      <div className="workSession">
        <span>{role ?? "Local demo"}</span>
        <SignOut logout={logout} />
      </div>
    </header>
  );
}

export function SignOut({
  logout,
  className = "sessionExit",
}: {
  logout: () => void;
  className?: string;
}) {
  return (
    <button
      type="button"
      className={className}
      onClick={logout}
      title={!origin ? "Sign out of local demo tabs" : "Sign out of this tab"}
    >
      Sign out
      <Arrow direction="right" />
    </button>
  );
}
