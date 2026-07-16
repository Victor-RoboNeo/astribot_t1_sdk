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
File: 101-get_joint_states.py
Brief: Print six sets of Cartesian poses, include current joints position,
       desired joints position, current joints velocity, desired joints velocity,
       current joints torque, desired joints torque.

Overview
========
1. current joints position of each part of the astribot
2. desired joints position of each part of the astribot
3. current joints velocity of each part of the astribot
4. desired joints velocity of each part of the astribot
5. current joints torque of each part of the astribot
6. desired joints torque of each part of the astribot

Key Points
----------
* Units: joints position 'rad', joints velocity 'rad/s', joints torque 'Nm'

Example Output
--------------
.. code-block:: text

   Astribot parts' name  1st joint current position 2nd joint current position 3rd joint current position 4th joint current position 5th joint current position 6th joint current position 7th joint current position"
   --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
   astribot_torso                  +0.000                      +0.000                  +0.000                         +0.000                    +0.000                    +0.000                    +0.000
"""

from astribot_sdk import Astribot


# Map each body-part name to the Astribot attribute that returns it, so the
# printed dict can be copy-pasted back into code as, e.g.,
# {astribot.torso_name: [...], ...} and fed directly to move_joints_position.
_NAME_TO_ATTR = {
    "astribot_head": "head_name",
    "astribot_torso": "torso_name",
    "astribot_arm_left": "arm_left_name",
    "astribot_arm_right": "arm_right_name",
    "astribot_gripper_left": "effector_left_name",
    "astribot_gripper_right": "effector_right_name",
    "astribot_chassis": "chassis_name",
}


def format_result_dict(title, part_names, values):
    """Format one metric as a copy-pasteable Python dict literal.

    Each line is ``astribot.<name>_name: [v0, v1, ...],`` so the block can be
    pasted straight into code and passed to motion APIs like
    ``move_joints_position``.

    Args:
        title: Comment header describing the metric and its unit.
        part_names: Body-part names, one per row.
        values: List of per-part value lists.

    Returns:
        A formatted multi-line string.
    """
    # Center the title in a fixed-width banner so every header line is the
    # same length regardless of title text.
    banner_width = 44
    header = f" {title} ".center(banner_width, "=")
    out = [header, "{"]
    for name, vals in zip(part_names, values):
        key = f"astribot.{_NAME_TO_ATTR[name]}" if name in _NAME_TO_ATTR else repr(name)
        formatted = ", ".join(f"{v:.4f}" for v in vals)
        out.append(f"    {key:<28}: [{formatted}],")
    out.append("}")
    return "\n".join(out)


if __name__ == '__main__':
    # Connect astribot
    astribot = Astribot(node_name="example101")
    names = astribot.whole_body_names

    # Units: position 'rad', velocity 'rad/s', torque 'Nm'
    metrics = [
        ("current joints position [rad]", astribot.get_current_joints_position()),
        ("desired joints position [rad]", astribot.get_desired_joints_position()),
        ("current joints velocity [rad/s]", astribot.get_current_joints_velocity()),
        ("desired joints velocity [rad/s]", astribot.get_desired_joints_velocity()),
        ("current joints torque [Nm]", astribot.get_current_joints_torque()),
        ("desired joints torque [Nm]", astribot.get_desired_joints_torque()),
    ]
    for title, values in metrics:
        print("\n" + format_result_dict(title, names, values))

    astribot.logger.info("Example 101 finished")
