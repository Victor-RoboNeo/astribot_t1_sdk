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
File: 310-stitch_images.py
Brief: Stitch head + left/right wrist camera images into a single view.

Overview
========
1. Create AstribotCamera and wait for frames
2. Continuously stitch head + wrist images and display

Key Points
----------
* Uses AstribotCamera.get_color() for frame access
* No callback registration needed for simple polling
"""


import cv2
import numpy as np

from astribot_sdk import AstribotCamera, logger

IMAGE_SCALE_PERCENT = 60


def stitch_and_show(cam: AstribotCamera) -> None:
    """Continuously stitch all available camera images and display via OpenCV."""
    while True:
        all_imgs = cam.get_all_color()
        if not all_imgs:
            print("No color frames available yet...")
            if cv2.waitKey(500) & 0xFF == ord("q"):
                break
            continue

        # Resize all to same height for stitching
        target_h = 480
        resized_imgs = []
        for name, img in all_imgs.items():
            h, w = img.shape[:2]
            scale = target_h / h
            new_w = int(w * scale)
            r = cv2.resize(img, (new_w, target_h))
            cv2.putText(r, name, (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            resized_imgs.append(r)

        # Stitch horizontally, wrap to rows of 3
        rows = []
        for i in range(0, len(resized_imgs), 3):
            rows.append(cv2.hconcat(resized_imgs[i:i + 3]))

        if len(rows) > 1:
            max_w = max(r.shape[1] for r in rows)
            padded = []
            for r in rows:
                if r.shape[1] < max_w:
                    pad = np.zeros((r.shape[0], max_w - r.shape[1], 3), dtype=np.uint8)
                    padded.append(cv2.hconcat([r, pad]))
                else:
                    padded.append(r)
            mosaic = cv2.vconcat(padded)
        else:
            mosaic = rows[0]

        w = int(mosaic.shape[1] * IMAGE_SCALE_PERCENT / 100)
        h = int(mosaic.shape[0] * IMAGE_SCALE_PERCENT / 100)
        cv2.imshow("Stitched Image", cv2.resize(mosaic, (w, h)))

        if cv2.waitKey(30) & 0xFF == ord("q"):
            break


if __name__ == "__main__":
    cam = AstribotCamera()

    logger.info("Activating camera...")
    cam.activate_camera()

    logger.info("Waiting for camera data...")
    if not cam.wait_for_frame(timeout=10.0):
        logger.info("Timeout: no camera data received. Is meta_camera running?")
        exit(1)

    logger.info(f"Cameras online: {cam.camera_names()}")

    try:
        stitch_and_show(cam)
    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()
        cam.deactivate_camera()
        logger.info("Example 302 finished")
