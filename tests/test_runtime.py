"""Fast checks: no network, model weights or third-party packages required."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/piano-transcription/scripts'
sys.path.insert(0, str(SCRIPTS))
import runtime
import setup_runtime


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.project = Path(directory.name).resolve() / 'Score 工作区'
        self.project.mkdir()

    def test_no_install_or_output_on_missing_weights(self):
        for cmd in (['check', '--verify'], ['hybrid', 'missing.wav']):
            result = subprocess.run(
                [sys.executable, str(SCRIPTS / 'runtime.py'), '--project', str(self.project), *cmd],
                text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn('自行部署', result.stderr)
            self.assertIn('models/duet', result.stderr)
            self.assertEqual(list(self.project.iterdir()), [])

    def test_relative_runtime_and_audio_boundaries(self):
        config = self.project / '.opencode/piano-runtime.json'
        config.parent.mkdir()
        config.write_text('{"runtime_root":"local","music_library":"../library"}')
        local = runtime.location(self.project)
        self.assertEqual(local, self.project / 'local')
        local.mkdir()
        (local / 'private.wav').touch()
        outside = self.project.parent / 'outside.wav'
        outside.touch()
        (self.project / 'link.wav').symlink_to(outside)
        track = self.project / '01 乐曲.wav'
        track.touch()
        self.assertEqual(runtime.project_audio(self.project, local, track.name), track)
        for bad in ['../outside.wav', outside, 'link.wav', 'local/private.wav']:
            with self.assertRaises(ValueError):
                runtime.project_audio(self.project, local, bad)

    def test_shared_config_takes_precedence_without_merging(self):
        legacy = self.project / '.opencode/piano-runtime.json'
        legacy.parent.mkdir()
        legacy.write_text('{"runtime_root":"old"}')
        config = self.project / 'piano-runtime.json'
        config.write_text('{"music_library":"../CD"}')
        self.assertEqual(runtime.location(self.project), self.project / '.pianotrans')
        config.write_text('{"runtime_root":"new"}')
        self.assertEqual(runtime.location(self.project), self.project / 'new')
        config.write_text('{"runtime_root":null}')
        with self.assertRaises(ValueError):
            runtime.location(self.project)

    def test_installed_skill_reads_audio_workspace_not_installation_root(self):
        # A client can run the launcher from anywhere, including a global skill directory.
        host = self.project.parent / 'host'
        skill = host / '.agents/skills/piano-transcription'
        shutil.copytree(SCRIPTS.parent, skill, ignore=shutil.ignore_patterns('__pycache__'))
        (self.project / 'piano-runtime.json').write_text('{"runtime_root":"my models"}')
        result = subprocess.run(
            [sys.executable, str(skill / 'scripts/runtime.py'), '--project', str(self.project), 'check'],
            cwd=host, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn(str(self.project / 'my models' / runtime.BYTE), result.stderr)
        self.assertFalse((host / '.opencode').exists())
        self.assertFalse((self.project / '.opencode').exists())

    def test_reject_corrupted_weights_without_replacing_files(self):
        source = self.project / 'source'
        source.write_bytes(b'not a checkpoint')
        dest = self.project / runtime.BYTE
        with self.assertRaisesRegex(ValueError, '校验失败'):
            setup_runtime.provision(self.project, runtime.BYTE, source)
        self.assertFalse(dest.exists())
        dest.write_bytes(b'previous file')
        with self.assertRaisesRegex(ValueError, '校验失败'):
            setup_runtime.provision(self.project, runtime.BYTE, source)
        self.assertEqual(dest.read_bytes(), b'previous file')

    def test_fixture_has_pickup_ritardando_and_pedal(self):
        subprocess.run([sys.executable, str(ROOT / 'examples/tidepool.py'), str(self.project)], check=True)
        data = json.loads((self.project / 'Tidepool.json').read_text())
        with wave.open(str(self.project / 'Tidepool.wav')) as stream:
            duration = stream.getnframes() / stream.getframerate()
        notes = data['notes_on_off_seconds_midi']
        beats = data['beats_seconds']
        self.assertLess(notes[0][0], beats[0])
        self.assertGreater(beats[-1] - beats[-2], beats[1] - beats[0])
        self.assertEqual(len(notes), 21)
        self.assertTrue(all(0 <= start < end <= duration for start, end, _ in notes))
        self.assertTrue(any(down < off < up for _, off, _ in notes for down, up in data['pedal_seconds']))


if __name__ == '__main__':
    unittest.main()
