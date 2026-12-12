"""Exercise the real runner with isolated miniature suites and caller environments."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

RUNNER = Path(__file__).resolve().with_name('run.py')
CLEARED = ('PYTHONPATH', 'C64_ROM_DIR', 'C64_RND_PROJECT',
           'C64_RND_RUN_DIR', 'C64_RND_SHELL_DIR', 'DISASSEMBLY_TOOLS',
           'DECODE_LOOP_TOOL', 'G64_READER', 'BUILDLOG_ANALYZER')


class RunnerEnvironmentTests(unittest.TestCase):
    def invoke(self, supplied_root, *, reject=False, extra_suites=False):
        with tempfile.TemporaryDirectory(prefix='toolkit space ') as directory:
            root = Path(directory)
            tests = root / 'tests'
            tests.mkdir()
            shutil.copyfile(RUNNER, tests / 'run.py')
            if extra_suites:
                for name in ('shared', 'skills'):
                    suite = root / name / 'example' / 'tests'
                    suite.mkdir(parents=True)
                    (suite / 'test_bundled.py').write_text(
                        'import unittest\nclass Good(unittest.TestCase):\n    def test_ok(self): pass\n')
                vendor = root / '.venv' / 'site-packages' / 'dependency'
                vendor.mkdir(parents=True)
                (vendor / 'test_vendor.py').write_text(
                    "raise RuntimeError('unrelated dependency imported')\n")
            probe = '''import os
from pathlib import Path
import unittest

class Probe(unittest.TestCase):
    def test_environment(self):
        self.assertEqual(Path(os.environ['PUBLIC_TOOLKIT_ROOT']), Path(__file__).resolve().parents[1])
        self.assertEqual(os.environ['PYTHONDONTWRITEBYTECODE'], '1')
        self.assertEqual(os.environ['PYTHONUTF8'], '1')
        for name in CLEARED:
            self.assertNotIn(name, os.environ)
        if REJECT:
            self.fail('intentional child-suite rejection')
'''
            (tests / 'test_probe.py').write_text('CLEARED = ' + repr(CLEARED) + '\nREJECT = ' + repr(reject) + '\n' + probe)
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            for name in CLEARED:
                env[name] = str(root / 'unrelated')
            if supplied_root is None:
                env.pop('PUBLIC_TOOLKIT_ROOT', None)
            else:
                env['PUBLIC_TOOLKIT_ROOT'] = str(root / supplied_root)
            return subprocess.run([sys.executable, '-B', str(tests / 'run.py')],
                                  cwd=root, env=env, text=True, capture_output=True, timeout=15)

    def test_unset_caller_root_uses_own_checkout(self):
        result = self.invoke(None)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Passed 1 test suites.', result.stdout)

    def test_stale_caller_root_is_overridden(self):
        result = self.invoke('wrong toolkit')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Passed 1 test suites.', result.stdout)

    def test_only_bundled_suite_roots_are_run(self):
        result = self.invoke(None, extra_suites=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for path in (Path('tests'), Path('shared/example/tests'), Path('skills/example/tests')):
            self.assertIn(f'== {path} ==', result.stdout)
        self.assertIn('Passed 3 test suites.', result.stdout)

    def test_child_failure_is_not_hidden(self):
        result = self.invoke(None, reject=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('intentional child-suite rejection', result.stderr)
        self.assertNotIn('Passed 1 test suites.', result.stdout)


if __name__ == '__main__':
    unittest.main()
