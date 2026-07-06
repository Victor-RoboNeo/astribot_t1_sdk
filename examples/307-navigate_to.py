#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# Copyright (c) 2025, Astribot Co., Ltd.
# All rights reserved.
# License: BSD 3-Clause License
# -----------------------------------------------------------------------------
# Author: Astribot Team
# -----------------------------------------------------------------------------

"""
File: 307-navigate_to.py
Brief: Example code for Astribot Robotics.
       Dispatch a single navigation goal via AstribotNav and wait for it
       to finish.

AstribotNav wraps both meta_astribot_navigation and meta.localization.
Navigation requires a live pose stream from localization on the server
side, so activate_nav() activates localization first, then navigation.
This example assumes a map has already been applied and localization is
already tracking a pose (see 308-localization_map.py for that setup); it
only demonstrates the navigation goal dispatch and status polling.

Setup note:
  - Requires meta_astribot_navigation and meta.localization to be
    reachable via the supervisor on the robot.
"""

import time

from astribot_sdk import AstribotNav


def main():
    nav = AstribotNav()

    if not nav.activate_nav():
        print("Failed to activate navigation, check supervisor + meta_astribot_navigation")
        return

    print("Dispatching goal (x=1.0, y=0.5, yaw=0.0)...")
    result = nav.navigate_to(x=1.0, y=0.5, yaw=0.0, goal_id="demo-goal")
    print(f"navigate_to result: {result}")

    if result.get("status") not in ("accepted", "ok", "success"):
        print("Goal was not accepted, aborting")
        nav.deactivate_nav()
        return

    print("Waiting for navigation to finish (timeout=60s)...")

    def _finished(status: dict) -> bool:
        state = str(status.get("state", "")).upper()
        return state in ("SUCCEEDED", "FAILED", "CANCELED")

    finished = nav.wait_for_status(_finished, timeout=60.0, poll_interval=0.5)

    status = nav.get_navigation_status()
    print(f"Final status: {status}")

    if not finished:
        print("Navigation did not reach a terminal state within timeout, cancelling")
        nav.cancel_navigation()

    time.sleep(0.5)

    nav.deactivate_nav()
    nav.shutdown()


if __name__ == "__main__":
    main()
