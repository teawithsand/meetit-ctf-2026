export const VM1_OPS = {
  SET_KEY: 1,
  EMIT: 2,
  ADD_KEY: 3,
  HALT: 255
};

export function decodeStage1(buffer) {
  const bytes = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer);
  const decoded = [];
  let key = 0;

  for (let pc = 0; pc < bytes.length; ) {
    const opcode = bytes[pc++];

    if (opcode === VM1_OPS.SET_KEY) {
      key = bytes[pc++];
      continue;
    }

    if (opcode === VM1_OPS.EMIT) {
      decoded.push(bytes[pc++] ^ key);
      continue;
    }

    if (opcode === VM1_OPS.ADD_KEY) {
      key = (key + bytes[pc++]) & 0xff;
      continue;
    }

    if (opcode === VM1_OPS.HALT) {
      break;
    }

    throw new Error(`unexpected vm1 opcode ${opcode}`);
  }

  const payload = new TextDecoder().decode(new Uint8Array(decoded));
  return JSON.parse(payload);
}
