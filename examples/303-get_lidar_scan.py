#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# Copyright (c) 2025, Astribot Co., Ltd.
# All rights reserved.
# License: BSD 3-Clause License
# -----------------------------------------------------------------------------
# Author: Astribot Team
# -----------------------------------------------------------------------------

"""
File: 301-get_lidar_scan.py
Brief: Example code for Astribot Robotics.
       Get real-time LiDAR point clouds and IMU samples via AstribotLidar.

The new AstribotLidar interface wraps both control plane (activate /
deactivate via supervisor) and data plane (ROS2 PointCloud2 or livox
CustomMsg subscription) into a single API. The SDK hosts its own rclpy
node + spin thread internally, so the user does not need rclpy.init() or
a custom Node subclass.

Two access patterns are demonstrated:
  1. callback mode -- register_pointcloud_callback / register_imu_callback
  2. polling mode  -- get_latest_pointcloud / get_latest_imu

Setup note:
  - When the server's xfer_format=1 (livox CustomMsg, default for the
    meta_lidar_driver), the client must have livox_ros_driver2 sourced:
        source /opt/ros/humble/setup.bash
        source ~/ws_livox_msgs/install/setup.bash
  - When xfer_format=0 (PointCloud2), only ROS2 humble desktop is needed.
"""

import threading
import time

from astribot_sdk import AstribotLidar, logger


class LidarStatistics:
    """Track LiDAR frame statistics for printing."""

    def __init__(self) -> None:
        self.frame_count = 0
        self.first_frame_points = 0
        self.last_print_time = time.time()
        self.lock = threading.Lock()
        self.is_first_frame = True

    def update(self, point_count: int) -> None:
        with self.lock:
            self.frame_count += 1
            if self.is_first_frame:
                self.first_frame_points = point_count
                self.is_first_frame = False

    def print_and_reset(self) -> None:
        with self.lock:
            current_time = time.time()
            if current_time - self.last_print_time >= 1.0:
                print(
                    f"[LiDAR Stats] FPS: {self.frame_count}, "
                    f"First frame points: {self.first_frame_points}"
                )
                self.frame_count = 0
                self.first_frame_points = 0
                self.is_first_frame = True
                self.last_print_time = current_time


pcd_stats = LidarStatistics()


def on_pointcloud(lidar_name, msg, points):
    """Callback fired by AstribotLidar on each PCD frame.

    Parameters
    ----------
    lidar_name : str
        e.g. "front" / "back".
    msg : ROS2 message
        Raw sensor_msgs/PointCloud2 or livox CustomMsg, depending on
        server xfer_format. Available for users who need fields not
        included in the decoded ndarray.
    points : numpy.ndarray
        (N, 4) float32 [x, y, z, intensity_or_reflectivity].
    """
    pcd_stats.update(points.shape[0])
    pcd_stats.print_and_reset()


def on_imu(lidar_name, msg, imu):
    """Callback fired on each IMU sample (~200 Hz).

    Parameters
    ----------
    imu : dict
        Keys: stamp, orientation (x,y,z,w), angular_velocity (x,y,z),
        linear_acceleration (x,y,z).
    """
    # Print sparingly so we don't drown the console at IMU rate.
    if int(imu["stamp"] * 2) % 4 == 0:
        ax, ay, az = imu["linear_acceleration"]
        print(
            f"[IMU {lidar_name}] |a|={(ax*ax+ay*ay+az*az)**0.5:.2f} m/s^2"
        )


def main():
    lidar = AstribotLidar()

    # Activate the lidar meta on the server side. Server-side
    # configuration (xfer_format, ip_topic_map, frequency, etc.) is
    # decided entirely by the meta -- the SDK passes no parameters.
    if not lidar.activate_lidar():
        logger.info("Failed to activate lidar, check supervisor + meta_lidar_driver")
        return

    print("Lidar info from server:")
    for k, v in lidar.get_lidars_info().items():
        print(f"  {k}: {v}")

    # Register callbacks for the front lidar. The first call lazily
    # starts the SDK rclpy node + daemon spin thread and creates the
    # subscription.
    pcd_handle = lidar.register_pointcloud_callback("front", on_pointcloud)
    imu_handle = lidar.register_imu_callback("front", on_imu)

    logger.info("Waiting for first frame (timeout=10s)...")
    if not lidar.wait_for_first_pointcloud("front", timeout=10.0):
        logger.info("No PCD frame within 10s. Is the lidar online?")
        lidar.deactivate_lidar()
        return

    # Polling pattern -- pull the latest cached frame whenever you want.
    pcd = lidar.get_latest_pointcloud("front")
    print(
        f"Latest PCD: shape={pcd.shape}, dtype={pcd.dtype}, "
        f"x range=[{pcd[:,0].min():.2f}, {pcd[:,0].max():.2f}]"
    )

    # Run for ~10s and let the callbacks print stats.
    logger.info("Streaming for 10s (Ctrl+C to stop)...")
    try:
        time.sleep(10.0)
    except KeyboardInterrupt:
        pass

    print(
        f"Total PCD frames: {lidar.frame_count}, "
        f"IMU samples: {lidar.imu_count}"
    )

    # Cleanup.
    lidar.unregister_pointcloud_callback(pcd_handle)
    lidar.unregister_imu_callback(imu_handle)
    lidar.deactivate_lidar()
    lidar.shutdown()
    logger.info("Example 303 finished")


if __name__ == "__main__":
    main()
