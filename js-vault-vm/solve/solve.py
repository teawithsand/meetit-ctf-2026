#!/usr/bin/env python3

import json
import re
import sys
from pathlib import Path

import requests


FLAG_RE = re.compile(r"FLAG\{[^}]+\}")
META_RE = re.compile(r'<meta\s+name="vault-stage"\s+content="([^"]+)"', re.IGNORECASE)

VM1_SET_KEY = 1
VM1_EMIT = 2
VM1_ADD_KEY = 3
VM1_HALT = 255

VM2_LOAD_INPUT = 1
VM2_XOR_CONST = 2
VM2_ADD_CONST = 3
VM2_ROL = 4
VM2_STORE_DERIVED = 5
VM2_ASSERT_EQ_CONST = 6
VM2_HALT = 255


def load_config() -> dict:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
    with config_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def rol8(value: int, amount: int) -> int:
    amount &= 7
    return ((value << amount) | (value >> (8 - amount))) & 0xFF


def ror8(value: int, amount: int) -> int:
    amount &= 7
    return ((value >> amount) | (value << (8 - amount))) & 0xFF


def fetch_stage_url(base_url: str) -> str:
    response = requests.get(base_url, timeout=10)
    response.raise_for_status()
    match = META_RE.search(response.text)
    if not match:
        raise AssertionError("stage metadata not found in landing page")
    stage_path = match.group(1)
    return f"{base_url.rstrip('/')}{stage_path}"


def decode_vm1(blob: bytes) -> dict:
    pc = 0
    key = 0
    decoded = bytearray()

    while pc < len(blob):
        opcode = blob[pc]
        pc += 1

        if opcode == VM1_SET_KEY:
            key = blob[pc]
            pc += 1
        elif opcode == VM1_EMIT:
            decoded.append(blob[pc] ^ key)
            pc += 1
        elif opcode == VM1_ADD_KEY:
            key = (key + blob[pc]) & 0xFF
            pc += 1
        elif opcode == VM1_HALT:
            break
        else:
            raise AssertionError(f"unexpected vm1 opcode {opcode}")

    return json.loads(decoded.decode("utf-8"))


def recover_password(vm2_package: dict) -> str:
    program = vm2_package["program"]
    password = [0] * vm2_package["passwordLength"]
    pc = 0
    current_index = None
    current_xor = None
    current_add = None
    current_rot = None

    while pc < len(program):
        opcode = program[pc]
        pc += 1

        if opcode == VM2_LOAD_INPUT:
            _reg = program[pc]
            current_index = program[pc + 1]
            pc += 2
        elif opcode == VM2_XOR_CONST:
            _reg = program[pc]
            current_xor = program[pc + 1]
            pc += 2
        elif opcode == VM2_ADD_CONST:
            _reg = program[pc]
            current_add = program[pc + 1]
            pc += 2
        elif opcode == VM2_ROL:
            _reg = program[pc]
            current_rot = program[pc + 1]
            pc += 2
        elif opcode == VM2_STORE_DERIVED:
            pc += 2
        elif opcode == VM2_ASSERT_EQ_CONST:
            _reg = program[pc]
            target = program[pc + 1]
            pc += 2
            if None in (current_index, current_xor, current_add, current_rot):
                raise AssertionError("incomplete vm2 transform state")
            original = ((ror8(target, current_rot) - current_add) & 0xFF) ^ current_xor
            password[current_index] = original
        elif opcode == VM2_HALT:
            break
        else:
            raise AssertionError(f"unexpected vm2 opcode {opcode}")

    candidate = bytes(password).decode("utf-8")
    return candidate


def execute_vm2(vm2_package: dict, password: str) -> tuple[bool, str]:
    input_bytes = password.encode("utf-8")
    if len(input_bytes) != vm2_package["passwordLength"]:
        return False, ""

    regs = [0, 0, 0, 0]
    derived = [0] * vm2_package["passwordLength"]
    program = vm2_package["program"]
    encrypted_flag = vm2_package["encryptedFlag"]
    pc = 0

    while pc < len(program):
        opcode = program[pc]
        pc += 1

        if opcode == VM2_LOAD_INPUT:
            reg = program[pc]
            index = program[pc + 1]
            pc += 2
            regs[reg] = input_bytes[index]
        elif opcode == VM2_XOR_CONST:
            reg = program[pc]
            immediate = program[pc + 1]
            pc += 2
            regs[reg] = regs[reg] ^ immediate
        elif opcode == VM2_ADD_CONST:
            reg = program[pc]
            immediate = program[pc + 1]
            pc += 2
            regs[reg] = (regs[reg] + immediate) & 0xFF
        elif opcode == VM2_ROL:
            reg = program[pc]
            amount = program[pc + 1]
            pc += 2
            regs[reg] = rol8(regs[reg], amount)
        elif opcode == VM2_STORE_DERIVED:
            index = program[pc]
            reg = program[pc + 1]
            pc += 2
            derived[index] = regs[reg]
        elif opcode == VM2_ASSERT_EQ_CONST:
            reg = program[pc]
            expected = program[pc + 1]
            pc += 2
            if regs[reg] != expected:
                return False, ""
        elif opcode == VM2_HALT:
            break
        else:
            raise AssertionError(f"unexpected vm2 opcode {opcode}")

    decoded = bytearray()
    for index, value in enumerate(encrypted_flag):
        key_byte = derived[index % len(derived)] ^ ((index * 13 + 91) & 0xFF)
        decoded.append(value ^ key_byte)

    return True, decoded.decode("utf-8")


def main() -> int:
    config = load_config()
    try:
        stage_url = fetch_stage_url(config["base_url"])
        stage_response = requests.get(stage_url, timeout=10)
        stage_response.raise_for_status()

        vm2_package = decode_vm1(stage_response.content)
        password = recover_password(vm2_package)
        is_valid, flag = execute_vm2(vm2_package, password)
        assert is_valid, "recovered password did not validate"
        assert FLAG_RE.fullmatch(flag), "flag decode failed"
    except (requests.RequestException, UnicodeDecodeError, AssertionError, KeyError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1

    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
