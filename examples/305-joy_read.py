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
File: 305-joy_read.py
Brief: Read joystick axes values and button events in real time using AstribotJoy.

Overview
========
1. Connect to meta.joy service via supervisor
2. Activate joy service
3. Poll axes values and button events at 20 Hz
4. Print current axes state and PRESSED / HOLD / DOUBLE_PRESSED events
5. Warn when joy data times out

Key Points
----------
* Uses AstribotJoy for joystick access (not Astribot)
* activate_joy() starts the joy service via supervisor
* get_axes_value_dict() returns axes normalized to Xbox layout with deadzone
* get_all_button_state_dict() returns only non-RELEASED buttons each cycle
* flag_soft_emergency_stop becomes True when data stops arriving
* Supports Xbox-style button names: A B X Y L1 R1 BACK START L3 R3
"""

import sys
import time

from astribot_sdk import AstribotJoy, logger
from astribot_sdk.modules.modules_core.joy_core import ButtonState

if __name__ == "__main__":
    joy = AstribotJoy()

    logger.info("[Info] Activating joy service...")
    joy.activate_joy()

    logger.info("[Info] Connected meta.joy, start reading axes and button values")

    try:
        while True:
            # Axes: normalized [-1, 1] values per stick/trigger
            axes_value_dict = joy.get_axes_value_dict()
            print(f"[Axes] {axes_value_dict}")

            # Buttons: only non-RELEASED buttons are returned each cycle
            button_state_dict = joy.get_all_button_state_dict()
            for button_name, button_state in button_state_dict.items():
                if button_state == ButtonState.PRESSED:
                    print(f"[Button] {button_name} Pressed")
                elif button_state == ButtonState.HOLD:
                    print(f"[Button] {button_name} Hold")
                elif button_state == ButtonState.DOUBLE_PRESSED:
                    print(f"[Button] {button_name} Double Pressed")

            if joy.flag_soft_emergency_stop:
                print("[Warning] Joy data timeout or disconnected")

            time.sleep(0.05)
    except KeyboardInterrupt:
        logger.info("Example 305 finished")
    finally:
        joy.shutdown()
        sys.exit(0)
