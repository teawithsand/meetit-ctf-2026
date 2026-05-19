#!/usr/bin/env node

const { ROUND_CONSTANTS, hashHex } = require('../src/client/loophash.js');

function hexToBytes(hex) {
  const bytes = new Uint8Array(hex.length / 2);
  for (let index = 0; index < bytes.length; index += 1) {
    bytes[index] = parseInt(hex.slice(index * 2, index * 2 + 2), 16);
  }
  return bytes;
}

function bytesToHex(bytes) {
  return Array.from(bytes, (value) => value.toString(16).padStart(2, '0')).join('');
}

function gfMul(a, b) {
  let product = 0;
  let multiplicand = a & 0xFF;
  let multiplier = b & 0xFF;
  for (let index = 0; index < 8; index += 1) {
    if (multiplier & 1) {
      product ^= multiplicand;
    }
    const carry = multiplicand & 0x80;
    multiplicand = (multiplicand << 1) & 0xFF;
    if (carry) {
      multiplicand ^= 0x1B;
    }
    multiplier >>>= 1;
  }
  return product & 0xFF;
}

function substitute(state) {
  const substituted = new Uint8Array(16);
  for (let index = 0; index < 16; index += 1) {
    substituted[index] = gfMul(state[index], 7) ^ 0x5A;
  }
  return substituted;
}

function rotateState(state) {
  const rotated = new Uint8Array(16);
  for (let index = 0; index < 16; index += 1) {
    rotated[index] = state[(index + 2) % 16];
  }
  return rotated;
}

const roundConstantBytes = ROUND_CONSTANTS.map((value) => hexToBytes(value));

function referenceHashHex(messageHex) {
  const message = hexToBytes(messageHex);
  const padded = new Uint8Array(32);
  padded.set(message, 0);
  padded[16] = 0x80;
  padded[31] = 0x80;

  let state = new Uint8Array(16);
  for (let offset = 0; offset < padded.length; offset += 16) {
    let current = Uint8Array.from(state);
    const block = padded.slice(offset, offset + 16);
    for (const roundConstant of roundConstantBytes) {
      for (let index = 0; index < 16; index += 1) {
        current[index] ^= block[index] ^ roundConstant[index];
      }
      current = substitute(current);
      current = rotateState(current);
    }
    state = current;
  }
  return bytesToHex(state);
}

const testVectors = [
  '00000000000000000000000000000000',
  'ffffffffffffffffffffffffffffffff',
  '00112233445566778899aabbccddeeff',
  'deadbeefcafebabe0123456789abcdef',
  '6c6f6f705f686173685f61646d696e21'
];

for (const input of testVectors) {
  const reference = referenceHashHex(input);
  const inlined = hashHex(input);
  if (reference !== inlined) {
    console.error(`mismatch for ${input}: ${reference} != ${inlined}`);
    process.exit(1);
  }
}

console.log('hashHex equivalence verified');