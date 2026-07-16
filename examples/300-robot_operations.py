#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File: 000-robot_operations.py
Brief: Robot operations management - power, driver, and status.

Overview
========
Interactive menu for day-to-day robot operations:
  - Power on/off the robot hardware
  - Activate/deactivate motor drivers
  - Query robot status

These are operational tasks (not motion control) managed through AstribotOps.

Usage:
    source env.sh
    python examples/000-robot_operations.py
"""

from astribot_sdk import AstribotOps, logger


def main():
    ops = AstribotOps()
    print("Astribot Operations Management ready.\n")

    menu = """
[1] Power ON
[2] Power OFF
[3] Activate Driver
[4] Deactivate Driver
[5] Brake Release
[6] Brake Engage
[7] Get Robot Status
[q] Quit
"""

    while True:
        print(menu)
        choice = input("Select: ").strip().lower()

        if choice == "1":
            print("Powering on...")
            result = ops.power_on()
            print(f"Result: {result}")
        elif choice == "2":
            print("Powering off...")
            result = ops.power_off()
            print(f"Result: {result}")
        elif choice == "3":
            print("Activating driver...")
            result = ops.activate_driver()
            print(f"Result: {result}")
        elif choice == "4":
            print("Deactivating driver...")
            result = ops.deactivate_driver()
            print(f"Result: {result}")
        elif choice == "5":
            print("Releasing brake...")
            result = ops.brake_release()
            print(f"Result: {result}")
        elif choice == "6":
            print("Engaging brake...")
            result = ops.brake_engage()
            print(f"Result: {result}")
        elif choice == "7":
            result = ops.get_robot_status()
            print(f"Status: {result}")
        elif choice == "q":
            print("Bye.")
            break
        else:
            print("Invalid input.")

    ops.shutdown()
    logger.info("Example 300 finished")


if __name__ == "__main__":
    main()
