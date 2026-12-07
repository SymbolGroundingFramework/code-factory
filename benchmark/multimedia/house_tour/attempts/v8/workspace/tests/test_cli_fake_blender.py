import json
import os
import subprocess
import sys
import unittest


STUB_FRAME_COUNT = 3
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB_PATH = os.path.join(REPO_ROOT, "tests", "fake_blender.py")


def _blender_cmd():
    return "%s %s" % (sys.executable, STUB_PATH)


def _run_cli(args, timeout=60):
    env = os.environ.copy()
    env["PYTHONPATH"] = REPO_ROOT + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", "housetour"] + list(args),
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _make_fixture(tmp_path):
    photos_dir = os.path.join(tmp_path, "photos")
    os.makedirs(photos_dir)
    for name in ("front.jpg", "kitchen.png", "misc.jpg"):
        with open(os.path.join(photos_dir, name), "wb") as fh:
            fh.write(b"x")
    house = os.path.join(tmp_path, "house.json")
    with open(house, "w", encoding="utf-8") as fh:
        fh.write("{}")
    out_dir = os.path.join(tmp_path, "out")
    return photos_dir, house, out_dir


def _run_success(tmp_path):
    photos_dir, house, out_dir = _make_fixture(tmp_path)
    proc = _run_cli(
        [
            "--photos", photos_dir,
            "--house", house,
            "--out", out_dir,
            "--blender", _blender_cmd(),
        ]
    )
    return proc, photos_dir, house, out_dir


class CliFakeBlenderTest(unittest.TestCase):
    def test_end_to_end_exit_zero_and_all_outputs_present(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            proc, _p, _h, out_dir = _run_success(tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for name in ("manifest.json", "scene.py", "report.md", "build.json",
                         "house.blend", "tour.mp4"):
                self.assertTrue(os.path.isfile(os.path.join(out_dir, name)), name)
            frames = [n for n in os.listdir(os.path.join(out_dir, "frames"))
                      if n.startswith("frame_") and n.endswith(".png")]
            self.assertEqual(len(frames), STUB_FRAME_COUNT)

    def test_manifest_schema_and_order(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            proc, _p, _h, out_dir = _run_success(tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(os.path.join(out_dir, "manifest.json"), encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertEqual(set(data.keys()), {"photos"})
            photos = data["photos"]
            self.assertEqual([r["path"] for r in photos],
                             ["front.jpg", "kitchen.png", "misc.jpg"])
            for rec in photos:
                self.assertEqual(set(rec.keys()), {"path", "role", "staged", "used"})
            by_path = {r["path"]: r for r in photos}
            self.assertEqual(by_path["front.jpg"]["role"], "exterior")
            self.assertTrue(by_path["front.jpg"]["used"])
            self.assertEqual(by_path["kitchen.png"]["role"], "interior")
            self.assertFalse(by_path["kitchen.png"]["used"])
            self.assertEqual(by_path["misc.jpg"]["role"], "unknown")

    def test_build_json_schema_and_frames_match_stub(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            proc, _p, _h, out_dir = _run_success(tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(os.path.join(out_dir, "build.json"), encoding="utf-8") as fh:
                build = json.load(fh)
            self.assertEqual(set(build.keys()), {"status", "blend", "video", "frames"})
            self.assertEqual(build["status"], "built")
            self.assertIsInstance(build["blend"], str)
            self.assertIsInstance(build["video"], str)
            self.assertIsInstance(build["frames"], int)
            self.assertNotIsInstance(build["frames"], bool)
            self.assertEqual(build["frames"], STUB_FRAME_COUNT)

    def test_blender_argv_tail_exact(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            proc, _p, _h, out_dir = _run_success(tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(os.path.join(out_dir, ".fake_blender_argv.json"), encoding="utf-8") as fh:
                argv = json.load(fh)
            expected_tail = [
                "-b", "--factory-startup", "--python",
                os.path.join(out_dir, "scene.py"), "--", out_dir,
            ]
            self.assertEqual(argv[-len(expected_tail):], expected_tail)
            self.assertEqual(argv[: len(argv) - len(expected_tail)],
                             [sys.executable, STUB_PATH])

    def test_scene_py_is_valid_python_with_required_literals(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            proc, _p, _h, out_dir = _run_success(tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(os.path.join(out_dir, "scene.py"), encoding="utf-8") as fh:
                text = fh.read()
            self.assertTrue(text.strip())
            compile(text, "scene.py", "exec")
            self.assertIn("640", text)
            self.assertIn("360", text)
            self.assertIn("24", text)
            self.assertNotIn("random", text)
            self.assertNotIn("import time", text)
            self.assertNotIn("from time", text)

    def test_gate_failure_no_exterior_exits_3(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            photos_dir = os.path.join(tmp, "photos")
            os.makedirs(photos_dir)
            for name in ("kitchen.png", "misc.jpg"):
                with open(os.path.join(photos_dir, name), "wb") as fh:
                    fh.write(b"x")
            house = os.path.join(tmp, "house.json")
            with open(house, "w", encoding="utf-8") as fh:
                fh.write("{}")
            out_dir = os.path.join(tmp, "out")
            proc = _run_cli([
                "--photos", photos_dir, "--house", house,
                "--out", out_dir, "--blender", _blender_cmd(),
            ])
            self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertTrue(proc.stderr.strip())
            self.assertFalse(os.path.exists(os.path.join(out_dir, ".fake_blender_argv.json")))
            self.assertTrue(os.path.isfile(os.path.join(out_dir, "manifest.json")))
            self.assertTrue(os.path.isfile(os.path.join(out_dir, "report.md")))

    def test_missing_required_photos_flag_exits_2(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            _p, house, out_dir = _make_fixture(tmp)
            proc = _run_cli([
                "--house", house, "--out", out_dir, "--blender", _blender_cmd(),
            ])
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertTrue(proc.stderr.strip())

    def test_unreadable_photos_dir_exits_2(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            _p, house, out_dir = _make_fixture(tmp)
            missing = os.path.join(tmp, "does_not_exist")
            proc = _run_cli([
                "--photos", missing, "--house", house,
                "--out", out_dir, "--blender", _blender_cmd(),
            ])
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertTrue(proc.stderr.strip())


if __name__ == "__main__":
    unittest.main()
