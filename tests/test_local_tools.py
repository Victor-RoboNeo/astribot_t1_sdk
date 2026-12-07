"""Offline tests; never import the native SDK or connect to a robot."""
import ast
import contextlib
import io
import math
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import eef_yz_circle as circle


class CircleTests(unittest.TestCase):
    def test_full_path_bounds_and_endpoints(self):
        origin = [.4, .2, .7, 0, 0, 0, 1]
        total = 22.
        for i in range(22001):
            radius, theta = circle.radius_and_theta(i/1000, total)
            pose = circle.offset_pose(origin, theta, radius)
            self.assertTrue(circle.command_is_bounded(origin, pose))
        for t in (0, total):
            r, theta = circle.radius_and_theta(t, total)
            self.assertEqual(circle.offset_pose(origin, theta, r), origin)
        self.assertFalse(circle.finite_pose([0]*7))
        self.assertFalse(circle.command_is_bounded(origin, [math.nan]*7))

    def run_main(self, move=False, fail=False):
        origin = [.4, .2, .7, 0, 0, 0, 1]
        commands = []
        bot = types.SimpleNamespace(arm_left_name='left', arm_right_name='right',
            get_current_cartesian_pose=lambda **kw: [origin[:], origin[:]],
            get_desired_cartesian_pose=lambda **kw: [origin[:], origin[:]],
            ok=lambda: True, rate=lambda freq: types.SimpleNamespace(sleep=lambda: None),
            shutdown=lambda: commands.append('shutdown'))
        def send(*args, **kwargs):
            commands.append(args[1])
            if fail:
                raise RuntimeError('disconnected')
        bot.set_cartesian_pose = send
        with patch.dict(sys.modules, {'astribot_sdk': types.SimpleNamespace(Astribot=lambda **kw: bot)}), \
             patch.object(sys, 'argv', ['circle'] + (['--move'] if move else [])), \
             patch('builtins.input', return_value='yes'), \
             patch.object(circle.time, 'monotonic', side_effect=[0, 0, 22]), \
             contextlib.redirect_stdout(io.StringIO()):
            if fail:
                with self.assertRaises(RuntimeError):
                    circle.main()
            else:
                self.assertEqual(circle.main(), 0)
        return commands

    def test_dry_run_sends_no_motion(self):
        self.assertEqual(self.run_main(), ['shutdown'])

    def test_completion_returns_origin_and_failure_never_sends_cleanup_motion(self):
        commands = self.run_main(move=True)
        self.assertEqual(len(commands), 3)
        self.assertEqual(commands[0], commands[1])
        self.assertEqual(self.run_main(move=True, fail=True)[-1], 'shutdown')
        self.assertEqual(len(self.run_main(move=True, fail=True)), 2)

    def test_calls_use_313_keywords(self):
        source = Path('/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/client.py')
        if not source.exists():
            self.skipTest('installed 3.1.3 source unavailable')
        cls = next(n for n in ast.parse(source.read_text()).body if isinstance(n, ast.ClassDef))
        signatures = {n.name: {a.arg for a in n.args.args} for n in cls.body
                      if isinstance(n, ast.FunctionDef)}
        for call in ast.walk(ast.parse(Path(circle.__file__).read_text())):
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute):
                if isinstance(call.func.value, ast.Name) and call.func.value.id == 'bot':
                    self.assertTrue({k.arg for k in call.keywords} <= signatures[call.func.attr])


if __name__ == '__main__':
    unittest.main()
