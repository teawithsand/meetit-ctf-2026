export const VM2_OPS = {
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

export function executeVm2(vmPackage, password) {
  const input = new TextEncoder().encode(password);
  if (input.length !== vmPackage.passwordLength) {
    return {
      ok: false,
      message: "Password rejected.",
      flag: ""
    };
  }

  const regs = new Uint8Array(4);
  const derived = new Uint8Array(vmPackage.passwordLength);
  const program = vmPackage.program;

  for (let pc = 0; pc < program.length; ) {
    const opcode = program[pc++];

    if (opcode === VM2_OPS.LOAD_INPUT) {
      const reg = program[pc++];
      const index = program[pc++];
      regs[reg] = input[index];
      continue;
    }

    if (opcode === VM2_OPS.XOR_CONST) {
      const reg = program[pc++];
      regs[reg] = regs[reg] ^ program[pc++];
      continue;
    }

    if (opcode === VM2_OPS.ADD_CONST) {
      const reg = program[pc++];
      regs[reg] = (regs[reg] + program[pc++]) & 0xff;
      continue;
    }

    if (opcode === VM2_OPS.ROL) {
      const reg = program[pc++];
      regs[reg] = rol8(regs[reg], program[pc++]);
      continue;
    }

    if (opcode === VM2_OPS.STORE_DERIVED) {
      const index = program[pc++];
      const reg = program[pc++];
      derived[index] = regs[reg];
      continue;
    }

    if (opcode === VM2_OPS.ASSERT_EQ_CONST) {
      const reg = program[pc++];
      const expected = program[pc++];
      if (regs[reg] !== expected) {
        return {
          ok: false,
          message: "Password rejected.",
          flag: ""
        };
      }
      continue;
    }

    if (opcode === VM2_OPS.HALT) {
      break;
    }

    throw new Error(`unexpected vm2 opcode ${opcode}`);
  }

  const decoded = vmPackage.encryptedFlag.map((value, index) => value ^ (derived[index % derived.length] ^ ((index * 13 + 91) & 0xff)));

  return {
    ok: true,
    message: "Archive successfully restored.",
    flag: new TextDecoder().decode(new Uint8Array(decoded))
  };
}
