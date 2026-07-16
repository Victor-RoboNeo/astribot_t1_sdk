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
File: 105-set_joint_position_direct.py
Brief: Control the robot to reach the desired joint position in real-time.

Overview
========
1. start a control loop
2. set desired control in each control loop
3. sleep according to the set frequency and then enter the next loop

Key Points
----------
* Different from example104:
    When ontrol_way="direct", use_wbc=False, this is the most direct joint control,
    the user's desired value will be directly sent to the robot joints without any processing.
"""

import copy
import numpy as np
from astribot_sdk import Astribot

if __name__ == '__main__':

    # Connect astribot
    freq = 250.0    # Control frequency of robot (in Hz)
    dt = 1.0 / freq
    astribot = Astribot(node_name="example105", freq=freq)

    # Create rate object
    rate = astribot.rate(freq)

    astribot.move_to_home()

    names = [astribot.arm_left_name, astribot.arm_right_name]
    init_pose = astribot.get_desired_joints_position(names=names)
    
    t = 0.0
    while astribot.ok():
        command_list = copy.deepcopy(init_pose)
        command_list[0][3] = init_pose[0][3] + 0.3 * np.sin(t)
        command_list[1][3] = init_pose[1][3] + 0.3 * np.sin(t)
        astribot.set_joints_position(names, command_list, control_way="direct", use_wbc=False)
        t += dt
        if t > 2 * np.pi:
            break
        rate.sleep()

    astribot.logger.info("Example 105 finished")
