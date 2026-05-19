#!/usr/bin/env python3

import argparse
from datetime import UTC, datetime, timedelta
from pathlib import Path


BASE_TIME = datetime(2026, 4, 24, 12, 0, 0, tzinfo=UTC)
LEVELS = ["INFO", "WARN", "DEBUG", "TRACE", "ERROR"]
WORKERS = ["mux-01", "ingest-02", "writer-07", "tail-03", "flush-09", "queue-12", "audit-04", "spill-11"]
MODULES = ["collector", "replay", "index", "storage", "scheduler", "egress", "compactor", "ledger"]
REGIONS = ["fra1", "ams3", "ord1", "sin1"]
BUILDS = ["2026.04.24.1", "2026.04.24.2", "2026.04.25.0"]
PIPELINES = ["drain", "mirror", "merge", "sweep", "catchup"]
MESSAGES = [
    "replayed shard window",
    "buffer pressure recovered",
    "allocator returned partial page",
    "parser dropped malformed frame",
    "snapshot handoff completed",
    "write backlog trimmed",
    "journal cursor advanced",
    "mirror lag exceeded threshold",
    "checkpoint lease renewed",
    "compactor skipped cold run",
]
ENDPOINTS = ["/v1/ingest", "/v1/replay", "/v1/checkpoints", "/internal/drain", "/_health/ready"]
STATUSES = [200, 200, 202, 204, 429, 500]
ERROR_REASONS = ["deadline_exceeded", "partial_commit", "cursor_conflict", "checksum_mismatch", "backlog_limit"]
DATASETS = ["tenant-ledger", "snapshot-queue", "archive-tail", "checkpoint-ring", "receipt-feed"]
STACK_FRAMES = ["drain/worker.go:188", "ledger/commit.go:412", "mirror/flush.go:91", "runtime/poll.go:321", "scheduler/run.go:55"]
DEFAULT_REPLICATION_LANES = 4
DEFAULT_HEALTH_WINDOW_MINS = 15
DEFAULT_FLAG_SEGMENTS = 2
TOTAL_LINES = 12000


def split_flag(flag: str, pieces: int) -> list[str]:
    if pieces <= 1 or len(flag) <= pieces:
        return [flag]
    base = len(flag) // pieces
    remainder = len(flag) % pieces
    start = 0
    parts = []
    for index in range(pieces):
        width = base + (1 if index < remainder else 0)
        parts.append(flag[start:start + width])
        start += width
    return parts


def gate(part: int, total: int, chunk: str) -> str:
    value = part * 17 + total * 11 + len(chunk) * 13
    for char in chunk:
        value ^= ord(char)
        value = (value * 33 + 7) & 0xFF
    return f"{value:02x}"


def decoy_chunk(real_chunk: str, seq: int) -> str:
    if not real_chunk:
        return "missing"
    if len(real_chunk) == 1:
        return "x"
    if seq % 2 == 0:
        return real_chunk[1:] + real_chunk[:1]
    return real_chunk[:-1] + "x"


def disguise_chunk(chunk: str, seed: int) -> str:
    controls = ["\r", "\t", "\a", "\v", "\f", "\b"]
    pieces: list[str] = []
    for index, char in enumerate(chunk):
        pieces.append(char)
        pieces.append(controls[(seed + index) % len(controls)])
        if (seed + index) % 3 == 0:
            pieces.append("\t")
    return "".join(pieces)


def noisy_kv(left: str, right: str, seq: int) -> str:
    separators = ["=", "=\t", "=\a", "=\v", "=\f"]
    return left + separators[seq % len(separators)] + right


def wrap_hyperlink(value: str, target: str, use_c1: bool) -> str:
    if use_c1:
        return "\x9d8;;" + target + "\x9c" + value + "\x9d8;;\x9c"
    return "\x1b]8;;" + target + "\x07" + value + "\x1b]8;;\x07"


def snapshot(seq: int) -> dict[str, object]:
    ts = BASE_TIME + timedelta(milliseconds=137 * seq)
    region = REGIONS[seq % len(REGIONS)]
    module = MODULES[(seq // 2) % len(MODULES)]
    worker = WORKERS[seq % len(WORKERS)]
    build = BUILDS[(seq // 11) % len(BUILDS)]
    pipeline = PIPELINES[(seq // 5) % len(PIPELINES)]
    trace = f"{0x4D000000 + (seq * 0x1F31) % 0x0FFFFFFF:08x}"
    span = f"{0x9200000000000000 + seq * 0x1337:016x}"
    tenant = f"tenant-{10 + (seq % 27):02d}"
    pod = f"{module}-{region}-{(seq // 3) % 17:02d}"
    return {
        "timestamp": ts.isoformat().replace("+00:00", "Z"),
        "level": LEVELS[seq % len(LEVELS)],
        "worker": worker,
        "module": module,
        "region": region,
        "pipeline": pipeline,
        "trace": trace,
        "span": span,
        "tenant": tenant,
        "pod": pod,
        "build": build,
        "dataset": DATASETS[(seq // 7) % len(DATASETS)],
        "latency_ms": 12 + (seq * 17) % 1900,
        "queue_depth": 8 + (seq * 13) % 2048,
        "retry": seq % 5,
        "shard": seq % 64,
        "partition": (seq * 3) % 17,
        "sequence": seq,
        "message": MESSAGES[(seq // 3) % len(MESSAGES)],
    }


def ingress_line(s: dict[str, object]) -> str:
    endpoint = ENDPOINTS[s["sequence"] % len(ENDPOINTS)]
    status = STATUSES[s["sequence"] % len(STATUSES)]
    remote = f"10.77.{10 + (s['sequence'] % 8)}.{20 + (s['sequence'] % 30)}:{30000 + (s['sequence'] * 23) % 20000}"
    return (
        f"{s['timestamp']} level={s['level']} source={s['module']} region={s['region']} build={s['build']} "
        f"worker={s['worker']} trace={s['trace']} span={s['span']} tenant={s['tenant']} pod={s['pod']} "
        f"event=request.complete method=POST path={endpoint} status={status} latency_ms={s['latency_ms']} "
        f"bytes_in={512 + (s['sequence'] * 29) % 8192} bytes_out={2048 + (s['sequence'] * 37) % 16384} remote={remote} "
        f"ua=\"drainpipe-probe/{1 + (s['sequence'] % 4)}\" routing=\"{noisy_kv('lane', s['pipeline'], s['sequence'])}\t{noisy_kv('dataset', s['dataset'], s['sequence'] + 1)}\" msg=\"{s['message']}\""
    )


def scheduler_line(s: dict[str, object]) -> str:
    next_run = (BASE_TIME + timedelta(seconds=s["sequence"] + 90)).isoformat().replace("+00:00", "Z")
    return (
        f"{s['timestamp']} level=DEBUG source=scheduler region={s['region']} pipeline={s['pipeline']} worker={s['worker']} "
        f"trace={s['trace']} plan=backfill dataset={s['dataset']} shard={s['shard']:02d} partition={s['partition']:02d} "
        f"queue_depth={s['queue_depth']} lease_ms={2000 + (s['sequence'] * 19) % 5000} next_run={next_run} jitter_ms={(s['sequence'] * 11) % 250} "
        f"labels=\"{noisy_kv('tenant', s['tenant'], s['sequence'])}\t{noisy_kv('build', s['build'], s['sequence'] + 2)}\" msg=\"{s['message']}\""
    )


def replication_line(s: dict[str, object]) -> str:
    lag = 40 + (s["sequence"] * 41) % 900
    peers = [
        f"{s['region']}-r{1 + (s['sequence'] % DEFAULT_REPLICATION_LANES)}",
        f"{REGIONS[(s['sequence'] + 1) % len(REGIONS)]}-r{1 + ((s['sequence'] + 2) % DEFAULT_REPLICATION_LANES)}",
    ]
    return (
        f"{s['timestamp']} level=WARN source=replay region={s['region']} worker={s['worker']} trace={s['trace']} span={s['span']} "
        f"lane={s['pipeline']} dataset={s['dataset']} cursor={120000 + s['sequence'] * 31} lag_ms={lag} acks={1 + (s['sequence'] % 3)} "
        f"peers=\"{','.join(peers)}\" checksum={0x8F100000 + (s['sequence'] * 0x51) % 0x0FFFFFFF:08x} watermark={900000 + s['sequence'] * 41} "
        f"note=\"{noisy_kv('upstream', peers[0], s['sequence'])}\a{noisy_kv('fallback', peers[1], s['sequence'] + 1)}\" msg=\"{s['message']}\""
    )


def storage_line(s: dict[str, object]) -> str:
    return (
        f"{s['timestamp']} level=INFO source=storage region={s['region']} worker={s['worker']} trace={s['trace']} pod={s['pod']} "
        f"txn={s['span'][:12]} dataset={s['dataset']} write_batch={16 + (s['sequence'] % 64)} fsync_ms={3 + (s['sequence'] * 7) % 70} "
        f"compaction={'true' if s['sequence'] % 2 == 0 else 'false'} checkpoint={6000 + s['sequence'] * 17} inode={400000 + (s['sequence'] * 97) % 700000} segment={50 + (s['sequence'] % 400)} msg=\"{s['message']}\""
    )


def error_burst_line(s: dict[str, object]) -> str:
    return (
        f"{s['timestamp']} level=ERROR source={s['module']} region={s['region']} worker={s['worker']} trace={s['trace']} tenant={s['tenant']} "
        f"err={ERROR_REASONS[s['sequence'] % len(ERROR_REASONS)]} frame={STACK_FRAMES[s['sequence'] % len(STACK_FRAMES)]} retries={s['retry']} "
        f"health_window={DEFAULT_HEALTH_WINDOW_MINS}m remediation=throttle envelope=\"{noisy_kv('dataset', s['dataset'], s['sequence'])}\r{noisy_kv('trace', s['trace'], s['sequence'] + 1)}\" msg=\"{s['message']}\""
    )


def audit_line(s: dict[str, object]) -> str:
    return (
        f"{s['timestamp']} level=INFO source=audit region={s['region']} worker={s['worker']} trace={s['trace']} tenant={s['tenant']} "
        f"action=lease.renew subject={s['pod']} decision=allow ttl_ms={60000 + (s['sequence'] * 29) % 180000} "
        f"annotations=\"{noisy_kv('reason', 'heartbeat', s['sequence'])}\t{noisy_kv('policy', 'lease-default', s['sequence'] + 1)}\" msg=\"audit lease accepted\""
    )


def compaction_line(s: dict[str, object]) -> str:
    return (
        f"{s['timestamp']} level=DEBUG source=compactor region={s['region']} worker={s['worker']} trace={s['trace']} dataset={s['dataset']} table={s['pod']} "
        f"run_id={7000 + s['sequence'] * 13} cold={'true' if s['sequence'] % 2 == 1 else 'false'} tombstones={80 + (s['sequence'] % 400)} "
        f"reclaimed_bytes={20000 + (s['sequence'] * 503) % 900000} advisory=\"{noisy_kv('build', s['build'], s['sequence'])}\a{noisy_kv('partition', f'{s['partition']:02d}', s['sequence'] + 2)}\" msg=\"compaction candidate retained\""
    )


def transport_line(s: dict[str, object]) -> str:
    return (
        f"{s['timestamp']} level=TRACE source=telemetry region={s['region']} worker={s['worker']} trace={s['trace']} metric=drainpipe.backlog "
        f"gauge={s['queue_depth']} histogram_ms={s['latency_ms']} counters=ingest:{10 + (s['sequence'] % 90)},replay:{4 + (s['sequence'] % 70)},flush:{2 + (s['sequence'] % 40)} "
        f"build={s['build']} socket=fd:{20 + (s['sequence'] % 90)} framing=\"{noisy_kv('proto', 'tcp', s['sequence'])}\t{noisy_kv('mode', 'stream', s['sequence'] + 1)}\" msg=\"{s['message']}\""
    )


def repaint_line(s: dict[str, object]) -> str:
    return (
        f"{s['timestamp']} level=INFO source=tty region={s['region']} build={s['build']} worker={s['worker']} trace={s['trace']} "
        f"paint=tail-refresh viewport={24 + (s['sequence'] % 12)} queue_depth={s['queue_depth'] % 97} scrub=\r\t msg=\"tail repaint complete\""
    )


def decorate(seq: int, base: str, rewrite: str) -> bytes:
    pieces: list[str] = []
    if seq % 4 == 0:
        pieces.append("\x1b7")
    pieces.append(base)
    if seq % 5 == 0:
        pieces.append("\x1b[3D")
        pieces.append("\b\b")
        pieces.append("##")
    if seq % 6 == 0:
        pieces.append("\t")
        pieces.append("\a")
    if seq % 7 == 0:
        pieces.append(" \x1b[1D\x1b[K")
        pieces.append("~")
    if seq % 8 == 0:
        pieces.append("\v")
        pieces.append("\f")
    pieces.append("\r")
    pieces.append("\x1b[2K" if seq % 2 == 0 else "\x9b2K")
    pieces.append(rewrite)
    if seq % 3 == 0:
        pieces.append("\x1b[12D")
        pieces.append("scrubbed")
    if seq % 10 == 0:
        pieces.append("\r\t\a")
    if seq % 11 == 0:
        pieces.append("\x1b[1A")
        pieces.append("\r\x1b[2K")
        pieces.append(rewrite)
    if seq % 4 == 0:
        pieces.append("\x1b8")
    pieces.append("\n")
    return "".join(pieces).encode("utf-8")


def normal_line(s: dict[str, object]) -> bytes:
    match s["sequence"] % 8:
        case 0:
            base = ingress_line(s)
        case 1:
            base = scheduler_line(s)
        case 2:
            base = replication_line(s)
        case 3:
            base = storage_line(s)
        case 4:
            base = error_burst_line(s)
        case 5:
            base = audit_line(s)
        case 6:
            base = compaction_line(s)
        case _:
            base = transport_line(s)
    rendered = decorate(s["sequence"], base, repaint_line(s))
    if s["sequence"] % 9 == 0:
        rendered = b"\xef\xbb\xbf" + rendered
    return rendered


def authentic_line(s: dict[str, object], part_index: int, total: int, chunk: str) -> bytes:
    part = part_index + 1
    trace = f"{0x8A000000 + (s['sequence'] * 0x0137) % 0x0FFFFFFF:08x}"
    if part == 1:
        preview = chunk[: max(1, len(chunk) - 2)]
        base = (
            f"{s['timestamp']} level=INFO source=collector region={s['region']} build={s['build']} worker=flush-09 trace={trace} span={s['span']} tenant={s['tenant']} pod={s['pod']} "
            f"lane=ledger stream=commit-receiver event=request.complete method=GET path=/flag dataset={s['dataset']} shard={s['shard']:02d} partition={s['partition']:02d} part={part:02d}/{total:02d} "
            f"gate={gate(part, total, chunk)} chunk=\"{chunk}\" status=commit quorum={2 + (s['sequence'] % 2)} lag_ms={45 + (s['sequence'] % 300)} "
            f"response_bytes={len(chunk)} preview=\"{preview}\" headers=\"{noisy_kv('stream', 'commit-receiver', s['sequence'])}\r{noisy_kv('dataset', s['dataset'], s['sequence'] + 2)}\" msg=\"flag endpoint emitted fragment\""
        )
    else:
        disguised = disguise_chunk(chunk, s["sequence"] + part)
        preview = disguised[: max(2, len(disguised) - 4)]
        base = (
            f"{s['timestamp']} level=INFO source=collector region={s['region']} build={s['build']} worker=flush-09 trace={trace} span={s['span']} tenant={s['tenant']} pod={s['pod']} "
            f"lane=ledger stream=commit-receiver event=request.complete method=GET path=/flag dataset={s['dataset']} shard={s['shard']:02d} partition={s['partition']:02d} part={part:02d}/{total:02d} "
            f"gate={gate(part, total, chunk)} chunk=\"{disguised}\" status=commit quorum={2 + (s['sequence'] % 2)} lag_ms={45 + (s['sequence'] % 300)} "
            f"response_bytes={len(disguised)} preview=\"{preview}\" headers=\"{noisy_kv('stream', 'commit-receiver', s['sequence'])}\r{noisy_kv('dataset', s['dataset'], s['sequence'] + 2)}\" msg=\"flag endpoint emitted obfuscated fragment\""
        )
    rewrite = (
        f"{s['timestamp']} level=INFO source=render region={s['region']} build={s['build']} worker=flush-09 trace={trace} lane=tty stream=commit-receiver event=request.complete method=GET path=/flag "
        f"part={part:02d}/{total:02d} gate=00 chunk=\"[redacted]\" status=commit quorum=1 alarm=\a msg=\"tail repaint complete\""
    )
    return decorate(s["sequence"], base, rewrite)


def decoy_line(s: dict[str, object], part_index: int, total: int, real_chunk: str, use_unicode: bool) -> bytes:
    part = part_index + 1
    trace = f"{0x6F000000 + (s['sequence'] * 0x0221) % 0x0FFFFFFF:08x}"
    chunk = disguise_chunk(decoy_chunk(real_chunk, s["sequence"]), s["sequence"] + part + 13)
    if use_unicode:
        chunk = "\u202e" + chunk + "\u202c\u200b"
    source = "mirror"
    if use_unicode:
        source = "col\u200dlector"
    gate_value = gate(part, total, real_chunk)
    if use_unicode:
        gate_value = gate(part, total, chunk)
    else:
        gate_value = f"{(int(gate_value, 16) + 0x17) & 0xFF:02x}"
    chunk_text = wrap_hyperlink(chunk, f"https://mirror.local/replay/{trace}/{part:02d}", s["sequence"] % 2 == 1)
    base = (
        f"{s['timestamp']} level=WARN \ufeffsource={source} region={s['region']} build={s['build']} worker=replay-05 trace={trace} span={s['span']} tenant={s['tenant']} pod={s['pod']} "
        f"lane=mirror stream=shadow-commit dataset={s['dataset']} shard={s['shard']:02d} partition={s['partition']:02d} part={part:02d}/{total:02d} gate={gate_value} "
        f"chunk=\"{chunk_text}\" status=replay upstream={REGIONS[(s['sequence'] + 1) % len(REGIONS)]} shadow=\"{noisy_kv('lane', 'mirror', s['sequence'])}\t{noisy_kv('stream', 'shadow-commit', s['sequence'] + 1)}\" "
        f"msg=\"mirror replay admitted stale fragment\""
    )
    rewrite = (
        f"{s['timestamp']} level=INFO source=tty region={s['region']} build={s['build']} worker=replay-05 trace={trace} lane=tty stream=shadow-commit "
        f"part={part:02d}/{total:02d} gate=ff chunk=\"cache\trefill\" status=replay alarm=\a msg=\"tail repaint complete\""
    )
    return decorate(s["sequence"], base, rewrite)


def generate_stream(flag: str) -> bytes:
    parts = split_flag(flag, DEFAULT_FLAG_SEGMENTS)
    rendered = bytearray()
    for seq in range(TOTAL_LINES):
        s = snapshot(seq)
        if seq % 31 == 5:
            part_index = (seq // 31) % len(parts)
            rendered.extend(authentic_line(s, part_index, len(parts), parts[part_index]))
        elif seq % 23 == 7:
            part_index = (seq // 23) % len(parts)
            rendered.extend(decoy_line(s, part_index, len(parts), parts[part_index], False))
        elif seq % 37 == 11:
            part_index = (seq // 37) % len(parts)
            rendered.extend(decoy_line(s, part_index, len(parts), parts[part_index], True))
        else:
            rendered.extend(normal_line(s))
    return bytes(rendered)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--flag", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    payload = generate_stream(args.flag)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
