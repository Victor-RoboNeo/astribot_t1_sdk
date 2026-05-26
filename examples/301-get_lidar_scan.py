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
       Get real-time LiDAR scan data from the robot.
"""

import time
import threading
from astribot_sdk import Astribot
from sensor_msgs.msg import PointCloud2
import rclpy
from rclpy.node import Node


class LidarStatistics:
    """Track LiDAR frame statistics."""

    def __init__(self):
        self.frame_count = 0
        self.first_frame_points = 0
        self.last_print_time = time.time()
        self.lock = threading.Lock()
        self.is_first_frame = True

    def update(self, point_count):
        """Update statistics with new frame data."""
        with self.lock:
            self.frame_count += 1
            if self.is_first_frame:
                self.first_frame_points = point_count
                self.is_first_frame = False

    def print_and_reset(self):
        """Print statistics every second and reset counters."""
        with self.lock:
            current_time = time.time()
            if current_time - self.last_print_time >= 1.0:
                print(f"[LiDAR Stats] FPS: {self.frame_count}, First frame points: {self.first_frame_points}")
                self.frame_count = 0
                self.first_frame_points = 0
                self.is_first_frame = True
                self.last_print_time = current_time


lidar_stats = LidarStatistics()


def pointcloud2_callback(msg):
    """Callback function for PointCloud2 message."""
    # PointCloud2 message contains width field which is the number of points
    point_count = msg.width
    lidar_stats.update(point_count)
    lidar_stats.print_and_reset()


def rospcd2_msg():
    """Initialize and subscribe to LiDAR using PointCloud2 format."""
    lidar_config = {
        'type': 'rospcd2',
    }

    # Deactivate lidar first to make sure the lidar is not activated
    astribot.deactivate_lidar()
    time.sleep(3)

    # Activate lidar
    astribot.activate_lidar(lidar_config)

    # Create a simple node to subscribe to PointCloud2 topics
    class LidarSubscriber(Node):
        def __init__(self):
            super().__init__('lidar_stats_node')
            # Subscribe to both front and back lidar topics
            self.subscription_front = self.create_subscription(
                PointCloud2,
                '/livox/lidar_front',
                pointcloud2_callback,
                10)
            self.subscription_back = self.create_subscription(
                PointCloud2,
                '/livox/lidar_back',
                pointcloud2_callback,
                10)

    # Create subscriber node
    subscriber = LidarSubscriber()

    try:
        rclpy.spin(subscriber)
    except KeyboardInterrupt:
        pass
    finally:
        subscriber.destroy_node()
        astribot.deactivate_lidar()


if __name__ == '__main__':
    astribot = Astribot()

    rospcd2_msg()

    astribot.shutdown()
