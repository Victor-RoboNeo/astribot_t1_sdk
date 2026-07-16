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
File: 100-get_robot_properties.py
Brief: Print some properties of astribot,

Overview
========
1. Print normal info
2. Print dofs of each part of the astribot
3. Print joints position limit of each part of the astribot
4. Print joints velocity limit of each part of the astribot
5. Print joints torque limit of each part of the astribot

Key Points
----------
* Units: joints position 'rad', joints velocity 'rad/s', joints torque 'Nm'

Example Output
--------------
.. code-block:: text

   Astribot parts' name       Astribot parts joint dof
   ---------------------------------------------------
   astribot_torso                      4
"""

from astribot_sdk import Astribot


# Map each body-part name to the Astribot attribute that returns it, so the
# printed dict can be copy-pasted back into code as, e.g.,
# {astribot.torso_name: [...], ...}.
_NAME_TO_ATTR = {
    "astribot_head": "head_name",
    "astribot_torso": "torso_name",
    "astribot_arm_left": "arm_left_name",
    "astribot_arm_right": "arm_right_name",
    "astribot_gripper_left": "effector_left_name",
    "astribot_gripper_right": "effector_right_name",
    "astribot_chassis": "chassis_name",
}

_BANNER_WIDTH = 44


def format_result_dict(title, part_names, values):
    """Format one metric as a copy-pasteable Python dict literal.

    The title is centered in a fixed-width banner so every header line is the
    same length, and each row is ``astribot.<name>_name: [v0, v1, ...],`` so
    the block can be pasted straight into code.

    Args:
        title: Comment header describing the metric and its unit.
        part_names: Body-part names, one per row.
        values: List of per-part value lists.

    Returns:
        A formatted multi-line string.
    """
    header = f" {title} ".center(_BANNER_WIDTH, "=")
    out = [header, "{"]
    for name, vals in zip(part_names, values):
        key = f"astribot.{_NAME_TO_ATTR[name]}" if name in _NAME_TO_ATTR else repr(name)
        formatted = ", ".join(f"{v:.4f}" for v in vals)
        out.append(f"    {key:<28}: [{formatted}],")
    out.append("}")
    return "\n".join(out)


if __name__ == '__main__':
    # Connect astribot
    astribot = Astribot(node_name="example100")
    astribot.get_info()

    names = astribot.whole_body_names

    dofs = astribot.get_dof()
    print("\n" + format_result_dict("degrees of freedom", names, [[d] for d in dofs]))

    # Joint limits: position 'rad', velocity 'rad/s', torque 'Nm'
    upper_limit, lower_limit = astribot.get_joints_position_limit()
    velocity_limit = astribot.get_joints_velocity_limit()
    torque_limit = astribot.get_joints_torque_limit()
    metrics = [
        ("joints position upper limit [rad]", upper_limit),
        ("joints position lower limit [rad]", lower_limit),
        ("joints velocity limit [rad/s]", velocity_limit),
        ("joints torque limit [Nm]", torque_limit),
    ]
    for title, values in metrics:
        print("\n" + format_result_dict(title, names, values))

    astribot.logger.info("Example 100 finished")
