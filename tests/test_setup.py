"""Setup and integrity checks use synthetic byte fixtures and no network."""

import hashlib
import importlib.util
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from gym_listening.infrastructure.storage import assets


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/setup_v4.py"
spec = importlib.util.spec_from_file_location("v4setup", SCRIPT)
setup_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup_module)


class SetupTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.items = tuple(assets.Asset(name, len(data), hashlib.sha256(data).hexdigest())
                           for name, data in (("model", b"abc"), ("voices", b"xyz")))
        patcher = patch.object(assets, "ASSETS", self.items)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_plan_is_read_only_and_gpu_profiles_fail(self):
        with patch.object(setup_module, "setup") as apply, redirect_stdout(io.StringIO()):
            self.assertEqual(setup_module.main([]), 0)
            for args in (["--profile", "cuda", "--with-edge"], ["--profile", "directml"],
                         ["--download-assets"], ["--verify", "--download-assets"]):
                with self.assertRaises(SystemExit) as result:
                    setup_module.main(args)
                self.assertNotEqual(result.exception.code, 0)
            apply.assert_not_called()

    def test_existing_assets_reused_without_network(self):
        for item, value in zip(self.items, (b"abc", b"xyz")):
            (self.root / item.name).write_bytes(value)
        with patch.object(assets, "urlopen") as fetch:
            self.assertEqual(assets.prepare_assets(self.root, None, True), self.root)
            fetch.assert_not_called()
        self.assertFalse((self.root / "v4_data").exists())

    def test_missing_requires_consent_and_corruption_never_overwritten(self):
        with patch.object(assets, "urlopen") as fetch:
            with self.assertRaises(FileNotFoundError):
                assets.prepare_assets(self.root, None, False)
            path = self.root / self.items[0].name
            path.write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                assets.prepare_assets(self.root, None, True)
            self.assertEqual(path.read_bytes(), b"bad")
            fetch.assert_not_called()

    def test_partial_download_cleanup_and_retry(self):
        (self.root / "model").write_bytes(b"abc")
        managed = self.root / "v4_data/models"
        for data in (b"x", b"bad"):
            with patch.object(assets, "urlopen", return_value=io.BytesIO(data)):
                with self.assertRaises(ValueError):
                    assets.prepare_assets(self.root, None, True)
            self.assertFalse((managed / "voices").exists())
            self.assertFalse(list(managed.glob("*.part")))
        with patch.object(assets, "urlopen", return_value=io.BytesIO(b"xyz")) as fetch:
            self.assertEqual(assets.prepare_assets(self.root, None, True), managed)
            fetch.assert_called_once()
        self.assertEqual(assets.prepare_assets(self.root, None, False), managed)
        self.assertFalse((self.root / "voices").exists())

    def test_install_refuses_redirected_or_wrong_interpreter(self):
        with self.assertRaisesRegex(ValueError, "isolated Windows"):
            setup_module.check_env(Path(sys.executable), self.root)

    def test_edge_is_separate_from_cpu_lock(self):
        self.assertNotIn("edge-tts", setup_module.locked_packages(False))
        self.assertIn("edge-tts", setup_module.locked_packages(True))
        self.assertEqual([name for name in setup_module.locked_packages(True)
                          if name.startswith("onnxruntime")], ["onnxruntime"])

