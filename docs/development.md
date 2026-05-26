# 二次开发指南

本文档面向已经能跑通 SDK 示例、想在 Astribot 上构建自己应用的开发者。

## SDK 架构概览

```
你的应用 (Python)
    │
    ▼  from astribot_sdk import Astribot
┌─────────────────────────────────┐
│  astribot_sdk  (Python facade)  │   ← 你 import 的部分
└─────────────────────────────────┘
    │  RPC over zenoh / 本地直连
    ▼
┌─────────────────────────────────┐
│  meta_sdk_server  (RK 板上跑)   │   ← 真正控制机器人的进程
└─────────────────────────────────┘
    │
    ▼  ROS2 / 实时驱动协议
┌─────────────────────────────────┐
│  Robot driver / hardware        │
└─────────────────────────────────┘
```

关键点：
- **客户端（你的脚本）和 server（机器人板上）解耦**。你的代码可以在任意联入机器人局域网的 PC 上跑
- **同一台机器人允许多个 client 并发连接**，通过控制权租约协调谁能写指令
- **链路用 zenoh**：自动服务发现，断线自愈，但首次连接需要本机有 `192.168.0.x` 地址

## 公开 API 全景

### 主类 `Astribot`

```python
from astribot_sdk import Astribot
```

按用途分组：

```python
# === 生命周期 ===
bot = Astribot(freq=125.0, node_name="my_app")   # 构造（隐式连 server）
bot.ok()                                          # 主循环条件
bot.shutdown()                                    # 显式关闭

# === 控制权（多客户端协作必看）===
lease_id = bot.acquire_control(names=[...])       # 申请部分或全身的写权限
bot.get_control_rights_status()                   # 当前我有哪些控制权
bot.release_control(lease_id)                     # 释放

# === 状态查询（任何时候都能调）===
bot.get_info()                                    # 概览：机型、各部位 dof
bot.get_dof(names=["astribot_arm_left"])
bot.get_current_joints_position(names=...)
bot.get_current_joints_velocity(names=...)
bot.get_current_joints_torque(names=...)
bot.get_current_cartesian_pose(names=...)

# === 限制查询 ===
bot.get_joints_position_limit(names=...)
bot.get_joints_velocity_limit(names=...)
bot.get_joints_torque_limit(names=...)

# === 运动学 ===
bot.get_forward_kinematics(names, joint_positions)
bot.get_inverse_kinematics(names, target_pose)
bot.get_self_closest_point(names)                  # 自碰撞检测

# === 写指令（需要 acquire_control） ===
bot.move_to_home()                                 # 阻塞，规划到 home 姿态
bot.move_to_pack()                                 # 折叠收纳姿态
bot.move_joints_position(names, positions, duration)
bot.move_joints_waypoints(names, waypoints, durations)
bot.move_cartesian_pose(names, poses, duration)
bot.set_joints_position(names, positions)          # 直接发位置（高频环路用）
bot.set_joints_velocity(names, velocities)
bot.open_effector(names, duration)                 # 末端执行器
bot.close_effector(names, duration)
```

### 模块类（按需 import）

```python
from astribot_sdk import (
    AstribotOps,         # 上电、上驱动、回零位（运维操作）
    AstribotCamera,      # 相机图像
    AstribotAudio,       # 音频
    AstribotJoy,         # 通用手柄
    AstribotMotor,       # 直接电机控制（高级）
    XboxController,      # Xbox 手柄
)
```

每个模块类都自带 `__init__` 文档，看示例 `300-`/`320-` 等更直接。

## 控制权（lease）机制

这是多 client 协作的核心：

- **写指令**（move_*, set_*, open/close_effector）必须先 `acquire_control()`，否则会抛 `ControlNotAcquiredError`
- 一个对象（如 `astribot_arm_left`）**同时只能被一个 client 持有写权**
- 读指令（get_*）任何时候都能调，不需要租约
- Client 进程退出时租约自动释放

典型多用户场景见示例 `401-control_demo_user_a.py` 和 `402-control_demo_user_b.py`。

## 错误处理

SDK 用一组 typed exception 表达不同失败：

| 异常 | 触发条件 | 该怎么处理 |
|---|---|---|
| `DriverUnavailableError` | 驱动心跳丢失，会话 DEGRADED | wait + retry，或 abort |
| `RobotNotReadyError` / `StateError` | 关节状态还没观测到 | 短暂 sleep 后重试 |
| `ControlNotAcquiredError` | 写指令前没拿租约 | 调 `acquire_control()` |
| `ConfigMissingError` | robot_profile.yaml 缺字段 | 检查机器人配置 / 升级 |
| `ServerNotActiveError` | SDK server 还没激活 | 等 server 启动或联系运维 |
| `PlanningError` | 规划失败（不可达、自碰撞等） | 检查目标位姿合法性 |
| `SafetyError` | 安全模块（碰撞检测、限位）异常 | 立即停止 |

全部继承自 `AstribotError`：

```python
from astribot_sdk import (
    AstribotError, DriverUnavailableError, ControlNotAcquiredError,
    StateError, PlanningError, SafetyError,
)

try:
    bot.move_to_home()
except DriverUnavailableError:
    print("driver dropped, will retry in 5s")
    time.sleep(5)
except ControlNotAcquiredError:
    bot.acquire_control()
    bot.move_to_home()
```

> 默认情况下错误打印只有一行 logger.error 输出，不会刷 traceback。开发调试时设 `ASTRIBOT_LOG=1` 环境变量，会同时打出完整 stack trace。

## 写一个简单应用

下面是一个完整骨架，演示典型应用结构：

```python
"""Pick a cup demo."""
import time
import logging
from astribot_sdk import Astribot, DriverUnavailableError, PlanningError

logging.basicConfig(level=logging.INFO)


def main():
    bot = Astribot(node_name="pick_cup_demo")
    bot.acquire_control()                        # 申请整机
    try:
        bot.move_to_home()

        # 视觉模块假设已经给出目标位姿
        target_pose = perceive_cup_pose()        # 你的视觉算法

        try:
            bot.move_cartesian_pose(
                names=["astribot_arm_right"],
                poses=[target_pose],
                duration=3.0,
            )
        except PlanningError as e:
            logging.warning("plan failed: %s; trying via waypoint", e)
            # 退路：分解成两段
            ...

        bot.close_effector(names=["astribot_gripper_right"], duration=1.0)
        bot.move_to_home()
        bot.open_effector(names=["astribot_gripper_right"], duration=1.0)

    except DriverUnavailableError:
        logging.error("driver offline, aborting")
    finally:
        bot.release_control()
        bot.shutdown()


if __name__ == "__main__":
    main()
```

## 控制环路（高频写）

```python
import time

bot = Astribot(node_name="loop")
bot.acquire_control(names=["astribot_arm_left"])
rate = bot.rate(125.0)            # 125 Hz

target = bot.get_current_joints_position(names=["astribot_arm_left"])[0]

while bot.ok():
    target[0] += 0.001            # 微小增量
    bot.set_joints_position(
        names=["astribot_arm_left"],
        positions=[target],
    )
    rate.sleep()
```

注意：
- `set_*` 类是**直发指令**（无规划），适合控制环路；`move_*` 类是阻塞规划运动
- 用 `bot.rate(freq).sleep()` 维持频率，比 `time.sleep()` 准
- 控制频率上限受机器人通信链路决定，125Hz 是稳定档；250Hz 需要确认网络条件

## 日志

```python
from astribot_sdk import logger
logger.set_level("INFO")
logger.info("hello from my app")
```

环境变量：

| 变量 | 作用 |
|---|---|
| `ASTRIBOT_LOG=1` | 开启 verbose（错误带 traceback、SDK 内部 INFO/DEBUG 全开） |

## 进阶话题

### 仿真模式

如果你要在仿真器上做开发，源码层有 `ASTRIBOT_ON_SIMULATION_MODE=1` 环境变量切换。客户拿到的 wheel 默认走真机；仿真包另发。

### 局域网 / 跨机部署

SDK client 可以跑在与机器人同局域网（192.168.0.0/24）的任意一台机器上。多客户端可同时连接，租约系统协调写权限。

### 自定义控制频率

`Astribot(freq=...)` 是 client 端控制环路频率，与机器人内部环路（500Hz/1kHz）无关。改这个不会让机器人跑得更快，只影响你下指令的节奏。

## 还想看什么

- 完整 API 参考：每个公开方法都有 docstring，IDE 里 hover 即可
- 错误码 → 文案对照表：[troubleshooting.md](troubleshooting.md#error-codes)
- 历史变更：[CHANGELOG.md](../CHANGELOG.md)
