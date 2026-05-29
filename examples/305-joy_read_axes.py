#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# Copyright (c) 2024, Astribot Co., Ltd.
# All rights reserved.
# License: BSD 3-Clause License
# -----------------------------------------------------------------------------
# Author: Astribot Team
# -----------------------------------------------------------------------------

"""
File: 320-joy_read_axes.py
Brief: Read joystick axes values in real time using AstribotJoy.

Overview
========
1. Connect to meta.joy service via supervisor
2. Activate joy service
3. Poll axes values at 20 Hz
4. Print current axes state each cycle
5. Warn when joy data times out

Key Points
----------
* Uses AstribotJoy for joystick access (not Astribot)
* activate_joy() starts the joy service via supervisor
* flag_soft_emergency_stop becomes True when data stops arriving
* Axes are normalized to Xbox layout with deadzone applied
"""

import sys
import time

from astribot_sdk import AstribotJoy

if __name__ == "__main__":
    joy = AstribotJoy()

    print("[Info] Activating joy service...")
    joy.activate_joy()

    print("[Info] Connected meta.joy, start reading axes values")

    try:
        while True:
            axes_value_dict = joy.get_axes_value_dict()
            print(f"[State] {axes_value_dict}")

            if joy.flag_soft_emergency_stop:
                print("[Warning] Joy data timeout or disconnected")

            time.sleep(0.05)
    except KeyboardInterrupt:
        print("\n[Info] Exit")
    finally:
        joy.shutdown()
        sys.exit(0)
