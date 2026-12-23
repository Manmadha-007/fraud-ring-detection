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
  return (
    <header className="workHeader">
      <a href="#top" aria-label="Threadturn home" className="workBrand">
        <Mark />
        threadturn
      </a>
      <nav aria-label="Workspaces">
        {destinations.map(([path, label]) => (
          <a key={path} href={"#/" + path} aria-current={route === path ? "page" : undefined}>
            {label}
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
