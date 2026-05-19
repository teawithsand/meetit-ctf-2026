import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, "..");
const buildDir = path.join(rootDir, "build");

const VM2_OPS = {
  LOAD_INPUT: 1,
  XOR_CONST: 2,
  ADD_CONST: 3,
  ROL: 4,
  STORE_DERIVED: 5,
  ASSERT_EQ_CONST: 6,
  HALT: 255
};

function rol8(value, amount) {
  const shift = amount & 7;
  return ((value << shift) | (value >>> (8 - shift))) & 0xff;
}

const flag = process.env.FLAG || "FLAG{v1rtu4l_v4ult_v4ngu4rd_0f_th3_0bs1d14n_4rch1v3}";
const password = process.env.PASSWORD || "R7m$2Qa!x9Lp#4Vn@8Ks%1Dh&5TwZc3J";
const passwordBytes = Array.from(Buffer.from(password, "utf8"));
const flagBytes = Array.from(Buffer.from(flag, "utf8"));

const program = [];
const derived = [];

for (let index = 0; index < passwordBytes.length; index += 1) {
  const xorValue = (0x41 + index * 29) & 0xff;
  const addValue = (0x17 + index * 31) & 0xff;
  const rotateValue = (index % 7) + 1;
  const targetValue = rol8(((passwordBytes[index] ^ xorValue) + addValue) & 0xff, rotateValue);

  derived.push(targetValue);

  program.push(VM2_OPS.LOAD_INPUT, 0, index);
  program.push(VM2_OPS.XOR_CONST, 0, xorValue);
  program.push(VM2_OPS.ADD_CONST, 0, addValue);
  program.push(VM2_OPS.ROL, 0, rotateValue);
  program.push(VM2_OPS.STORE_DERIVED, index, 0);
  program.push(VM2_OPS.ASSERT_EQ_CONST, 0, targetValue);
}

program.push(VM2_OPS.HALT);

const encryptedFlag = flagBytes.map((value, index) => value ^ (derived[index % derived.length] ^ ((index * 13 + 91) & 0xff)));

const vmPackage = {
  version: 1,
  passwordLength: passwordBytes.length,
  program,
  encryptedFlag
};

fs.mkdirSync(buildDir, { recursive: true });
fs.writeFileSync(path.join(buildDir, "vm2-package.json"), JSON.stringify(vmPackage));
