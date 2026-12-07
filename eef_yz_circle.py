#!/usr/bin/env python3
"""Left-arm circle in the horizontal-vertical plane, with the forward axis fixed.

Default reads poses and prints command bounds without sending motion.
SDK 3.1.3 construction still attempts to acquire whole-body control. Motion requires both ``--move`` and typing ``yes``.

The command uses the same pair as examples/108-set_cartesian_pose.py:
``get_desired_cartesian_pose(frame="chassis")``, then
``set_cartesian_pose(..., use_wbc=True)``. Every sample is that desired pose
plus a y/z offset of at most 2 cm. x and the quaternion are copied unchanged.
Coordinates are chassis-relative, not world-relative. WBC can move the torso;
these Cartesian bounds do not bound all joint motion.
The right arm is held on its own desired pose. This script never calls
``move_to_home`` or ``move_cartesian_waypoints``.
"""

import argparse
import math
import sys
import time


RADIUS_M = 0.02
FREQ_HZ = 250.0
HOLD_S = 1.0
MOVE_OUT_S = 2.0
CIRCLE_S = 16.0
MOVE_BACK_S = 2.0
MAX_START_POS_ERR_M = 0.015
MIN_QUAT_ALIGN = 0.999


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--move",
        action="store_true",
        help="send the circle; without this flag the script only prints",
    )
    return parser.parse_args()


def finite_pose(pose):
    return (len(pose) == 7 and all(math.isfinite(value) for value in pose)
            and abs(sum(v * v for v in pose[3:]) - 1.0) < 1e-3)


def position_error(left, right):
    return math.dist(left[:3], right[:3])


def quat_align(left, right):
    norm = math.sqrt(sum(a*a for a in left[3:]) * sum(b*b for b in right[3:]))
    return abs(sum(a * b for a, b in zip(left[3:], right[3:]))) / norm if norm else 0.0


def smoothstep(t):
    t = min(1.0, max(0.0, t))
    return t*t*t*(10.0 - 15.0*t + 6.0*t*t)


def radius_and_theta(elapsed, total_s):
    """Stay on the desired pose, grow to the rim, circle once, then return."""
    elapsed = min(max(elapsed, 0.0), total_s)
    if elapsed < HOLD_S:
        return 0.0, 0.0
    elapsed -= HOLD_S
    if elapsed < MOVE_OUT_S:
        return RADIUS_M * smoothstep(elapsed / MOVE_OUT_S), 0.0
    elapsed -= MOVE_OUT_S
    if elapsed < CIRCLE_S:
        return RADIUS_M, 2.0 * math.pi * smoothstep(elapsed / CIRCLE_S)
    elapsed -= CIRCLE_S
    if elapsed < MOVE_BACK_S:
        return RADIUS_M * (1.0 - smoothstep(elapsed / MOVE_BACK_S)), 2.0 * math.pi
    return 0.0, 0.0


def offset_pose(origin, theta, radius):
    pose = list(origin)
    pose[1] = origin[1] + radius * math.cos(theta)
    pose[2] = origin[2] + radius * math.sin(theta)
    return pose


def command_is_bounded(origin, pose):
    if not finite_pose(pose):
        return False
    if abs(pose[0] - origin[0]) > 1e-9:
        return False
    if list(origin[3:]) != list(pose[3:]):
        return False
    dy = pose[1] - origin[1]
    dz = pose[2] - origin[2]
    return math.hypot(dy, dz) <= RADIUS_M + 1e-9


def main():
    args = parse_args()
    from astribot_sdk import Astribot

    bot = Astribot(node_name="eef_yz_circle_safe", freq=FREQ_HZ)
    names = [bot.arm_left_name, bot.arm_right_name]
    left_origin = None
    right_origin = None
    try:
        desired = bot.get_desired_cartesian_pose(names=names, frame="chassis")
        current = bot.get_current_cartesian_pose(names=names, frame="chassis")
        if len(desired) != 2 or len(current) != 2:
            raise ValueError("incomplete arm state")
        left_origin = list(desired[0])
        right_origin = list(desired[1])
        left_current = list(current[0])
        if not finite_pose(left_origin) or not finite_pose(right_origin):
            print("abort: desired pose is not finite")
            return 1
        if not finite_pose(left_current) or not finite_pose(current[1]):
            print("abort: current pose is not finite")
            return 1

        start_error = position_error(left_origin, left_current)
        start_align = quat_align(left_origin, left_current)
        print("desired_left", [round(v, 5) for v in left_origin])
        print("current_left", [round(v, 5) for v in left_current])
        print(f"left_position_error_m {start_error:.5f}")
        print(f"left_quaternion_align {start_align:.6f}")
        print(
            "command_bounds_m",
            {
                "x": [left_origin[0], left_origin[0]],
                "y": [left_origin[1] - RADIUS_M, left_origin[1] + RADIUS_M],
                "z": [left_origin[2] - RADIUS_M, left_origin[2] + RADIUS_M],
                "radius": RADIUS_M,
            },
        )

        for wanted, measured in zip(desired, current):
            if (position_error(wanted, measured) > MAX_START_POS_ERR_M
                    or quat_align(wanted, measured) < MIN_QUAT_ALIGN):
                print("abort: an arm is not settled on its desired chassis pose")
                return 1

        if not args.move:
            print("dry run only; no command sent. Re-run with --move and type yes.")
            return 0

        print("Type yes to send the 2 cm circle. Anything else cancels.")
        if input().strip() != "yes":
            print("cancelled; no command sent")
            return 0

        # The user may have waited at the prompt: validate both arms again.
        current = bot.get_current_cartesian_pose(names=names, frame="chassis")
        desired_now = bot.get_desired_cartesian_pose(names=names, frame="chassis")
        for before, measured, wanted in zip(desired, current, desired_now):
            if any(not finite_pose(p) or position_error(before, p) > MAX_START_POS_ERR_M
                   or quat_align(before, p) < MIN_QUAT_ALIGN for p in (measured, wanted)):
                print("abort: pose changed while waiting for confirmation")
                return 1
        if len(current) != 2 or len(desired_now) != 2:
            raise ValueError("incomplete arm state")
        total_s = HOLD_S + MOVE_OUT_S + CIRCLE_S + MOVE_BACK_S + HOLD_S
        rate = bot.rate(FREQ_HZ)
        started = time.monotonic()
        while bot.ok():
            elapsed = min(time.monotonic() - started, total_s)
            radius, theta = radius_and_theta(elapsed, total_s)
            left_pose = offset_pose(left_origin, theta, radius)
            if not command_is_bounded(left_origin, left_pose):
                raise ValueError("generated command left the 2 cm bound")
            bot.set_cartesian_pose(
                names,
                [left_pose, list(right_origin)],
                control_way="filter",
                use_wbc=True,
                add_default_torso=True,
            )
            if elapsed >= total_s:
                break
            rate.sleep()
        print("circle stream ended")
        return 0
    finally:
        bot.shutdown()  # Releases leases too; never send motion during cleanup.


if __name__ == "__main__":
    sys.exit(main())
