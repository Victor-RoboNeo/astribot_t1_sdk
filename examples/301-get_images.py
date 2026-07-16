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
File: 300-get_images.py
Brief: Get real-time images data from the robot camera using AstribotCamera.

Overview
========
1. Activate camera via supervisor
2. Wait for frames and register a callback
3. Display received images
4. Deactivate camera on exit

Key Points
----------
* Uses AstribotCamera for camera access (not Astribot)
* activate_camera() starts the camera service via supervisor
* deactivate_camera() stops it on exit
"""

import numpy as np

from astribot_sdk import AstribotCamera, logger

cam = None

def image_callback(topic_name, msg, width, height, array: np.ndarray):
    """Callback invoked for each new color frame."""
    parts = topic_name.split("/")
    camera_name = parts[2] if len(parts) > 2 else "unknown"
    print(f"Received image from {camera_name}: {width}x{height}")


if __name__ == "__main__":
    cam = AstribotCamera()

    # Activate camera service (idempotent, skips if already running)
    logger.info("Activating camera...")
    cam.activate_camera()

    logger.info("Waiting for camera data...")
    if not cam.wait_for_frame(timeout=10.0):
        logger.info("Timeout: no camera data received. Is meta_camera running?")
        exit(1)

    logger.info(f"Cameras online: {cam.camera_names()}")
    print(f"Camera info: {cam.get_cameras_info()}")

    # Pick first available camera for callback demo
    target_camera = cam.camera_names()[0]
    logger.info(f"Subscribing to '{target_camera}' color stream...")
    subscriber = cam.register_image_callback(
        target_camera, "color", image_callback, need_decode=True
    )

    input("Press Enter to stop...")
    cam.unregister_callback(subscriber)

    # Deactivate camera service
    cam.deactivate_camera()
    logger.info("Example 301 finished")
