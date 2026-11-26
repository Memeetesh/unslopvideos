"""Score probe's flags against hand labels so you can tune the thresholds in unslop.py.
Dev tool, not shipped in the skill.

Put clips in corpus/ (gitignored) and label them in corpus/labels.json (committed):

  {
    "veo_kitchen.mp4": {"real": false, "tells": {"6": true, "10": true, "1": [2.1, 4.7]}},
    "phone_walk.mp4":  {"real": true,  "tells": {}}
  }

Tell numbers are the rows of the tells table (PLAN.md section 3). For tells 1, 2 and 4
(morph, anatomy, physics) give timestamps: a hit means a frame strip landed within 0.5s.
Include 2-3 real camera clips: any flag on them is a false alarm.

    python3 calibrate.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "skills/unslop-video/scripts"))
import unslop  # noqa: E402

METRIC = ("5", "6", "10", "12", "15", "18", "19")
TIMED = ("1", "2", "4")

labels = json.loads((ROOT / "corpus/labels.json").read_text())
if not labels:
    sys.exit(__doc__)

score = {t: [0, 0, 0] for t in METRIC}  # true flag, false flag, missed
timed_hits = timed_total = 0
print(f"{'clip':30} {'jitter':>11} {'sat':>6} {'spread':>6} {'motion':>6} {'LUFS':>6}  flags | labeled")
for name, lab in labels.items():
    try:
        r = unslop.probe(ROOT / "corpus" / name, ROOT / "corpus/.probe")
    except RuntimeError as e:
        print(f"skip {name}: {e}")
        continue
    tells = lab.get("tells", {})
    want = {t for t in tells if t in METRIC}
    got = {t for t in r["flags"] if t in METRIC}
    for t, s in score.items():
        s[0] += t in got and t in want
        s[1] += t in got and t not in want
        s[2] += t in want and t not in got
    for t in TIMED:
        for ts in tells.get(t) or []:
            timed_total += 1
            timed_hits += any(abs(ts - s) <= 0.5 for s in r["spikes"])
    spread = max(max(x) - min(x) for x in (r["saturation"]["per_shot"], r["luma"]["per_shot"]))
    lufs = (r["loudness"] or {}).get("I")
    print(f"{name[:30]:30} {r['flicker']['median']:>5}/{r['flicker']['p90']:<5} {r['saturation']['mean']:>6} "
          f"{spread:>6.1f} {r['motion']:>6} {lufs if lufs is not None else '-':>6}  "
          f"{','.join(sorted(got, key=int)) or '-'} | {','.join(sorted(want, key=int)) or '-'}"
          f"{'  (real)' if lab.get('real') else ''}")

print(f"\n{'tell':>4} {'true':>5} {'false':>5} {'missed':>6}")
for t, (tp, fp, fn) in score.items():
    print(f"{t:>4} {tp:>5} {fp:>5} {fn:>6}")
tp, fp, fn = (sum(s[i] for s in score.values()) for i in range(3))
print(f"\nmetric tells caught: {tp}/{tp + fn}" + (f" ({tp / (tp + fn):.0%}, target 80%)" if tp + fn else ""))
print(f"false flags: {fp}")
if timed_total:
    print(f"morph/anatomy/physics moments with a strip: {timed_hits}/{timed_total}")
