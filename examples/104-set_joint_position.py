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
File: 104-set_joint_position.py
Brief: Control the robot to reach the desired joint position in real-time.

Overview
========
1. start a control loop
2. set desired control in each control loop
3. sleep according to the set frequency and then enter the next loop
"""



import copy
import numpy as np
from astribot_sdk import Astribot

if __name__ == '__main__':
    # Connect astribot
    freq = 250.0    # Control frequency of robot (in Hz)
    dt = 1.0 / freq
    astribot = Astribot(freq=freq)

    # Logger is available as astribot.logger
    astribot.logger.set_level("INFO")

    # Create rate object
    rate = astribot.rate(freq)

    astribot.logger.info("Moving to home position")
    astribot.move_to_home()

    names = [astribot.arm_left_name, astribot.arm_right_name]
    init_pose = astribot.get_desired_joints_position(names=names)

    astribot.logger.info("Starting real-time joint position control at %.0f Hz", freq)
    t = 0.0
    while astribot.ok():
        command_list = copy.deepcopy(init_pose)
        command_list[0][3] = init_pose[0][3] + 0.3 * np.sin(t)
        command_list[1][3] = init_pose[1][3] + 0.3 * np.sin(t)
        astribot.set_joints_position(names, command_list)
        t += dt
        if t > 2 * np.pi:
            break
        rate.sleep()

    astribot.logger.info("Example 104 finished")
