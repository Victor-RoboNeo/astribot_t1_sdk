"""Pure offline console tests: no installed SDK import or hardware connection."""
import ast
import contextlib
import io
import math
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from eef_console import (Console, angle_between, apply_delta, multiply,
                         parse_command, parser, rotation_delta, prepare_control, interpolate_pose,
                         RIGHT, LEFT, TORSO, CHASSIS, GUARDED_PARTS)


class ParseTests(unittest.TestCase):
    def test_scalar_and_array(self):
        self.assertEqual(parse_command('move x 0.1'),('move',[.1,0,0]))
        self.assertEqual(parse_command('rot yaw -0.1'),('rot',[0,0,-.1]))
        self.assertEqual(parse_command('move [0.1, 0, -0.02]'),('move',[.1,0,-.02]))
        self.assertEqual(parse_command('rot [0,0,0.1]'),('rot',[0,0,.1]))

    def test_reject_malformed_nonfinite_and_code(self):
        for line in ('move x nan','rot yaw inf','move [1,2]', 'move [true,0,0]',
                     'move [1,2,"3"]', 'move x 1 extra','rot z .1',
                     'move __import__("os")', 'pose x', 'duration 0', 'arm middle'):
            with self.subTest(line=line), self.assertRaises(ValueError):
                parse_command(line)


class RotationTests(unittest.TestCase):
    def test_fixed_reference_rotation_not_tool_rotation(self):
        initial=rotation_delta([math.pi/2,0,0])
        pose=[.1,.2,.3]+initial
        target=apply_delta(pose,'rot',[0,0,math.pi/2])
        s=math.sqrt(.5)
        expected=[.5,.5,.5,.5]  # Rz(90) Rx(90)
        self.assertLess(angle_between(target[3:],expected),1e-7)
        tool=multiply(initial,[0,0,s,s])
        self.assertGreater(angle_between(target[3:],tool),1)
        self.assertEqual(target[:3],pose[:3])
        self.assertEqual(pose[3:],initial)

    def test_translation_preserves_orientation_and_quaternion_sign(self):
        pose=[.1,.2,.3,0,0,0,-1]
        target=apply_delta(pose,'move',[.1,-.2,0])
        self.assertEqual(target[:3],[.2,0,.3])
        self.assertEqual(target[3:],pose[3:])
        self.assertEqual(angle_between([0,0,0,-1],[0,0,0,1]),0)


class MotionTests(unittest.TestCase):
    def setup_console(self, execute=True):
        self.current=[.4,-.2,.8,0,0,0,1]
        self.desired=[.402,-.2,.8,0,0,0,1]
        self.original_desired=self.desired[:]
        self.calls=[]
        self.reads=[]
        self.other={LEFT:[0.]*7, TORSO:[.2,-.4,.2,0.], CHASSIS:[0.]*3}
        self.now=0.
        self.after_send=lambda:None
        self.healthy=True
        self.control=True
        self.track=True
        self.patch_clock=patch('eef_console.time.monotonic',lambda:self.now)
        self.patch_clock.start()
        self.addCleanup(self.patch_clock.stop)
        def read_pose(which, **kw):
            self.reads.append((which,kw))
            self.assertEqual(kw,{'names':[RIGHT],'frame':'chassis'})
            return [getattr(self,which)[:]]
        def joints(**kw):
            self.assertEqual(kw,{'names':list(GUARDED_PARTS)})
            return [self.other[n][:] for n in GUARDED_PARTS]
        def send(**kw):
            self.calls.append(kw)
            if self.track:
                self.current=kw['cartesian_pose'][0][:]
                self.desired=self.current[:]
            self.after_send()
        def sleep():
            self.now+=1./250
        bot=types.SimpleNamespace(arm_right_name=RIGHT,torso_name=TORSO,
            arm_left_name=LEFT,chassis_name=CHASSIS,
            get_current_cartesian_pose=lambda **kw:read_pose('current',**kw),
            get_desired_cartesian_pose=lambda **kw:read_pose('desired',**kw),
            get_current_joints_position=joints,
            ok=lambda:True,session_state=lambda:'ready' if self.healthy else 'degraded',
            get_control_rights_status=lambda:{'has_control':self.control},
            rate=lambda freq:types.SimpleNamespace(sleep=sleep),
            set_cartesian_pose=send)
        return Console(bot,parser().parse_args(['--execute'] if execute else []))

    def run_motion(self, console, line):
        with contextlib.redirect_stdout(io.StringIO()):
            console.handle(line)

    def test_stream_matches_108_desired_baseline_right_wbc_and_rate(self):
        c=self.setup_console()
        self.run_motion(c,'move x .01')
        self.assertEqual(self.calls[0]['cartesian_pose'][0],self.original_desired)
        endpoint=self.calls[-1]['cartesian_pose'][0]
        self.assertAlmostEqual(endpoint[0],.412)  # desired + delta, not current + delta
        self.assertEqual(endpoint[1:],self.original_desired[1:])
        self.assertGreaterEqual(self.now,4.)  # 3 s trajectory + 1 s endpoint hold
        self.assertGreaterEqual(len(self.calls),1000)
        for call in self.calls:
            self.assertEqual(call['names'],[RIGHT])
            self.assertEqual(len(call['cartesian_pose']),1)
            self.assertEqual(len(call['cartesian_pose'][0]),7)
            self.assertTrue(call['use_wbc'])
            self.assertTrue(call['add_default_torso'])
        xs=[call['cartesian_pose'][0][0] for call in self.calls]
        self.assertEqual(xs,sorted(xs))
        self.assertLess(max(b-a for a,b in zip(xs,xs[1:])),.0001)
        self.assertIn(('current',{'names':[RIGHT],'frame':'chassis'}),self.reads)

    def test_rotation_uses_chassis_axes_and_preserves_position(self):
        c=self.setup_console()
        self.current[3:]=rotation_delta([math.pi/2,0,0])
        self.desired[3:]=self.current[3:]
        initial=self.desired[:]
        self.run_motion(c,'rot yaw .1')
        target=apply_delta(initial,'rot',[0,0,.1])
        for call in self.calls:
            pose=call['cartesian_pose'][0]
            for a,b in zip(pose[:3],initial[:3]): self.assertAlmostEqual(a,b)
            self.assertAlmostEqual(sum(v*v for v in pose[3:]),1.)
        self.assertLess(angle_between(self.calls[-1]['cartesian_pose'][0][3:],target[3:]),1e-7)

    def test_preview_and_zero_do_not_send_or_acquire(self):
        c=self.setup_console(execute=False)
        self.assertFalse(parser().parse_args([]).execute)
        self.run_motion(c,'move x .01')
        self.assertEqual(self.calls,[])
        c.args.execute=True
        self.run_motion(c,'move [0,0,0]')
        self.assertEqual(self.calls,[])
        with self.assertRaises(ValueError):c.handle('arm left')
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
            parser().parse_args(['--arm','left'])
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
            parser().parse_args(['--no-wbc'])

    def test_wrong_named_or_multiple_state_rejected(self):
        c=self.setup_console()
        c.bot.get_current_cartesian_pose=lambda **kw:[self.current,self.current]
        with self.assertRaises(RuntimeError):c.read()
        c.bot.arm_right_name=LEFT
        with self.assertRaises(RuntimeError):Console(c.bot,parser().parse_args([]))

    def test_start_tracking_error_and_large_step_rejected(self):
        c=self.setup_console()
        with self.assertRaises(ValueError):c.handle('move [.2,.2,0]')
        self.desired[0]+=.1
        with self.assertRaises(ValueError):c.handle('move x .01')
        self.assertEqual(self.calls,[])

    def test_non_right_movement_stops_stream(self):
        for part,index,change in ((LEFT,0,.02),(TORSO,0,.004),
                                  (TORSO,2,.02),(CHASSIS,0,.004),(CHASSIS,2,.02)):
            with self.subTest(part=part,index=index):
                c=self.setup_console()
                self.after_send=lambda:self.other[part].__setitem__(index,self.other[part][index]+change)
                with self.assertRaisesRegex(RuntimeError,'停止继续下发'):
                    self.run_motion(c,'move x .01')
                self.assertLess(self.now,.06)
                self.assertLess(len(self.calls),16)

    def test_incomplete_other_state_rejected_before_first_send(self):
        c=self.setup_console()
        c.bot.get_current_joints_position=lambda **kw:[]
        with self.assertRaises(RuntimeError):self.run_motion(c,'move x .01')
        self.assertEqual(self.calls,[])

    def test_session_loss_aborts_without_retry(self):
        c=self.setup_console()
        self.after_send=lambda:setattr(self,'healthy',False)
        with self.assertRaisesRegex(RuntimeError,'会话中断'):
            self.run_motion(c,'move x .01')
        self.assertEqual(len(self.calls),1)

    def test_control_loss_before_or_during_stream_rejected(self):
        c=self.setup_console()
        self.control=False
        with self.assertRaises(RuntimeError):self.run_motion(c,'move x .01')
        self.assertEqual(self.calls,[])
        self.control=True
        self.after_send=lambda:setattr(self,'control',False)
        with self.assertRaisesRegex(RuntimeError,'控制权已丢失'):
            self.run_motion(c,'move x .01')
        self.assertLess(len(self.calls),16)

    def test_no_arrival_is_not_reported_as_success(self):
        c=self.setup_console()
        self.track=False
        with self.assertRaisesRegex(RuntimeError,'尚未到达'):
            self.run_motion(c,'move x .01')

    def test_slow_loop_uses_elapsed_time_not_frame_count(self):
        c=self.setup_console()
        def slow_sleep():self.now+=.37
        c.bot.rate=lambda freq:types.SimpleNamespace(sleep=slow_sleep)
        self.run_motion(c,'move x .01')
        self.assertAlmostEqual(self.calls[-1]['cartesian_pose'][0][0],.412)
        self.assertLess(len(self.calls),20)
        self.assertGreaterEqual(self.now,4.)

    def test_send_error_ends_session_path(self):
        c=self.setup_console()
        def fail(**kw):raise ValueError('invalid command')
        c.bot.set_cartesian_pose=fail
        with self.assertRaisesRegex(RuntimeError,'笛卡尔下发中断'):
            self.run_motion(c,'move x .01')

    def test_release_all_then_acquire_right_only(self):
        events=[]
        bot=types.SimpleNamespace(
            release_control=lambda:events.append('release_all') or True,
            acquire_control=lambda **kw:events.append(kw) or {'granted':True})
        prepare_control(bot,False)
        self.assertEqual(events,['release_all'])
        events.clear()
        prepare_control(bot,True)
        self.assertEqual(events[0],'release_all')
        self.assertEqual(events[1]['objects'],[RIGHT])
        bot.acquire_control=lambda **kw:{'granted':False}
        with self.assertRaises(RuntimeError):prepare_control(bot,True)

    def test_calls_match_sdk_313_and_no_joint_or_home_dispatch(self):
        source=Path('/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/client.py')
        if not source.exists():self.skipTest('3.1.3 source unavailable')
        cls=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.ClassDef))
        sig={n.name:{a.arg for a in n.args.args} for n in cls.body if isinstance(n,ast.FunctionDef)}
        script=Path(__file__).resolve().parents[1]/'eef_console.py'
        tree=ast.parse(script.read_text())
        for call in ast.walk(tree):
            if isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and ast.unparse(call.func.value) in ('self.bot','bot'):
                self.assertIn(call.func.attr,sig)
                self.assertNotIn(call.func.attr,('get_inverse_kinematics','move_joints_position',
                                                'set_joints_position','move_to_home','set_wbc_collision_avoidance'))
                self.assertTrue({k.arg for k in call.keywords}<=sig[call.func.attr])


class InterpolationTests(unittest.TestCase):
    def test_slerp_handles_opposite_sign_and_large_angle(self):
        start=[0,0,0,0,0,0,1]
        same=[1,0,0,0,0,0,-1]
        middle=interpolate_pose(start,same,.5)
        self.assertAlmostEqual(middle[0],.5)
        self.assertEqual(angle_between(middle[3:],start[3:]),0.)
        end=[0,0,0]+rotation_delta([0,0,math.pi/2])
        middle=interpolate_pose(start,end,.5)
        self.assertLess(angle_between(middle[3:],rotation_delta([0,0,math.pi/4])),1e-7)
        self.assertEqual(interpolate_pose(start,end,0),start)
        self.assertEqual(interpolate_pose(start,end,1),end)


if __name__=='__main__': unittest.main()
