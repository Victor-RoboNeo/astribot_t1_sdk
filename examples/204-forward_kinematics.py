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
File: 204-forward_kinematics.py
Brief: Get forward kinematics result of astribot.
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


def format_result_dict(title, result):
    """Format a name->values result mapping as a copy-pasteable dict literal.

    The title is centered in a fixed-width banner so every header line is the
    same length, and each row is ``astribot.<name>_name: [v0, v1, ...],`` so
    the block can be pasted straight into code.

    Args:
        title: Comment header describing the result and its unit.
        result: Mapping from body-part name to its value list.

    Returns:
        A formatted multi-line string.
    """
    header = f" {title} ".center(_BANNER_WIDTH, "=")
    out = [header, "{"]
    for name, vals in result.items():
        key = f"astribot.{_NAME_TO_ATTR[name]}" if name in _NAME_TO_ATTR else repr(name)
        formatted = ", ".join(f"{v:.4f}" for v in vals)
        out.append(f"    {key:<28}: [{formatted}],")
    out.append("}")
    return "\n".join(out)


if __name__ == '__main__':
    # Connect astribot
    astribot = Astribot(node_name="example204")

    names = [astribot.head_name, astribot.torso_name, astribot.arm_left_name, astribot.arm_right_name]
    joints_position = [[0.5, -0.2],
                       [0.275, -0.55, 0.275, 0.0],
                       [-0.09622, -0.4218, -1.1273, 1.6168, -0.4149, 0.0645,  0.4225],
                       [0.09622, -0.4218,  1.1273, 1.6168,  0.4149, 0.0645, -0.4225]]
    cartesian_pose_result = astribot.get_forward_kinematics(names, joints_position)

    # Result unit: position m, quaternion [qx qy qz qw]; each row is [x y z qx qy qz qw]
    print("\n" + format_result_dict("forward kinematics result", cartesian_pose_result))

    astribot.logger.info("Example 204 finished")
