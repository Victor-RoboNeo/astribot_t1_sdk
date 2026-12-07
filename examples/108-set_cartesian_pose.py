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
from scipy.spatial.transform import Rotation as R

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

    names = [astribot.arm_right_name]
    init_pose = astribot.get_desired_cartesian_pose(names=names)

    t = 0.0
    while astribot.ok():
        command_list = copy.deepcopy(init_pose)
        command_list[0][1] = init_pose[0][1] + 0.1 * np.sin(t)
        command_list[1][1] = init_pose[1][1] - 0.1 * np.sin(t)
        # quaternion = init_pose[0][3:7]
        # 一共2pi时间，我们总共对应pi/3的sin角度，按照t缓慢变化，从初始位置
        # angle = np.sin(t / 3 / 2)
        # rotation = R.from_quat(quaternion) @ R.from_euler('z', angle)
        # new_quaternion = rotation.as_quat() 
        # if np.dot(new_quaternion, quaternion) < 0.0:
        #     new_quaternion = -new_quaternion 
        # command_list[0][3:7] = new_quaternion
        astribot.set_cartesian_pose(names, command_list,use_wbc=True)
        print(f"command_list: {command_list}")
        t += dt
        if t > 2 * np.pi:
            break
        rate.sleep()

    astribot.logger.info("Example 108 finished")
