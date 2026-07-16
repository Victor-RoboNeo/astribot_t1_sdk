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
File: 999.stop_robot.py
Brief: Code for Stop Astribot Robotics.
"""

import time
import threading
from astribot_sdk import Astribot

if __name__ == '__main__':
    # Connect astribot
    astribot = Astribot(node_name="example999")

    move_to_home_thread = threading.Thread(target=astribot.move_to_home)
    move_to_home_thread.start()

    time.sleep(3)

    print(astribot.stop_robot())

    time.sleep(3)

    print(astribot.restart_robot())
    astribot.move_to_home(duration=2.0)

    astribot.logger.info("Example 999 finished")
