#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File: 401-control_demo_user_a.py
Brief: Control-right demo - User A (VLA / navigation role).

Run this in Terminal 1, then run 402-control_demo_user_b.py in Terminal 2.
Follow the on-screen prompts in both terminals to step through 3 scenarios:
  Phase 1: Different body parts (A=left arm, B=right arm) -- no conflict
  Phase 2: Same body part contention (A holds, B blocked, A releases, B gets it)
  Phase 3: Priority preemption (A=low, B=high preempts A)

Requires:
  - meta_sdk_server running (python3 meta_sdk_server/main.py)
  - source env.sh
"""

from astribot_sdk import Astribot

# -- Formatting helpers (ASCII only) ------------------------------------------

def info(msg):
    print(f"\033[36m[User-A] {msg}\033[0m")

def ok(msg):
    print(f"\033[32m[User-A][OK] {msg}\033[0m")

def fail(msg):
    print(f"\033[31m[User-A][FAIL] {msg}\033[0m")

def warn(msg):
    print(f"\033[33m[User-A] {msg}\033[0m")

def wait(msg="Press Enter to continue..."):
    input(f"\033[33m>>> [User-A] {msg}\033[0m")

def sep(title=""):
    print(f"\n\033[35m{'='*60}\033[0m")
    if title:
        print(f"\033[35m  {title}\033[0m")
    print(f"\033[35m{'='*60}\033[0m\n")


# -- Target positions ----------------------------------------------------------

LEFT_ARM_POS_1 = [0.1754, -0.4918, -1.4068, 1.5557, -0.8239, 0.2965, 0.0410]
LEFT_ARM_POS_2 = [0.3, -0.3, -1.2, 1.3, -0.6, 0.2, 0.0]


if __name__ == "__main__":
    bot = Astribot()

    # ==================================================================
    sep("Phase 1: Different Body Parts -- Parallel Control")
    # ==================================================================

    wait("Press Enter to acquire LEFT ARM + LEFT GRIPPER...")
    r = bot.acquire_control(
        objects=["astribot_arm_left", "astribot_gripper_left"],
    )
    if r["granted"]:
        ok(f"Acquired left arm + left gripper (lease={r['lease_id'][:8]}...)")
    else:
        fail("Acquire failed!")
        exit(1)
    lease_phase1 = r["lease_id"]

    wait("Press Enter to move left arm to position 1...")
    bot.move_joints_position(
        names=["astribot_arm_left"],
        commands=[LEFT_ARM_POS_1],
        duration=3.0,
    )
    ok("Left arm moved to position 1")

    warn("Now go to Terminal 2 and run 402-control_demo_user_b.py")
    warn("User B will acquire RIGHT arm and move it -- no conflict expected")
    wait("After User B finishes Phase 1, press Enter here...")

    info("Phase 1 complete: both arms controlled independently")

    # ==================================================================
    sep("Phase 2: Same Body Part -- Contention")
    # ==================================================================

    info(f"User A still holds LEFT ARM (lease={lease_phase1[:8]}...)")
    warn("Go to Terminal 2: User B will try to acquire LEFT ARM (same priority)")
    warn("Expected: User B will be BLOCKED")
    wait("After User B sees 'BLOCKED', press Enter here to RELEASE left arm...")

    bot.release_control(objects=["astribot_arm_left", "astribot_gripper_left"])
    ok("Left arm RELEASED")

    warn("Go to Terminal 2: User B will acquire left arm now")
    warn("Expected: User B will SUCCEED and move the left arm")
    wait("After User B finishes Phase 2, press Enter here...")

    info("Phase 2 complete: contention resolved by release")

    # ==================================================================
    sep("Phase 3: Priority Preemption")
    # ==================================================================

    wait("Press Enter to acquire LEFT ARM at LOW priority (P3)...")
    r = bot.acquire_control(
        objects=["astribot_arm_left"],
        priority=3,
    )
    if r["granted"]:
        ok(f"Acquired left arm at LOW priority (lease={r['lease_id'][:8]}...)")
    else:
        fail("Acquire failed!")
        exit(1)
    lease_phase3 = r["lease_id"]

    wait("Press Enter to move left arm (low priority)...")
    bot.move_joints_position(
        names=["astribot_arm_left"],
        commands=[LEFT_ARM_POS_1],
        duration=3.0,
    )
    ok("Left arm moved (low priority holder)")

    warn("Go to Terminal 2: User B will acquire LEFT ARM at HIGH priority (P1)")
    warn("Expected: User B PREEMPTS User A")
    wait("After User B preempts and moves the arm, press Enter to try moving...")

    info("Attempting to move left arm (we have been preempted)...")
    try:
        bot.move_joints_position(
            names=["astribot_arm_left"],
            commands=[LEFT_ARM_POS_2],
            duration=2.0,
        )
        fail("Move succeeded -- this should NOT happen after preemption!")
    except Exception as e:
        ok(f"Move correctly REJECTED: {str(e)[:80]}")

    warn("Go to Terminal 2: User B will release and finish")
    wait("Press Enter to finish demo...")

    sep("Demo Complete")
    info("All 3 phases demonstrated successfully")
    info("  Phase 1: Parallel control of different body parts -- OK")
    info("  Phase 2: Same-part contention + release handoff -- OK")
    info("  Phase 3: Priority preemption (high > low) -- OK")
