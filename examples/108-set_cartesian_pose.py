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
File: 108-set_cartesian_pose.py
Brief: Control the robot to reach the desired cartesian pose in real-time.

Overview
========
1. start a control loop
2. set desired control in each control loop
3. sleep according to the set frequency and then enter the next loop

Key Points
----------
* The effector does not have a cartesian pose, use 1D joint position in the move_cartesian_pose function
"""

import copy
import numpy as np
from astribot_sdk import Astribot

if __name__ == '__main__':
    # Connect astribot
    freq = 250.0    # Control frequency of robot (in Hz)
    dt = 1.0 / freq
    astribot = Astribot(node_name="example108", freq=freq)
    astribot.acquire_control(priority=0)

    # Create rate object
    rate = astribot.rate(freq)

    astribot.move_to_home()
    astribot.set_wbc_collision_avoidance(False)

    names = [astribot.arm_left_name, astribot.arm_right_name]
    init_pose = astribot.get_desired_cartesian_pose(names=names)

    t = 0.0
    while astribot.ok():
        command_list = copy.deepcopy(init_pose)
        command_list[0][1] = init_pose[0][1] + 0.1 * np.sin(t)
        command_list[1][1] = init_pose[1][1] - 0.1 * np.sin(t)
        astribot.set_cartesian_pose(names, command_list,use_wbc=True)
        t += dt
        if t > 2 * np.pi:
            break
        rate.sleep()

    astribot.logger.info("Example 108 finished")
