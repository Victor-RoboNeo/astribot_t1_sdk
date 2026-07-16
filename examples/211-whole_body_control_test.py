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
File: 211-whole_body_control_test.py
Brief: Demonstrates whole body control function.

Overview
========
1. start a control loop
2. the current position is used as the expectation, and wbc control is turned on
3. sleep according to the set frequency and then enter the next loop
4. press 'q' to quit the control loop

Key Points
----------
* In this mode, you can try to push the robot's torso. Even if the robot's torso moves for any reason, the arms can still ensure stable end tracking.
"""
import sys
import select
import termios
import tty
from astribot_sdk import Astribot


def q_pressed():
    """Return True if 'q' is waiting on stdin (non-blocking, no Enter needed)."""
    if select.select([sys.stdin], [], [], 0)[0]:
        return sys.stdin.read(1).lower() == "q"
    return False


if __name__ == '__main__':
    # Connect astribot
    freq = 250.0    # Control frequency of robot (in Hz)
    dt = 1.0 / freq
    astribot = Astribot(node_name="example211", freq=freq, remote_wbc=True)

    # Create rate object
    rate = astribot.rate(freq)

    astribot.move_to_home()

    names = [astribot.torso_name, astribot.arm_left_name, astribot.arm_right_name]
    command_list = astribot.get_desired_cartesian_pose(names=names)

    astribot.logger.info("WBC demo started: try gently pushing the torso, the arms "
                         "will keep their end-effectors on target")
    astribot.logger.info("Press 'q' to quit")

    # Put stdin in cbreak mode so a single key press is readable without Enter.
    stdin_fd = sys.stdin.fileno()
    old_term_settings = termios.tcgetattr(stdin_fd)
    try:
        tty.setcbreak(stdin_fd)
        while not astribot.is_shutdown():
            astribot.set_cartesian_pose(names, command_list, control_way="direct", use_wbc=True)

            if q_pressed():
                astribot.logger.info("'q' pressed, stopping whole body control")
                break

            # Use ROS2 rate instead of time.sleep
            rate.sleep()
    finally:
        termios.tcsetattr(stdin_fd, termios.TCSADRAIN, old_term_settings)
        astribot.shutdown()
        astribot.logger.info("Example 211 finished")
