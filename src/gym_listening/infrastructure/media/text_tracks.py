"""V3-compatible subtitles and transcripts from frame-based cues."""

from pathlib import Path

from gym_listening.domain.audio import Cue, timestamp


TRACKS = (("EN", "eng", "English"), ("VI", "vie", "Vietnamese"),
          ("Bilingual", "und", "English + Vietnamese"))


def subtitles(folder: Path, base: str, cues: tuple[Cue, ...]) -> list[Path]:
    files = []
    for choice, _, _ in TRACKS:
        blocks = []
        for index, cue in enumerate(cues, 1):
            en = " ".join(cue.turn.en.split())
            vi = " ".join(cue.turn.vi.split())
            text = {"EN": en, "VI": vi, "Bilingual": en + "\n" + vi}[choice]
            blocks.append(f"{index}\n{timestamp(cue.start)} --> {timestamp(cue.end)}\n{text}\n")
        path = folder / f"{base}_{choice}.srt"
        path.write_text("\n".join(blocks), encoding="utf-8")
        files.append(path)
    return files


def transcripts(folder: Path, base: str, cues: tuple[Cue, ...]) -> None:
    for suffix, field in (("Transcript_EN", "en"), ("Translation_VI", "vi")):
        lines = [base, "Synthetic speech; fictional dialogue.", ""]
        scene = None
        for cue in cues:
            if scene != cue.turn.scene:
                scene = cue.turn.scene
                lines.extend(("", scene, ""))
            lines.append(f"[{timestamp(cue.start)} - {timestamp(cue.end)}] "
                         f"{cue.voice}: {getattr(cue.turn, field)}")
        (folder / f"{base}_{suffix}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
