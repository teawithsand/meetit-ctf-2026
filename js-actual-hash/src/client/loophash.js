const ROUND_CONSTANTS = [
  '84a8f3df475a96177a2775a9ecea1987',
  'c47723795b1f1987af045599a9f6832c',
  '4b1dd11a620027156d593435efe9cc15',
  'b356bc44df8eda354cbab9495b7f7fed',
  'cab38ad006574da7be4a65c22f4369d0',
  'bbbf6f84a8c177fc0eaf0320acd50aba',
  '4a3919914579fa6997651ae36e08e8c7',
  '305f7a53682674ee63bace5b10239819',
  'dc29e5eaa8dc590a4fae52b1c43947ee',
  '80c34057d286dc09e09cef039b0c1a11',
  '61b5a16208d37425506448d48a20f5f9',
  'd364806f212800fecaf41a64fdf5e615',
  'd7c0e58d9c5463821cd9e7fc9cd31f2e',
  '137bde936389e52a775a8109242219d0',
  'baf2e7c66d16882bb374bd3d4aed2735',
  'b72039ea6115e88a304d9922b3aea62c',
  '3ebc1031884b61411058df390d34def4',
  '0ee9eeedc1a1209e2c1821ba08ce7437',
  'c53613121d1793e4b11fb5c59dbf8505',
  'ae90205066d7f698833f845b7334d944',
  'f74d4e7e7f0e0d265f563bc4143d13cc',
  '90f5681c71b4e7d3fd423ae90712ddaf',
  '841abfc52cb7826bda58982ab10cfecd',
  'e3c95799644d47b09247706f82617e46',
  'c72776a83bdffa00366eaa8f1c355bec',
  '6979d182d9f098b1ff56649ad05a936e',
  'd52d2b1a5832a1dca1669497cae2be68',
  '20669c61c9443e3c962b5fe5c173fdad',
  '86ce5b37f7fdd56bc0e29c01fe529fd7',
  '445400cc9199fd43ebc20dd8ac6d2c78',
  'd2762225fe140156605cd886a1bd65e9',
  'dc8a7a7d5ee287253f240f826f4ae324',
  'a39670411cc5116953e388a99ec7776b',
  'e4347da154917b96f27bd0b9093b67bd',
  '4ba908e37abdb6e0f6466a6aa94a6908',
  '9e486088544df72521a02f51c5c4b600',
  '7529411e6c03275da994596b249a5b64',
  '240d7adda9e450cb79ca63fb7e258ff4',
  '72490e22e819dd007a8019de61f9372b',
  '5f19df23d2f8870f80a811bf9d786e25',
  'ed44ba11f61750b440d6693fc5fb280d',
  '5500230d2b35f468ebd732784eed899d',
  '8bfb08fa32a2b93dfcf15b361375688d',
  '3bf5b30cd1862308e3187a415822764e',
  '744e43ce31060f11ac4fad84d6b0952b',
  '99d1d121473c7067af9ec59c049bc626',
  'ed6ae5f10e2d4a9bf3ddaa883f3f31ce',
  '9dfb3ff02428ab50823a09bd467a571c',
  '364c44f9db012cd131ff4079dad065f6',
  '5346bac9881e861f776e95d8e03595b2',
  '7bb2c4ed14069e45bb65cfd0c7b2a795',
  '0e57bc7dee855f7c8cc065588b56f315',
  '0c29e6d2085bb1e1e3c743c03426d8b6',
  '43250e31dd589d7ad681e5e5807d6518',
  '444e835f7ca4a793d1e00d117d379436',
  'f43d45a102858bd772f91f5a9ea54773',
  '71630d5999e70c72f0abdeb06282ca21',
  '22e7456ea92016fd47efe453c151f79a',
  '9e1eed7ba207b4c0b9475e96775e3611',
  '6682cd74614ccb1d42b58ce441d41769',
  '9eab3749accea70422c358a434604d9e',
  '2b24f65b8f2be9951beac50f71dd9bbb',
  'bb49f2458fe719e3231c9ce43604fa80',
  '373c41fb5589d15cd8c278d1ee0e2402'
];

function hexToBytes(hex) {
  if (typeof hex !== 'string' || hex.length % 2 !== 0 || /[^0-9a-f]/i.test(hex)) {
    throw new Error('hex input must contain an even number of hexadecimal characters');
  }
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

function applyRounds(state, block) {
  let current = Uint8Array.from(state);
  for (const roundConstant of roundConstantBytes) {
    for (let index = 0; index < 16; index += 1) {
      current[index] ^= block[index] ^ roundConstant[index];
    }
    current = substitute(current);
    current = rotateState(current);
  }
  return current;
}

function padMessage(message) {
  const out = Array.from(message);
  const originalLengthBits = BigInt(message.length * 8);
  out.push(0x80);
  while ((out.length + 8) % 16 !== 0) {
    out.push(0x00);
  }
  for (let shift = 56n; shift >= 0n; shift -= 8n) {
    out.push(Number((originalLengthBits >> shift) & 0xFFn));
  }
  return Uint8Array.from(out);
}

function hashBytes(messageBytes) {
  const padded = padMessage(messageBytes);
  let state = new Uint8Array(16);
  for (let offset = 0; offset < padded.length; offset += 16) {
    state = applyRounds(state, padded.slice(offset, offset + 16));
  }
  return state;
}

function hashHex(messageHex) {
  const normalized = messageHex.trim().toLowerCase();
  if (typeof normalized !== 'string' || normalized.length !== 32 || /[^0-9a-f]/i.test(normalized)) {
    throw new Error('message must decode to exactly 16 bytes');
  }

  const message = new Uint8Array(16);
  for (let index = 0; index < 16; index += 1) {
    message[index] = parseInt(normalized.slice(index * 2, index * 2 + 2), 16);
  }

  const padded = new Uint8Array(32);
  padded.set(message, 0);
  padded[16] = 0x80;
  padded[31] = 0x80;

  const roundConstantBytes = new Array(64);
  for (let roundIndex = 0; roundIndex < 64; roundIndex += 1) {
    const encoded = ROUND_CONSTANTS[roundIndex];
    const bytes = new Uint8Array(16);
    for (let index = 0; index < 16; index += 1) {
      bytes[index] = parseInt(encoded.slice(index * 2, index * 2 + 2), 16);
    }
    roundConstantBytes[roundIndex] = bytes;
  }

  let state = new Uint8Array(16);
  for (let offset = 0; offset < 32; offset += 16) {
    const block = padded.slice(offset, offset + 16);
    let current = Uint8Array.from(state);
    for (let roundIndex = 0; roundIndex < 64; roundIndex += 1) {
      const roundConstant = roundConstantBytes[roundIndex];
      for (let index = 0; index < 16; index += 1) {
        current[index] ^= block[index] ^ roundConstant[index];
      }

      const substituted = new Uint8Array(16);
      for (let index = 0; index < 16; index += 1) {
        let product = 0;
        let multiplicand = current[index] & 0xFF;
        let multiplier = 7;
        for (let inner = 0; inner < 8; inner += 1) {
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
        substituted[index] = product ^ 0x5A;
      }

      const rotated = new Uint8Array(16);
      for (let index = 0; index < 16; index += 1) {
        rotated[index] = substituted[(index + 2) % 16];
      }
      current = rotated;
    }
    state = current;
  }

  let output = '';
  for (let index = 0; index < 16; index += 1) {
    output += state[index].toString(16).padStart(2, '0');
  }
  return output;
}

if (typeof window !== 'undefined') {
  window.loopHashHex = hashHex;
  window.loopHashInfo = {
    blockSize: 16,
    roundConstants: ROUND_CONSTANTS.slice()
  };
}

if (typeof module !== 'undefined') {
  module.exports = {
    ROUND_CONSTANTS,
    hashHex
  };
}