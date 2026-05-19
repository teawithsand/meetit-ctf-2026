#!/usr/bin/env python3

import argparse
import random
from pathlib import Path


MASK = 0xFFFF
DEFAULT_ROUNDS = 20
DEFAULT_OPS = 256
DEFAULT_SEED = 0xB0A7C7F


def generate_random_bijection(rng: random.Random, num_ops: int):
    operations = []
    for _ in range(num_ops):
        op_type = rng.choice(['xor', 'rotate_left', 'add', 'multiply', 'swap_bytes'])

        if op_type == 'xor':
            operations.append((op_type, rng.randint(0, MASK)))
        elif op_type == 'rotate_left':
            operations.append((op_type, rng.randint(1, 15)))
        elif op_type == 'add':
            operations.append((op_type, rng.randint(1, MASK)))
        elif op_type == 'multiply':
            operations.append((op_type, rng.randrange(1, MASK + 1, 2)))
        else:
            operations.append((op_type, 0))
    return operations


def emit_ops(lines, variable: str, operations):
    for op_type, constant in operations:
        if op_type == 'xor':
            lines.append(f"  {variable} = ({variable} ^ {constant}) & 0xFFFF;")
        elif op_type == 'rotate_left':
            lines.append(f"  {variable} = (({variable} << {constant}) | ({variable} >>> {16 - constant})) & 0xFFFF;")
        elif op_type == 'add':
            lines.append(f"  {variable} = ({variable} + {constant}) & 0xFFFF;")
        elif op_type == 'multiply':
            lines.append(f"  {variable} = ({variable} * {constant}) & 0xFFFF;")
        else:
            lines.append(f"  {variable} = ((({variable} & 0xFF) << 8) | (({variable} >>> 8) & 0xFF)) & 0xFFFF;")


def operations_list_to_js(rounds):
    lines = ["function hash(x1, x2, x3, x4) {"]

    for lane_rounds in rounds:
        emit_ops(lines, 'x1', lane_rounds[0])
        emit_ops(lines, 'x2', lane_rounds[1])
        emit_ops(lines, 'x3', lane_rounds[2])
        emit_ops(lines, 'x4', lane_rounds[3])
        lines.append("  x1 = (x1 ^ x2) & 0xFFFF;")
        lines.append("  x2 = (x2 ^ x3) & 0xFFFF;")
        lines.append("  x3 = (x3 ^ x4) & 0xFFFF;")
        lines.append("  x1 = (x1 ^ x4) & 0xFFFF;")
        lines.append("")

    lines.append("  return [x1 & 0xFFFF, x2 & 0xFFFF, x3 & 0xFFFF, x4 & 0xFFFF];")
    lines.append("}")
    lines.append("")
    lines.append("module.exports = { hash };")
    lines.append("")
    return "\n".join(lines)


def build_rounds(rng: random.Random, num_rounds: int, num_ops: int):
    rounds = []
    for _ in range(num_rounds):
        rounds.append(tuple(generate_random_bijection(rng, num_ops) for _ in range(4)))
    return rounds


def main():
    parser = argparse.ArgumentParser(description='Generate the large fake hash JS implementation locally.')
    parser.add_argument('--seed', type=lambda value: int(value, 0), default=DEFAULT_SEED)
    parser.add_argument('--rounds', type=int, default=DEFAULT_ROUNDS)
    parser.add_argument('--ops', type=int, default=DEFAULT_OPS)
    parser.add_argument(
        '--output',
        type=Path,
        default=Path(__file__).resolve().parent.parent / 'src' / 'fakehash.js',
    )
    args = parser.parse_args()

    rng = random.Random(args.seed)
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(operations_list_to_js(build_rounds(rng, args.rounds, args.ops)), encoding='utf-8')

    total_operation_lines = args.rounds * args.ops * 4 + args.rounds * 4
    print(f'Wrote {output} with seed={args.seed}, rounds={args.rounds}, ops={args.ops}, operation_lines={total_operation_lines}')


if __name__ == '__main__':
    main()
