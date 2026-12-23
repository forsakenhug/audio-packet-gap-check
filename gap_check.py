"""Find timestamp discontinuities between packets of ffprobe audio streams."""
import argparse
import json
import sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path


def find_gaps(probe, minimum_ms=20):
    audio = {int(s["index"]): Fraction(s["time_base"])
             for s in probe["streams"] if s["codec_type"] == "audio"}
    if not audio or any(t <= 0 for t in audio.values()):
        raise ValueError("expected at least one audio stream with a positive time_base")
    spans = defaultdict(list)
    for p in probe["packets"]:
        stream = int(p["stream_index"])
        if stream not in audio:
            continue
        start = int(p["pts"])
        duration = int(p["duration"])
        if duration <= 0:
            raise ValueError(f"stream {stream}: nonpositive packet duration")
        spans[stream].append((start, start + duration))
    gaps = []
    for stream, base in sorted(audio.items()):
        packets = sorted(spans[stream])
        if len(packets) < 2:
            raise ValueError(f"stream {stream}: need at least two timestamped packets")
        end = packets[0][1]
        for start, stop in packets[1:]:
            gap_ms = (start - end) * base * 1000
            if gap_ms > 0 and gap_ms >= minimum_ms:
                gaps.append({"stream": stream, "from_s": float(end * base),
                             "to_s": float(start * base), "duration_ms": float(gap_ms)})
            end = max(end, stop)
    return gaps


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="ffprobe JSON file or - for stdin")
    parser.add_argument("--min-ms", type=int, default=20)
    args = parser.parse_args(argv)
    if args.min_ms < 0:
        parser.error("--min-ms must be nonnegative")
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8-sig")
        gaps = find_gaps(json.loads(raw), args.min_ms)
    except (KeyError, TypeError, ValueError, OSError, AttributeError, ZeroDivisionError) as error:
        print(f"inconclusive: {error}", file=sys.stderr)
        return 2
    print(json.dumps(gaps, indent=2))
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
