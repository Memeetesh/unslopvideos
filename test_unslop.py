"""Self-check for unslop.py on synthetic lavfi clips. Run: python3 test_unslop.py (or pytest)."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "skills/unslop-video/scripts"))
import unslop  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="unslop-test-"))


def make(name, *args):
    out = TMP / name
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)], check=True)
    return out


def test_flicker_cut_audio():
    # 3s testsrc2 + 3s bars, alternating-frame brightness flicker, quiet tone
    clip = make("flicker.mp4",
                "-f", "lavfi", "-i", "testsrc2=s=640x360:r=24:d=3",
                "-f", "lavfi", "-i", "smptebars=s=640x360:r=24:d=3",
                "-f", "lavfi", "-i", "sine=f=440:d=6",
                "-filter_complex", "[0:v][1:v]concat=n=2:v=1,eq=brightness='0.08*mod(n,2)':eval=frame[v]",
                "-map", "[v]", "-map", "2:a", "-c:a", "aac")
    r = unslop.probe(clip, TMP / "out")
    assert len(r["shots"]) == 2 and abs(r["shots"][1][0] - 3.0) <= 1 / 24, r["shots"]
    assert "6" in r["flags"], r["flicker"]
    assert r["audio"] and r["loudness"]["I"] is not None
    assert "18" in r["flags"], r["loudness"]  # sine tone sits well below -14 LUFS
    assert "15" not in r["flags"]  # 3s shots are not generator lengths
    out = TMP / "out" / "flicker"
    for img in [r["images"]["sheet"], r["images"]["crop"], *r["images"]["strips"]]:
        assert (out / img).stat().st_size > 0, img
    assert (out / "probe.json").is_file()


def test_clean_fade_freeze_spike_silent():
    # 1s frozen head + 5s testsrc2 with fades, a 120px box that jumps for 3 frames at 3.5s, no audio
    clip = make("clean.mp4",
                "-f", "lavfi", "-i", "testsrc2=s=640x360:r=24:d=5",
                "-f", "lavfi", "-i", "color=c=white:s=120x120:r=24:d=5",
                "-filter_complex",
                "[0:v][1:v]overlay=x='if(between(n,60,62),460,60)':y=120:shortest=1,"
                "fade=in:0:24,fade=out:st=4:d=1,tpad=start_duration=1:start_mode=clone[v]",
                "-map", "[v]")
    r = unslop.probe(clip, TMP / "out")
    assert "6" not in r["flags"], r["flicker"]  # fades must not read as flicker
    assert "5" in r["flags"], r["freeze"]
    assert "15" in r["flags"]  # one 6s shot = generator length
    assert r["flags"].get("19") == "no audio stream"
    assert any(abs(t - 3.5) < 0.2 for t in r["spikes"]), r["spikes"]
    assert len(r["shots"]) == 1, r["shots"]


def test_pauses_under_music_bed():
    # 5 Hz on/off "syllables" at 600 Hz over a steady 1 kHz bed; the voice stops for 2-3 s, the bed doesn't
    clip = make("voice.mp4", "-f", "lavfi", "-i", "color=c=gray:s=320x240:r=24:d=5", "-f", "lavfi", "-i",
                "aevalsrc='0.1*sin(2*PI*1000*t)+(1-between(t,2,3))*0.6*gt(sin(2*PI*5*t),0)*sin(2*PI*600*t)'"
                ":s=48000:d=5", "-c:a", "aac", "-shortest")
    p = unslop.pauses(clip)
    assert any(s <= 2.3 and e >= 2.7 for s, e in p), p
    assert not any(s < 1.6 and e > 0.4 for s, e in p), p  # no pause while it "speaks"


def test_render_levels_peaky_audio():
    # quiet tone + 3 ms clicks: one-pass loudnorm sits on its true-peak ceiling ~6 LU short; the second pass fixes it
    src = make("peaky.mp4", "-f", "lavfi", "-i", "color=c=gray:s=320x568:r=30:d=8", "-f", "lavfi", "-i",
               "aevalsrc='0.05*sin(2*PI*500*t)*lt(mod(t,2),0.8)+0.99*lt(mod(t,1),0.003)':s=48000:d=8",
               "-c:a", "aac", "-shortest")
    edit_dir = TMP / "out" / "peaky"
    edit_dir.mkdir(parents=True, exist_ok=True)
    (edit_dir / "edit.json").write_text(__import__("json").dumps(
        {"source": str(src), "look": "none", "segments": [{"src": [0, 8]}]}))
    loud = unslop.render(edit_dir / "edit.json")["after"]["loudness"]
    assert abs(loud["I"] + 14) <= 1 and loud["TP"] <= -1, loud
    assert "level_" in (edit_dir / "edit.sh").read_text()


def test_render_promo_edit():
    # 16:9 source with audio -> 9:16 edit: sped-up shot, real screenshot swapped in, plain shot, end card
    src = make("promo.mp4", "-f", "lavfi", "-i", "testsrc2=s=960x540:r=30:d=6",
               "-f", "lavfi", "-i", "sine=f=220:d=6", "-c:a", "aac")
    shot = TMP / "screenshot.png"
    logo = TMP / "logo.png"
    for out, lavfi in ((shot, "smptehdbars=s=1280x800"), (logo, "color=c=#e0e0e0:s=300x120")):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", lavfi, "-frames:v", "1", str(out)],
                       check=True)
    edit_dir = TMP / "out" / "promo"
    edit_dir.mkdir(parents=True, exist_ok=True)
    edit = {
        "source": str(src),
        "target": {"size": [540, 960], "fps": 30},
        "look": {"base": "doc", "deflicker": True},
        "style": {"fg": "#f5f5f0", "bg": "#0f1115"},
        "segments": [
            {"src": [0.5, 2.5], "speed": 1.25, "x": 0.3},  # 1.6s
            {"src": [2.5, 4.0], "show": str(shot)},         # 1.5s
            {"src": [4.0, 5.5]},                            # 1.5s
            {"card": {"dur": 1.0, "logo": str(logo), "text": "acme.dev"}},
        ],
        "captions": [{"t": [0.1, 1.5], "text": "Track every deploy\nin one place"},
                     {"t": [1.7, 3.0], "text": "This is the real dashboard"}],
    }
    (edit_dir / "edit.json").write_text(__import__("json").dumps(edit))
    r = unslop.render(edit_dir / "edit.json")
    a = r["after"]
    assert r["planned"] == 5.6, r["planned"]
    assert abs(a["duration"] - 5.6) < 0.1, a["duration"]
    assert a["size"] == [540, 960], a["size"]
    assert a["audio"] and abs(a["loudness"]["I"] + 14) <= 1.5, a["loudness"]
    assert (edit_dir / "edit.sh").is_file()
    assert [s for s in a["images"]["strips"] if s.startswith("strip_cut_")] == \
        ["strip_cut_1.60.png", "strip_cut_3.10.png", "strip_cut_4.60.png"], a["images"]["strips"]

    edit["segments"][0]["speed"] = 3
    (edit_dir / "edit.json").write_text(__import__("json").dumps(edit))
    try:
        unslop.render(edit_dir / "edit.json")
        raise AssertionError("speed 3 should be rejected")
    except RuntimeError as e:
        assert "speed" in str(e), e


if __name__ == "__main__":
    test_flicker_cut_audio()
    test_clean_fade_freeze_spike_silent()
    test_pauses_under_music_bed()
    test_render_levels_peaky_audio()
    test_render_promo_edit()
    print(f"ok ({TMP})")
