// Generate an offline investigator key. Only the public configuration is read by FastAPI.
import { generateKeyPairSync, randomBytes, createHash } from "node:crypto";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const dir = process.argv[2] ?? ".local/capture";
mkdirSync(dir, { recursive: true, mode: 0o700 });
const keys = generateKeyPairSync("rsa", { modulusLength: 2048 });
const token = randomBytes(32).toString("hex");
const files = {
  "investigator.json": {
    token,
    privateKey: keys.privateKey.export({ type: "pkcs8", format: "der" }).toString("base64"),
  },
  "public.json": {
    digest: createHash("sha256").update(token).digest("hex"),
    public: keys.publicKey.export({ type: "spki", format: "der" }).toString("base64"),
  },
};
for (const [name, data] of Object.entries(files)) {
  writeFileSync(join(dir, name), JSON.stringify(data), { flag: "wx", mode: 0o600 });
}
