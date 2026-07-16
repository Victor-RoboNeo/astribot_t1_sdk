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
File: 102_get_cartesian_states.py
Brief: Print two sets of Cartesian poses
       include current (world frame) and desired (chassis frame).

Overview
========
1. current pose of each main part in **world** frame
2. desired pose in **chassis** frame

Key Points
----------
* Units: position m, quaternion [qx qy qz qw]

Example Output
--------------
.. code-block:: text

   Astribot parts' name       x(m)    y(m)    z(m)   qx     qy     qz     qw
   ---------------------------------------------------------------------------
   astribot_torso           +0.000  +0.000  +1.300 +0.000 +0.000 +0.000 +1.000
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
    astribot = Astribot(node_name="example102")
    astribot.release_control()
    current_cartesian_pose = astribot.get_current_cartesian_pose(frame=astribot.world_frame_name)
    desired_cartesian_pose = astribot.get_desired_cartesian_pose(frame=astribot.chassis_frame_name)

    # Units: position m, quaternion [qx qy qz qw]; each row is [x y z qx qy qz qw]
    names = astribot.whole_body_names
    print("\n" + format_result_dict(
        "current pose - world frame", names, current_cartesian_pose))
    print("\n" + format_result_dict(
        "desired pose - chassis frame", names, desired_cartesian_pose))

    pose = astribot.get_desired_cartesian_pose(names=[astribot.arm_left_name])
    print(f"Current desired cartesian pose of {astribot.arm_left_name}: {pose[0]}")

    astribot.logger.info("Example 102 finished")