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
File: 308-localization_map.py
Brief: Example code for Astribot Robotics.
       List available maps, apply one, start automatic relocalization,
       and read back the current pose via AstribotNav.

This example only exercises the localization/map side of AstribotNav; it
does not activate navigation. Use activate_localization()/
deactivate_localization() directly for mapping-only or relocalization-only
workflows that don't need the navigation planner running.

Setup note:
  - Requires meta.localization to be reachable via the supervisor on the
    robot, with at least one map already saved.
"""

import time

from astribot_sdk import AstribotNav


def main():
    nav = AstribotNav()

    if not nav.activate_localization():
        print("Failed to activate localization, check supervisor + meta.localization")
        return

    maps = nav.list_maps()
    print(f"Available maps: {maps}")

    map_names = maps.get("maps", [])
    if not map_names:
        print("No maps available, aborting")
        nav.deactivate_localization()
        return

    map_name = map_names[0]
    print(f"Applying map: {map_name}")
    apply_result = nav.apply_map(map_name)
    print(f"apply_map result: {apply_result}")

    print("Starting automatic relocalization...")
    reloc_result = nav.start_localization_auto()
    print(f"start_localization_auto result: {reloc_result}")

    print("Waiting for a fresh pose (timeout=15s)...")
    deadline = time.monotonic() + 15.0
    pose = None
    while time.monotonic() < deadline:
        pose = nav.get_pose()
        if pose.get("success") and not pose.get("is_stale", True):
            break
        time.sleep(0.5)

    print(f"Final pose: {pose}")
    print(f"Localization status: {nav.get_localization_status()}")

    nav.stop_mapping()  # single exit call back to idle, also stops localization mode
    nav.deactivate_localization()
    nav.shutdown()


if __name__ == "__main__":
    main()
