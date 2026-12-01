"""Narrate the launch video with ElevenLabs and mix it over the film's music.

    set -a; . ~/.config/kamdev/elevenlabs.env; set +a
    python3 narrate.py [voice_id]

Each line is spoken separately and placed at its scene's start; a line longer than its slot is sped up
a little (at most 12%). The music is ducked under the voice. Output: session-pulse-launch-narrated.mp4.
"""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
VOICE = sys.argv[1] if len(sys.argv) > 1 else "Xb7hH8MSUJpSbSDYk0k2"  # Alice: clear, engaging, British
MODEL = "eleven_multilingual_v2"
FILM, MUSIC = HERE / "session-pulse-launch.mp4", HERE / "od/assets/soundtrack.mp3"
OUT, WORK = HERE / "session-pulse-launch-narrated.mp4", HERE / "narration"

# (start, end of its slot in seconds, line); slots follow the beat map in BRIEF.md
LINES = [
    (0.3, 3.1, "Your agents finished. But what did they leave behind?"),
    (3.3, 6.6, "Decisions, blockers, things you're waiting on."),
    (6.8, 10.6, "Session Pulse catches every loose end, in one place."),
    (10.8, 15.0, "One click, and you're back exactly where you left off."),
    (15.3, 19.5, "Every morning, a brief written from your own work."),
    (19.7, 22.1, "And see how Claude works."),
    (22.3, 24.9, "Session Pulse. Local and open source."),
]


def speak(text, path, prev, nxt):
    body = {"text": text, "model_id": MODEL, "previous_text": prev, "next_text": nxt,
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.25, "use_speaker_boost": True}}
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    path.write_bytes(urllib.request.urlopen(req, timeout=120).read())


def duration(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))


WORK.mkdir(exist_ok=True)
inputs, chains = [], []
for i, (start, end, text) in enumerate(LINES):
    mp3 = WORK / f"{i + 1:02d}.mp3"
    if not mp3.exists():
        speak(text, mp3, LINES[i - 1][2] if i else "", LINES[i + 1][2] if i + 1 < len(LINES) else "")
    d = duration(mp3)
    tempo = min(max(d / (end - start), 1.0), 1.12)  # speed up only if it overruns its slot
    note = f" (sped up {tempo:.2f}x)" if tempo > 1 else ""
    left = (end - start) - d / tempo
    print(f"{start:5.1f}s  {d:4.2f}s{note}{'  OVERRUNS by %.2fs' % -left if left < -0.05 else ''}  {text}")
    inputs += ["-i", str(mp3)]
    chains.append(f"[{i + 2}:a]atempo={tempo:.3f},adelay={int(start * 1000)}|{int(start * 1000)},apad[v{i}]")

n = len(LINES)
graph = ";".join(chains) + ";" + "".join(f"[v{i}]" for i in range(n)) + \
    f"amix=inputs={n}:duration=longest:normalize=0,atrim=0:25,loudnorm=I=-16:TP=-1.5:LRA=7,asplit=2[voice][key];" + \
    "[1:a]volume=0.8[music];[music][key]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[ducked];" + \
    "[ducked][voice]amix=inputs=2:duration=first:normalize=0,afade=t=out:st=24.3:d=0.7[a]"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(FILM), "-i", str(MUSIC), *inputs,
                "-filter_complex", graph, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-t", "25", "-movflags", "+faststart", str(OUT)], check=True)
print("wrote", OUT, f"{OUT.stat().st_size / 1e6:.1f} MB")
