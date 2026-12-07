#!/usr/bin/env python3
"""T1 right-arm EEF console for SDK 3.1.3.

Uses example 108's desired-pose / set_cartesian_pose / WBC control path.
Default preview mode; --execute enables a 250 Hz Cartesian command stream.
Reads actual right-arm pose in chassis separately from the command baseline.
"""
import argparse
import json
import math
import os
import shlex
import sys
import time

REVISION = "right-cartesian-v4"
RIGHT = "astribot_arm_right"
TORSO = "astribot_torso"
LEFT = "astribot_arm_left"
CHASSIS = "astribot_chassis"
GUARDED_PARTS = (LEFT, TORSO, CHASSIS)
GUARD_INTERVAL = 0.05

HELP = """命令（固定右臂；长度 m，角度 rad）：
  pose                    右臂 chassis 实际 pose / desired / 跟踪误差
  move x 0.1              沿底盘 +X 平移 0.1 m（y、z 同理）
  move [0.01, 0, -0.02]    沿底盘 XYZ 同时平移
  rot yaw 0.1             绕底盘 +Z 按右手规则转 0.1 rad
  rot roll 0.1            绕底盘 +X；pitch 为底盘 +Y
  rot [0, 0, 0.1]         固定底盘轴增量 Rz(yaw) Ry(pitch) Rx(roll)
  duration 3              设置每次动作的最短规划时长（s）
  help / quit             帮助 / 退出（不发送回原位指令）
pose 格式：[x, y, z, qx, qy, qz, qw]。
与 108 一样，从右臂 desired pose 计算增量目标，current 为实际反馈。
仅指定右臂目标，set_cartesian_pose + WBC=True；保留 SDK 的 torso 保持目标。
WBC 保持不是非右臂关节硬锁；检测到左臂、腰或底盘变化超阈值会结束会话。
"""


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError('必须是有限正数')
    return number


def quaternion(values):
    if len(values) != 4 or not all(math.isfinite(v) for v in values):
        raise ValueError('四元数必须是 4 个有限数')
    norm = math.sqrt(sum(v*v for v in values))
    if norm < 1e-12 or abs(norm - 1) > 0.01:
        raise ValueError('状态四元数无效或未归一化')
    return [v/norm for v in values]


def valid_pose(values):
    if len(values) != 7 or not all(math.isfinite(v) for v in values):
        raise ValueError('pose 必须是 7 个有限数')
    return list(values[:3]) + quaternion(values[3:])


def multiply(a, b):
    x,y,z,w = a
    X,Y,Z,W = b
    return [w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X,
            w*Z+x*Y-y*X+z*W, w*W-x*X-y*Y-z*Z]


def rotation_delta(rpy):
    roll,pitch,yaw = rpy
    qx = [math.sin(roll/2),0,0,math.cos(roll/2)]
    qy = [0,math.sin(pitch/2),0,math.cos(pitch/2)]
    qz = [0,0,math.sin(yaw/2),math.cos(yaw/2)]
    return quaternion(multiply(qz, multiply(qy, qx)))


def angle_between(a, b):
    a,b = quaternion(a),quaternion(b)
    dot = min(1., max(0., abs(sum(x*y for x,y in zip(a,b)))))
    return 2*math.acos(dot)


def parse_command(line):
    """Return (verb, payload); strict grammar, no eval or Python expressions."""
    parts = line.strip().split(maxsplit=1)
    if not parts:
        return 'empty', None
    verb = parts[0].lower()
    rest = parts[1].strip() if len(parts) == 2 else ''
    if verb in ('pose','help','quit','exit'):
        if rest:
            raise ValueError(f'{verb} 不接受参数')
        return verb, None
    if verb == 'arm':
        if rest != 'right':
            raise ValueError('本程序固定控制右臂，不允许切换左臂')
        return verb, rest
    if verb == 'duration':
        try:
            value = positive(rest)
        except (ValueError, argparse.ArgumentTypeError):
            raise ValueError('duration 必须是有限正秒数') from None
        return verb, value
    if verb not in ('move','rot'):
        raise ValueError('未知命令；输入 help 查看用法')
    axes = ('x','y','z') if verb == 'move' else ('roll','pitch','yaw')
    if rest.startswith('['):
        values = json.loads(rest)
        if (not isinstance(values,list) or len(values) != 3
                or any(isinstance(v,bool) or not isinstance(v,(int,float)) for v in values)):
            raise ValueError('需要包含 3 个数的 JSON 数组')
        values = list(map(float, values))
    else:
        fields = shlex.split(rest)
        if len(fields) != 2 or fields[0].lower() not in axes:
            raise ValueError(f'使用 {verb} {axes[0]} 数值，或 {verb} [a, b, c]')
        values = [0.,0.,0.]
        values[axes.index(fields[0].lower())] = float(fields[1])
    if not all(math.isfinite(v) for v in values):
        raise ValueError('增量必须是有限数')
    return verb, values


def apply_delta(pose, verb, delta):
    result = valid_pose(pose)
    if verb == 'move':
        result[:3] = [p+d for p,d in zip(result[:3], delta)]
    elif verb == 'rot':
        # Fixed chassis axes: PRE-multiply. Tool-axis rotation would post-multiply.
        result[3:] = quaternion(multiply(rotation_delta(delta), result[3:]))
    else:
        raise ValueError('仅接受 move / rot')
    return result


def joint_vector(values, size, label):
    if len(values) != size or not all(math.isfinite(v) for v in values):
        raise ValueError(f'{label}: 需要 {size} 个有限数')
    return list(values)


def interpolate_pose(start, target, progress):
    """Cubic easing in XYZ and shortest-arc quaternion SLERP."""
    u = min(1., max(0., progress))
    s = u*u*(3-2*u)
    if u == 0:
        return list(start)
    if u == 1:
        return list(target)
    a, b = quaternion(start[3:]), quaternion(target[3:])
    dot = sum(x*y for x,y in zip(a,b))
    if dot < 0:
        b, dot = [-v for v in b], -dot
    dot = min(1., dot)
    if dot > 0.9995:
        q = quaternion([(1-s)*x+s*y for x,y in zip(a,b)])
    else:
        theta = math.acos(dot)
        wa = math.sin((1-s)*theta)/math.sin(theta)
        wb = math.sin(s*theta)/math.sin(theta)
        q = quaternion([wa*x+wb*y for x,y in zip(a,b)])
    return [(1-s)*x+s*y for x,y in zip(start[:3],target[:3])] + q


class Console:
    def __init__(self, bot, args):
        self.bot, self.args = bot, args
        self.arm = 'right'
        self.duration = args.duration
        if (bot.arm_right_name != RIGHT or bot.torso_name != TORSO
                or bot.arm_left_name != LEFT or bot.chassis_name != CHASSIS):
            raise RuntimeError('SDK 部位常量与 T1 部位名称不一致，拒绝运行')

    def read(self):
        # Single explicitly named part: no left/right positional indexing.
        current = self.bot.get_current_cartesian_pose(names=[RIGHT], frame='chassis')
        desired = self.bot.get_desired_cartesian_pose(names=[RIGHT], frame='chassis')
        if len(current) != 1 or len(desired) != 1:
            raise RuntimeError('右臂单部位查询返回长度错误，拒绝猜测部位顺序')
        return valid_pose(current[0]), valid_pose(desired[0])

    def show(self):
        current, desired = self.read()
        print(f'{RIGHT} frame=chassis current: {json.dumps(current)}')
        print(f'{RIGHT} frame=chassis desired: {json.dumps(desired)}')
        print(f'  位置误差 {math.dist(current[:3], desired[:3]):.6f} m，'
              f'姿态误差 {angle_between(current[3:], desired[3:]):.6f} rad')

    def other_joints(self):
        values = self.bot.get_current_joints_position(names=list(GUARDED_PARTS))
        if len(values) != len(GUARDED_PARTS):
            raise RuntimeError('左臂 / torso / chassis 状态不完整，无法监测非右臂运动')
        return {name: joint_vector(q, size, name)
                for name,q,size in zip(GUARDED_PARTS, values, (7,4,3))}

    def check_other_motion(self, baseline):
        now = self.other_joints()
        angular, linear = self.args.max_other_rotation, self.args.max_other_translation
        for name in (LEFT, TORSO):
            # T1 torso joint 1 is prismatic (m); all remaining joints are rad.
            for i,(a,b) in enumerate(zip(now[name], baseline[name])):
                unit, limit = ('m', linear) if name == TORSO and i == 0 else ('rad', angular)
                if abs(a-b) > limit:
                    raise RuntimeError(f'{name} joint_{i+1} 变化 {a-b:+.6f} {unit}，'
                                       f'超过监测阈值 {limit:g} {unit}；停止继续下发')
        xy = math.dist(now[CHASSIS][:2], baseline[CHASSIS][:2])
        yaw = now[CHASSIS][2] - baseline[CHASSIS][2]
        yaw = math.atan2(math.sin(yaw), math.cos(yaw))
        if xy > linear or abs(yaw) > angular:
            raise RuntimeError(f'chassis 变化：XY={xy:.6f} m，yaw={yaw:.6f} rad；停止继续下发')

    def check_session(self):
        if not self.bot.ok() or self.bot.session_state() != 'ready':
            raise RuntimeError('SDK 会话未就绪；停止继续下发，不自动恢复动作')
        if not self.bot.get_control_rights_status().get('has_control', False):
            raise RuntimeError('右臂控制权已丢失；不自动重新申请')

    def stream(self, start, target, seconds):
        self.check_session()
        baseline = self.other_joints()
        # As in 108, use a rate object and a fresh pose list each frame.
        rate = self.bot.rate(self.args.freq)
        begin = time.monotonic()
        next_check = begin
        endpoint_at = None
        while True:
            if not self.bot.ok() or self.bot.session_state() != 'ready':
                raise RuntimeError('SDK 会话中断；停止继续下发')
            now = time.monotonic()
            if now >= next_check:
                self.check_session()
                self.check_other_motion(baseline)
                next_check = time.monotonic() + GUARD_INTERVAL
            elapsed = time.monotonic() - begin
            if elapsed >= seconds:
                command = list(target)
                if endpoint_at is None:
                    endpoint_at = time.monotonic()
            else:
                command = interpolate_pose(start, target, elapsed/seconds)
            self.bot.set_cartesian_pose(
                names=[RIGHT], cartesian_pose=[command],
                use_wbc=True, add_default_torso=True,
            )
            # Keep publishing the endpoint briefly for the SDK's default filter.
            # SDK acceptance and actual arrival are reported separately.
            if endpoint_at is not None and time.monotonic()-endpoint_at >= self.args.hold_time:
                break
            rate.sleep()
        self.check_session()
        self.check_other_motion(baseline)

    def motion(self, verb, delta):
        distance = math.sqrt(sum(v*v for v in delta)) if verb == 'move' else 0.
        angle = sum(abs(v) for v in delta) if verb == 'rot' else 0.
        if distance > self.args.max_translation + 1e-12:
            raise ValueError(f'单次平移范数超过 {self.args.max_translation} m')
        if angle > self.args.max_rotation + 1e-12:
            raise ValueError(f'单次旋转增量超过 {self.args.max_rotation} rad')
        if distance == 0 and angle == 0:
            print('零增量，不下发指令。')
            return
        current, desired = self.read()
        if (math.dist(current[:3], desired[:3]) > self.args.max_start_error
                or angle_between(current[3:], desired[3:]) > self.args.max_start_angle):
            raise ValueError('右臂尚未跟上期望位姿；输入 pose 检查')
        # 108 takes desired as its command baseline. Actual remains feedback.
        target = apply_delta(desired, verb, delta)
        # Keep the quaternion representation continuous as well as the rotation.
        if sum(a*b for a,b in zip(desired[3:],target[3:])) < 0:
            target[3:] = [-v for v in target[3:]]
        print(f'{RIGHT} chassis current: {json.dumps(current)}')
        print(f'{RIGHT} chassis start (desired): {json.dumps(desired)}')
        print(f'{RIGHT} chassis target: {json.dumps(target)}')
        # Cubic easing has a peak derivative of 1.5.
        seconds = max(self.duration, 1.5*distance/0.03, 1.5*angle/0.15)
        print(f'CARTESIAN COMMAND names={[RIGHT]} duration={seconds:.2f} s '
              f'freq={self.args.freq:g} Hz hold={self.args.hold_time:g} s '
              'use_wbc=True add_default_torso=True（SDK 腰部保持目标）')
        if not self.args.execute:
            print('PREVIEW：未下发；重启时加 --execute 才允许运动。')
            return
        try:
            self.stream(desired, target, seconds)
        except ValueError as exc:
            # Once streaming starts, even a validation error must end the session.
            raise RuntimeError(f'笛卡尔下发中断：{exc}') from exc
        actual, final_desired = self.read()
        pos_error = math.dist(actual[:3], target[:3])
        rot_error = angle_between(actual[3:], target[3:])
        print(f'{RIGHT} frame=chassis current: {json.dumps(actual)}')
        print(f'{RIGHT} frame=chassis desired: {json.dumps(final_desired)}')
        print(f'指令流已结束；实际相对本次 target：位置误差 {pos_error:.6f} m，'
              f'姿态误差 {rot_error:.6f} rad。')
        if pos_error > 0.005 or rot_error > 0.03:
            raise RuntimeError('实际反馈尚未到达本次目标（5 mm / 0.03 rad）；结束会话，不自动重试')

    def handle(self, line):
        verb, payload = parse_command(line)
        if verb in ('quit','exit'):
            return False
        if verb == 'help':
            print(HELP)
        elif verb in ('pose','arm'):
            self.show()
        elif verb == 'duration':
            self.duration = payload
            print(f'最短规划时长：{payload:g} s')
        elif verb in ('move','rot'):
            self.motion(verb,payload)
        return True


def prepare_control(bot, execute):
    # 3.1.3 __init__ acquires all parts. Drop that lease BEFORE any console action.
    if not bot.release_control():
        raise RuntimeError('无法释放初始化控制权，拒绝运行')
    if execute:
        result = bot.acquire_control(objects=[RIGHT], reason='T1 right Cartesian EEF console')
        if not isinstance(result,dict) or not result.get('granted'):
            raise RuntimeError('未获得右臂专用控制权，拒绝执行')


def parser():
    p = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--arm',choices=('right',),default='right',help='固定右臂')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--execute',action='store_true',help='允许发送右臂笛卡尔目标（默认仅预览）')
    mode.add_argument('--dry-run',action='store_true',help='只读状态、预览 EEF 目标，不下发运动（默认）')
    for option,default in [('duration',3.),('max-translation',.2),('max-rotation',.5),
                           ('max-start-error',.02),('max-start-angle',.1),('freq',250.),
                           ('hold-time',1.),('max-other-rotation',.01),('max-other-translation',.003)]:
        p.add_argument('--'+option,type=positive,default=default)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    # Set BEFORE importing the native SDK. Do not silently initialize as default S1.
    existing = os.environ.get('ROBOT_TYPE','T1').upper()
    if existing != 'T1':
        print(f'ROBOT_TYPE={existing}，本程序用于 T1；请先设置 ROBOT_TYPE=T1。',file=sys.stderr)
        return 2
    os.environ['ROBOT_TYPE'] = 'T1'
    from astribot_sdk import Astribot
    bot = Astribot(node_name='t1_eef_console',freq=args.freq)
    try:
        print(f'REVISION={REVISION} FILE={os.path.realpath(__file__)} PID={os.getpid()}')
        prepare_control(bot,args.execute)
        console = Console(bot,args)
        print(HELP)
        print('模式：'+('右臂目标 / WBC 执行' if args.execute else 'PREVIEW（默认，不下发运动）'))
        print('已释放构造时的控制权；执行模式只申请右臂。退出不发回原位指令。')
        console.show()
        while bot.ok():
            try:
                line = input(f'eef[{console.arm}, chassis]> ')
            except EOFError:
                break
            try:
                if not console.handle(line):
                    break
            except ValueError as exc:
                print(f'未完成：{exc}',file=sys.stderr)
            except Exception as exc:
                # A controller error may occur after partial motion. Never retry.
                print(f'控制/状态异常，结束会话，不自动重试：{exc}',file=sys.stderr)
                return 1
    except KeyboardInterrupt:
        print('\n已中断；关闭会话。中断客户端不等于硬件急停。')
    finally:
        bot.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
