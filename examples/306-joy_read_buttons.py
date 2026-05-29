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
File: 321-joy_read_buttons.py
Brief: Read joystick button events in real time using AstribotJoy.

Overview
========
1. Connect to meta.joy service via supervisor
2. Activate joy service
3. Poll button events at 20 Hz
4. Print PRESSED / HOLD / DOUBLE_PRESSED events as they occur
5. Warn when joy data times out

Key Points
----------
* Uses AstribotJoy for joystick access (not Astribot)
* activate_joy() starts the joy service via supervisor
* get_all_button_state_dict() returns only non-RELEASED buttons each cycle
* flag_soft_emergency_stop becomes True when data stops arriving
* Supports Xbox-style button names: A B X Y L1 R1 BACK START L3 R3
"""

import sys
import time

from astribot_sdk import AstribotJoy
from astribot_sdk.modules.modules_core.joy_core import ButtonState

if __name__ == "__main__":
    joy = AstribotJoy()

    print("[Info] Activating joy service...")
    joy.activate_joy()

    print("[Info] Connected meta.joy, start reading button events")

    try:
        while True:
            button_state_dict = joy.get_all_button_state_dict()

            for button_name, button_state in button_state_dict.items():
                if button_state == ButtonState.PRESSED:
                    print(f"[{button_name}] Pressed")
                elif button_state == ButtonState.HOLD:
                    print(f"[{button_name}] Hold")
                elif button_state == ButtonState.DOUBLE_PRESSED:
                    print(f"[{button_name}] Double Pressed")

            if joy.flag_soft_emergency_stop:
                print("[Warning] Joy data timeout or disconnected")

            time.sleep(0.05)
    except KeyboardInterrupt:
        print("\n[Info] Exit")
    finally:
        joy.shutdown()
        sys.exit(0)
