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
      <svg
        viewBox="0 0 24 24"
        width="17"
        height="17"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M10 4H4V20H10M9 12H21M16 7L21 12L16 17" />
      </svg>
    </button>
  );
}
