import { mkdirSync, readFileSync, writeFileSync, copyFileSync } from "node:fs";

const preview = process.env.VERCEL_ENV === "preview";
const origin = preview ? null : process.env.RING_API_ORIGIN;
if (
  !preview &&
  (!origin ||
    origin.trim() !== origin ||
    !/^https:\/\/[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.onrender\.com$/.test(origin))
) {
  throw new Error("RING_API_ORIGIN must be one HTTPS Render origin without a trailing slash");
}
const source = "ring_review/web";
const target = process.argv.includes("--test")
  ? preview
    ? "test-results/preview"
    : "test-results/web"
  : "web-dist";
const html = readFileSync(source + "/index.html", "utf8");
const policy =
  "default-src 'none'; script-src 'self'; font-src 'self'; style-src 'self'; connect-src " +
  (origin ?? "'none'");
const auth = preview ? "" : process.env.SUPABASE_URL || "";
const key = preview ? "" : process.env.SUPABASE_PUBLISHABLE_KEY || "";
if (
  (auth || key) &&
  (!/^https:\/\/[a-z0-9]+\.supabase\.co$/.test(auth) ||
    !/^sb_publishable_[a-zA-Z0-9_-]+$/.test(key))
)
  throw Error("Invalid public Auth configuration");
const sockets = origin ? " " + origin.replace("https://", "wss://") : "";
const config =
  '<meta http-equiv="Content-Security-Policy" content="' +
  policy +
  sockets +
  (auth ? " " + auth : "") +
  '" />\n    ' +
  (auth
    ? '<meta name="ring-auth" content="' + auth + '"/><meta name="ring-key" content="' + key + '"/>'
    : "") +
  (preview
    ? '<meta name="ring-preview" content="offline" />'
    : '<meta name="ring-api" content="' + origin + '" />');
mkdirSync(target + "/assets", { recursive: true });
for (const asset of [
  "bricolage-OFL.txt",
  "bricolage.ttf",
  "figtree-OFL.txt",
  "figtree.ttf",
  "fraudshield.js",
  "fraudshield.css",
  "tokens.css",
  "workspace.css",
  "ibmplexmono-OFL.txt",
  "ibmplexmono.ttf",
  "status.js",
]) {
  copyFileSync(source + "/" + asset, target + "/assets/" + asset);
}
writeFileSync(target + "/index.html", html.replace("<head>", "<head>\n    " + config));
