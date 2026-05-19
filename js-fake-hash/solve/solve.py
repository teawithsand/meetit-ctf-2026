#!/usr/bin/env python3

import json
import re
import sys
from pathlib import Path

import requests
from z3 import BitVec, BitVecVal, LShR, RotateLeft, Solver, sat


FLAG_RE = re.compile(r"FLAG\{[^}]+\}")
TARGET_RE = re.compile(r"!=\s*\[(\d+),(\d+),(\d+),(\d+)\]")


def parse_operation(line: str):
    line = line.strip()

    match = re.search(r'(x\d+)\s*=\s*\(\1\s*\^\s*(\d+)\)', line)
    if match:
        return match.group(1), 'xor', int(match.group(2))

    match = re.search(r'(x\d+)\s*=\s*\(\1\s*\+\s*(\d+)\)', line)
    if match:
        return match.group(1), 'add', int(match.group(2))

    match = re.search(r'(x\d+)\s*=\s*\(\1\s*\*\s*(\d+)\)', line)
    if match:
        return match.group(1), 'mul', int(match.group(2))

    match = re.search(r'(x\d+)\s*=\s*\(\(\1\s*<<\s*(\d+)\)\s*\|\s*\(\1\s*>>>\s*(\d+)\)\)', line)
    if match:
        return match.group(1), 'rotate', int(match.group(2))

    match = re.search(r'(x\d+)\s*=\s*\(\1\s*\^\s*(x\d+)\)', line)
    if match:
        return match.group(1), 'xor_var', match.group(2)

    if '& 0xFF) << 8' in line and '>>> 8) & 0xFF' in line:
        match = re.search(r'(x\d+)\s*=', line)
        if match:
            return match.group(1), 'byteswap', None

    return None


def parse_file(path: Path):
    operations = []
    with path.open('r', encoding='utf-8') as handle:
        for line in handle:
            operation = parse_operation(line)
            if operation:
                operations.append(operation)
    return operations


def operations_to_z3(operations):
    x1_input = BitVec('x1_input', 16)
    x2_input = BitVec('x2_input', 16)
    x3_input = BitVec('x3_input', 16)
    x4_input = BitVec('x4_input', 16)
    state = {
        'x1': x1_input,
        'x2': x2_input,
        'x3': x3_input,
        'x4': x4_input,
    }

    for var_name, operation, value in operations:
        current = state[var_name]
        if operation == 'xor':
            state[var_name] = current ^ BitVecVal(value, 16)
        elif operation == 'add':
            state[var_name] = current + BitVecVal(value, 16)
        elif operation == 'mul':
            state[var_name] = current * BitVecVal(value, 16)
        elif operation == 'rotate':
            state[var_name] = RotateLeft(current, value)
        elif operation == 'byteswap':
            state[var_name] = ((current & BitVecVal(0x00FF, 16)) << 8) | (LShR(current, 8) & BitVecVal(0x00FF, 16))
        elif operation == 'xor_var':
            state[var_name] = current ^ state[value]

    return (x1_input, x2_input, x3_input, x4_input), state


def discover_target_hash(base_url: str):
    response = requests.post(
        f"{base_url}/verify",
        json={'input0': 0, 'input1': 0, 'input2': 0, 'input3': 0},
        timeout=10,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get('success'):
        raise AssertionError('unexpected success while probing target hash')

    message = payload.get('message', '')
    match = TARGET_RE.search(message)
    assert match, 'target hash not found in response'
    return [int(match.group(index)) for index in range(1, 5)]


def solve_hash(operations, target_hash):
    inputs, state = operations_to_z3(operations)
    solver = Solver()
    solver.add(state['x1'] == target_hash[0])
    solver.add(state['x2'] == target_hash[1])
    solver.add(state['x3'] == target_hash[2])
    solver.add(state['x4'] == target_hash[3])

    if solver.check() != sat:
        raise AssertionError('solver could not recover a valid preimage')

    model = solver.model()
    return {
        'input0': model.eval(inputs[0], model_completion=True).as_long(),
        'input1': model.eval(inputs[1], model_completion=True).as_long(),
        'input2': model.eval(inputs[2], model_completion=True).as_long(),
        'input3': model.eval(inputs[3], model_completion=True).as_long(),
    }


def submit_solution(base_url: str, solution):
    response = requests.post(f"{base_url}/verify", json=solution, timeout=10)
    response.raise_for_status()
    payload = response.json()
    assert payload.get('success'), payload.get('message', 'submission failed')
    flag = payload.get('flag', '').strip()
    assert FLAG_RE.fullmatch(flag), 'invalid flag format'
    return flag


def main() -> int:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('config.json')
    with config_path.open('r', encoding='utf-8') as handle:
        base_url = json.load(handle)['base_url']

    fakehash_path = Path(__file__).resolve().parent.parent / 'src' / 'fakehash.js'

    try:
        operations = parse_file(fakehash_path)
        assert operations, 'no parser-supported operations found'
        target_hash = discover_target_hash(base_url)
        solution = solve_hash(operations, target_hash)
        flag = submit_solution(base_url, solution)
    except (requests.RequestException, ValueError, AssertionError) as exc:
        print(exc, file=sys.stderr)
        return 1

    print(flag)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
