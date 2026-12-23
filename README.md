# Audio Packet Gap Check

Turn ffprobe packet timings into a repeatable report of missing audio
intervals within each stream. For example, if packets cover up to 0.330 s
and resume at 0.620 s, the output reports a 290 ms gap.

```sh
ffprobe -v error -select_streams a -show_packets -show_streams -show_entries stream=index,codec_type,time_base:packet=stream_index,pts,duration -of json recording.mkv | python gap_check.py - --min-ms 20
```

The check uses integer timestamps and each stream's exact time base.
Exit codes: **0** no gaps at the threshold, **1** gaps found, **2**
inconclusive input (including missing timestamps/durations or fewer than
two packets). Run `python -m unittest -v` to test the parser and CLI.

It detects packet timestamp gaps, not silence, lost packets with
timestamps rewritten, or missing audio before the first or after the
last observed packet. A gap can be intentional and cannot identify
which capture component caused it. Check only recordings you are allowed
to inspect.

Reference: [ffprobe documentation](https://ffmpeg.org/ffprobe.html).
Motivating report: [put.gd #3219](https://github.com/putgd/put.gd-desktop/issues/3219).
The tests are synthetic and do not reproduce the upstream Fedora load conditions.

An independent end-to-end check used one second of 880 Hz PCM in Matroska.
Using FFmpeg, packetized it into 10 ms blocks via
`asetnsamples=n=480:p=0` at 48 kHz. The unmodified tone reported no gap;
dropping blocks 33 through 61 with `aselect='not(between(n,33,61))'`
reported 0.330 to 0.620 s on stream 0 (290 ms). No recording is needed to
reproduce this check.
