import json
import subprocess
import sys
import unittest
from pathlib import Path

from gap_check import find_gaps


def packet(p, n, i=0):
    return {"stream_index": i, "pts": p, "duration": n}


def probe(*packets, streams=(0,)):
    return {"streams": [{"index": i, "codec_type": "audio", "time_base": "1/1000"}
                        for i in streams], "packets": list(packets)}


class PacketGaps(unittest.TestCase):
    def test_synthetic_330_to_620_ms(self):
        self.assertEqual(find_gaps(probe(packet(0, 330), packet(620, 20))),
                         [{"stream": 0, "from_s": .33, "to_s": .62, "duration_ms": 290}])

    def test_variable_durations_can_be_contiguous(self):
        self.assertEqual(find_gaps(probe(packet(0, 13), packet(13, 38), packet(51, 9))), [])

    def test_out_of_order_overlapping_packets_preserve_longest_end(self):
        self.assertEqual(find_gaps(probe(packet(100, 10), packet(35, 20), packet(0, 100))), [])

    def test_streams_are_not_mixed(self):
        gaps = find_gaps(probe(packet(0, 20), packet(50, 20), packet(0, 70, 1),
                               packet(70, 20, 1), streams=(0, 1)))
        self.assertEqual([g["stream"] for g in gaps], [0])

    def test_exact_threshold(self):
        self.assertEqual(find_gaps(probe(packet(0, 20), packet(39, 20))), [])
        self.assertEqual(len(find_gaps(probe(packet(0, 20), packet(40, 20)))), 1)

    def test_negative_priming_presentation_time_is_allowed(self):
        self.assertEqual(find_gaps(probe(packet(-21, 21), packet(0, 20))), [])

    def test_unknown_duration_is_inconclusive(self):
        with self.assertRaises(ValueError):
            find_gaps(probe(packet(0, 20), packet(40, "N/A")))

    def test_exit_codes(self):
        command = [sys.executable, str(Path(__file__).with_name("gap_check.py")), "-"]
        for data, code in [(probe(packet(0, 20), packet(20, 20)), 0),
                           (probe(packet(0, 20), packet(40, 20)), 1),
                           (probe(packet(0, 0)), 2)]:
            with self.subTest(code=code):
                result = subprocess.run(command, input=json.dumps(data), text=True, capture_output=True)
                self.assertEqual(result.returncode, code)
                if code == 2:
                    self.assertIn("inconclusive", result.stderr)
