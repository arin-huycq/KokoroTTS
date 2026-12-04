import unittest
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory


class FoundationTests(unittest.TestCase):
    def test_imports(self):
        for suffix in (
            "", ".main", ".presentation", ".application", ".domain",
            ".infrastructure", ".infrastructure.hardware", ".infrastructure.tts",
            ".infrastructure.media", ".infrastructure.storage",
            ".infrastructure.storage.paths", ".infrastructure.worker",
        ):
            with self.subTest(module=suffix):
                import_module("gym_listening" + suffix)

    def test_v4_paths(self):
        from gym_listening.infrastructure.storage.paths import V4Paths

        with TemporaryDirectory() as folder:
            root = Path(folder) / "Bài nghe"
            paths = V4Paths.from_install_root(root)
            self.assertEqual(paths.cpu_runtime, root / ".venv_v4_cpu")
            self.assertEqual(paths.dml_runtime, root / ".venv_v4_dml")
            self.assertEqual(paths.cuda_runtime, root / ".venv_v4_cuda")
            self.assertEqual(paths.config, root / "v4_data/config/config.json")
            self.assertEqual(paths.cache, root / "v4_data/cache")
            self.assertEqual(paths.output, root / "v4_data/output")
            self.assertFalse(root.exists())

    def test_rejects_working_directory_relative_root(self):
        from gym_listening.infrastructure.storage.paths import V4Paths

        with self.assertRaises(ValueError):
            V4Paths.from_install_root(Path("."))
