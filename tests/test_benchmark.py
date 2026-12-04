import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import benchmark_v4
import package_rc
from gym_listening.domain.lesson import parse_lesson


class ReleaseTests(unittest.TestCase):
    def test_fixture_is_valid_reproducible_and_cold_within_job(self):
        raw = benchmark_v4.fixture()
        self.assertEqual(raw, benchmark_v4.fixture())
        lesson = parse_lesson(raw)
        self.assertEqual(len(lesson.turns), 200)
        self.assertEqual(len({(t.speaker, " ".join(t.en.split()), t.speed) for t in lesson.turns}), 200)
        self.assertEqual({t.speaker for t in lesson.turns}, {"A", "B"})

    def test_release_allowlist_and_repeatability(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name in (*package_rc.FILES, "src/gym_listening/main.py", "lessons/private.json",
                         "v4_data/config/config.json", "private.onnx", ".venv/pyvenv.cfg"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('' if name != 'pyproject.toml' else '[project]\nversion="4.0.0rc1"')
            zip_path = package_rc.build(root)
            first = zip_path.read_bytes()
            self.assertEqual(package_rc.build(root).read_bytes(), first)
            with ZipFile(zip_path) as archive:
                names = {n.split("/", 1)[1] for n in archive.namelist()}
            self.assertEqual(names, {*package_rc.FILES, "src/gym_listening/main.py"})
