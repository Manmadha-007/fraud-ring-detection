import { mkdirSync, readFileSync, writeFileSync, copyFileSync } from "node:fs";

const origin = process.env.RING_API_ORIGIN;
if (
  !origin ||
  origin.trim() !== origin ||
  !/^https:\/\/[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.onrender\.com$/.test(origin)
) {
  throw new Error("RING_API_ORIGIN must be one HTTPS Render origin without a trailing slash");
}
const source = "ring_review/web";
const target = process.argv.includes("--test") ? "test-results/web" : "web-dist";
const html = readFileSync(source + "/index.html", "utf8");
const policy = "default-src 'none'; script-src 'self'; style-src 'self'; connect-src " + origin;
const config =
  '<meta http-equiv="Content-Security-Policy" content="' +
  policy +
  '" />\n    <meta name="ring-api" content="' +
  origin +
  '" />';
mkdirSync(target + "/assets", { recursive: true });
for (const asset of ["tokens.css", "workspace.css", "status.js"]) {
  copyFileSync(source + "/" + asset, target + "/assets/" + asset);
}
writeFileSync(target + "/index.html", html.replace("<head>", "<head>\n    " + config));
