import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, "..");
const buildDir = path.join(rootDir, "build");
const publicDir = path.join(rootDir, "public");

const VM1_OPS = {
  SET_KEY: 1,
  EMIT: 2,
  ADD_KEY: 3,
  HALT: 255
};

const packagePath = path.join(buildDir, "vm2-package.json");
const payload = fs.readFileSync(packagePath, "utf8");
const payloadBytes = Array.from(Buffer.from(payload, "utf8"));

let key = 0x5a;
const stage1 = [VM1_OPS.SET_KEY, key];

for (let index = 0; index < payloadBytes.length; index += 1) {
  stage1.push(VM1_OPS.EMIT, payloadBytes[index] ^ key);
  key = (key + ((index * 17 + 33) & 0xff)) & 0xff;
  stage1.push(VM1_OPS.ADD_KEY, (index * 17 + 33) & 0xff);
}

stage1.push(VM1_OPS.HALT);

fs.mkdirSync(publicDir, { recursive: true });
fs.writeFileSync(path.join(publicDir, "vault.stage1"), Buffer.from(stage1));
