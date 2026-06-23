#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File: 402-control_demo_user_b.py
Brief: Control-right demo - User B (teleoperation role).

Run this in Terminal 2 AFTER 401-control_demo_user_a.py is running in Terminal 1.
Follow the on-screen prompts in both terminals to step through 3 scenarios:
  Phase 1: Different body parts (A=left arm, B=right arm) -- no conflict
  Phase 2: Same body part contention (B blocked, A releases, B gets it)
  Phase 3: Priority preemption (B=high preempts A=low)

Requires:
  - meta_sdk_server running (python3 meta_sdk_server/main.py)
  - source env.sh
"""

from astribot_sdk import Astribot

# -- Formatting helpers (ASCII only) ------------------------------------------

def info(msg):
    print(f"\033[36m[User-B] {msg}\033[0m")

def ok(msg):
    print(f"\033[32m[User-B][OK] {msg}\033[0m")

def fail(msg):
    print(f"\033[31m[User-B][FAIL] {msg}\033[0m")

def warn(msg):
    print(f"\033[33m[User-B] {msg}\033[0m")

def wait(msg="Press Enter to continue..."):
    input(f"\033[33m>>> [User-B] {msg}\033[0m")

def sep(title=""):
    print(f"\n\033[35m{'='*60}\033[0m")
    if title:
        print(f"\033[35m  {title}\033[0m")
    print(f"\033[35m{'='*60}\033[0m\n")


# -- Target positions ----------------------------------------------------------

RIGHT_ARM_POS_1 = [-0.1754, -0.4918, 1.4068, 1.5557, 0.8239, 0.2965, -0.0410]
LEFT_ARM_POS_3 = [0.0, -0.6, -1.5, 1.4, -0.7, 0.1, 0.0]
LEFT_ARM_POS_4 = [-0.1, -0.4, -1.0, 1.2, -0.5, 0.3, 0.05]


if __name__ == "__main__":
    bot = Astribot()

    # ==================================================================
    sep("Phase 1: Different Body Parts -- Parallel Control")
    # ==================================================================

    info("User A should already hold LEFT ARM in Terminal 1")
    wait("Press Enter to acquire RIGHT ARM + RIGHT GRIPPER...")
    r = bot.acquire_control(
        objects=["astribot_arm_right", "astribot_gripper_right"],
    )
    if r["granted"]:
        ok(f"Acquired right arm + right gripper (lease={r['lease_id'][:8]}...)")
    else:
        fail("Acquire failed!")
        exit(1)
    lease_phase1 = r["lease_id"]

    wait("Press Enter to move right arm to position 1...")
    bot.move_joints_position(
        names=["astribot_arm_right"],
        commands=[RIGHT_ARM_POS_1],
        duration=3.0,
    )
    ok("Right arm moved to position 1")
    ok("Both arms working independently -- no conflict!")

    warn("Go to Terminal 1: tell User A that Phase 1 is done")
    wait("Press Enter after User A confirms Phase 1...")

    # Release right arm for next phases
    bot.release_control(objects=["astribot_arm_right", "astribot_gripper_right"])
    ok("Right arm released")

    # ==================================================================
    sep("Phase 2: Same Body Part -- Contention")
    # ==================================================================

    info("User A still holds LEFT ARM at normal priority (P2)")
    wait("Press Enter to try acquiring LEFT ARM (same priority P2)...")

    r = bot.acquire_control(objects=["astribot_arm_left"])
    if r["granted"]:
        fail("Acquired left arm -- this should NOT happen (A holds it)!")
    else:
        ok("Acquire BLOCKED as expected (User A holds left arm at same priority)")

    warn("Go to Terminal 1: tell User A to RELEASE left arm")
    wait("After User A releases, press Enter to re-acquire LEFT ARM...")

    r = bot.acquire_control(objects=["astribot_arm_left"])
    if r["granted"]:
        ok(f"Acquired left arm (lease={r['lease_id'][:8]}...)")
    else:
        fail("Acquire failed -- User A should have released!")
        exit(1)
    lease_phase2 = r["lease_id"]

    wait("Press Enter to move left arm (User B now controls it)...")
    bot.move_joints_position(
        names=["astribot_arm_left"],
        commands=[LEFT_ARM_POS_3],
        duration=3.0,
    )
    ok("Left arm moved by User B")

    bot.release_control(objects=["astribot_arm_left"])
    ok("Left arm released")

    warn("Go to Terminal 1: tell User A that Phase 2 is done")
    wait("Press Enter after User A confirms Phase 2...")

    # ==================================================================
    sep("Phase 3: Priority Preemption")
    # ==================================================================

    info("User A should hold LEFT ARM at LOW priority (P3) in Terminal 1")
    wait("Press Enter to acquire LEFT ARM at HIGH priority (P1) -- PREEMPT...")

    r = bot.acquire_control(
        objects=["astribot_arm_left"],
        priority=1,
    )
    if r["granted"]:
        ok(f"PREEMPTED User A! Acquired left arm at HIGH priority (lease={r['lease_id'][:8]}...)")
    else:
        fail("Preemption failed!")
        exit(1)
    lease_phase3 = r["lease_id"]

    wait("Press Enter to move left arm (preemptor)...")
    bot.move_joints_position(
        names=["astribot_arm_left"],
        commands=[LEFT_ARM_POS_4],
        duration=3.0,
    )
    ok("Left arm moved by User B (high priority)")

    warn("Go to Terminal 1: tell User A to try moving (should FAIL)")
    wait("After User A sees rejection, press Enter to release and finish...")

    bot.release_control(objects=["astribot_arm_left"])
    ok("Left arm released")

    sep("Demo Complete")
    info("All 3 phases demonstrated successfully from User B perspective")
    info("  Phase 1: Parallel right arm control -- OK")
    info("  Phase 2: Blocked -> release -> acquire handoff -- OK")
    info("  Phase 3: High priority preemption -- OK")
