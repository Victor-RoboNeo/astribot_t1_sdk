# 操作指南

本章只讲"该写什么代码"，不讲"为什么这么设计" —— 后者请看 [Concepts](concepts.md)。完整的方法签名、参数与返回值见在线 API Reference 站点。

## 状态读取

```python
# 关节状态
bot.get_current_joints_position(names=[bot.arm_left_name])
bot.get_current_joints_velocity(names=[bot.arm_left_name])
bot.get_current_joints_torque(names=[bot.arm_left_name])

# 笛卡尔位姿
bot.get_current_cartesian_pose(names=[bot.arm_left_name])

# 限位
bot.get_joints_position_limit(names=[bot.arm_left_name])
bot.get_joints_velocity_limit(names=[bot.arm_left_name])
bot.get_joints_torque_limit(names=[bot.arm_left_name])

# 元信息
bot.get_info()        # 打印整体信息
bot.get_dof(names=[bot.arm_left_name])
```

`names=None` 时取整机所有 part。返回值结构：`List[List[float]]`，外层按 names 顺序，内层是该 part 的多个关节。

## 运动控制

### 关节空间

```python
bot.move_joints_position(
    names=[bot.arm_left_name],
    positions=[[0, -0.5, 0, 1.0, 0, 0.5, 0]],
    duration=2.0,
)

bot.set_joints_position(names=[...], positions=[[...]])    # 直发
bot.set_joints_velocity(names=[...], velocities=[[...]])

bot.move_joints_waypoints(
    names=[...],
    waypoints=[[[...]], [[...]]],     # 每个 waypoint 是 List[List[float]]
    durations=[1.0, 1.0],
)
```

参考 examples：`103-move_to_joint_position.py`、`104-set_joint_position.py`、`105-set_joint_position_direct.py`、`106-set_joint_velocity.py`、`110-set_different_type_command.py`、`206-move_joints_waypoints.py`。

### 笛卡尔空间

```python
bot.move_cartesian_pose(
    names=[bot.arm_left_name],
    poses=[[0.3, 0.2, 0.5, 0, 0, 0, 1]],
    duration=2.0,
)
bot.set_cartesian_pose(names=[...], poses=[[...]])
bot.move_cartesian_waypoints(names=[...], waypoints=[...], durations=[...])
```

参考：`107-move_to_cartesian_pose.py`、`108-set_cartesian_pose.py`、`207-move_cartesian_waypoints.py`。

### 预设动作

```python
bot.move_to_home()         # 标准 home 位
bot.move_to_pack()         # 折叠收纳位
```

无 `home`/`pack` 配置时抛 `ConfigMissingError`。

### 末端执行器

```python
bot.open_effector(names=[bot.effector_left_name], duration=1.0)
bot.close_effector(names=[bot.effector_left_name], duration=1.0)
```

参考 `109-effector_open_close.py`。

### 头部跟随（Head Follow）

让头部自动跟随手臂末端的位置，常用于视觉对位时让头看着手做的事，或者交互场景里增强"机器人在看"的感觉。

```python
# 启用：让头跟随双臂末端的中心
bot.set_head_follow_effector(enable=True, arm_name="dual")

# 只跟随左臂
bot.set_head_follow_effector(enable=True, arm_name="left")

# 调整 yaw / pitch 轴的左右臂权重
# 每个权重是 (left_weight, right_weight)
bot.set_head_follow_weight(yaw_weight=(1, 1), pitch_weight=(1, 1))   # 居中
bot.set_head_follow_weight(yaw_weight=(1, 0), pitch_weight=(1, 0))   # 仅左臂
bot.set_head_follow_weight(yaw_weight=(0, 1), pitch_weight=(0, 1))   # 仅右臂

# 关闭跟随
bot.set_head_follow_effector(enable=False)
```

启用后头部会**持续跟随**末端，无需在每次运动时重发指令。要停止跟随，调用 `set_head_follow_effector(enable=False)`。完整示例：`examples/201-head_follow.py`。

## 运动学

```python
# FK：关节角 -> 笛卡尔位姿
pose = bot.get_forward_kinematics(
    names=[bot.arm_left_name],
    joint_positions=[[0, -0.5, 0, 1.0, 0, 0.5, 0]],
)

# IK：笛卡尔位姿 -> 关节角
joints = bot.get_inverse_kinematics(
    names=[bot.arm_left_name],
    pose=[[0.3, 0.2, 0.5, 0, 0, 0, 1]],
)

# 自碰撞最近点（返回距离 + 最近点对，可作为安全边界监控）
closest = bot.get_self_closest_point(names=[bot.arm_left_name])
```

参考：`204-forward_kinematics.py`、`205-inverse_kinematics.py`、`209-get_closest_dist.py`、`211-whole_body_control_test.py`。

IK 失败时抛 `PlanningError`。

## 控制权

```python
# 申请整机
lease = bot.acquire_control()

# 仅左臂 + 左夹爪
lease = bot.acquire_control(
    objects=[bot.arm_left_name, bot.effector_left_name],
)

# 申请时指定优先级
bot.acquire_control(
    objects=[bot.arm_left_name],
    priority=2,        # 0-3，数字越小优先级越高
    sub_priority=0,    # 同级内细分（0 最高）
    reason="pick demo",
)

# 状态查询
status = bot.get_control_rights_status()

# 释放
bot.release_control(lease)
```

四档 priority 的语义见 [Concepts -- 控制权机制](concepts.md#控制权机制)。

## 子模块

子模块是除主类 `Astribot` 之外的独立功能入口，每个模块管一类外设/资源，可以单独 import、单独实例化。**仿真模式下不支持子模块**，仅在真机环境可用。

### AstribotOps —— 机器人电源 / 驱动 / 制动

用于做机器人开关机和驱动激活。日常运动控制不需要它，只在程序启动初次接入机器人时调一次，或在故障恢复流程里调。

```python
from astribot_sdk import AstribotOps
ops = AstribotOps()
ops.power_on()           # 上电
ops.activate_robot()     # 激活驱动（之后才能 acquire_control + 发运动指令）
ops.brake_release()      # 松刹车
ops.brake_engage()       # 抱刹（停机维护时用）
ops.power_off()
```

完整流程参考 `examples/000_robot_operations.py`。

### AstribotCamera —— 相机图像

封装机器人头部 / 胸部相机的图像获取。返回 numpy ndarray，可直接喂给 OpenCV / 视觉算法。多个相机时通过 `name=` 选择。

```python
from astribot_sdk import AstribotCamera
cam = AstribotCamera()
img = cam.get_image()         # 默认 head_stereo
img = cam.get_image(name="head_left")
```

参考 `examples/300-get_images.py` 单帧获取，`310-stitch_images.py` 双目拼接。

### AstribotLidar —— 激光雷达点云

读取机器人本体激光雷达的点云，常用于建图、避障、可达性判断。点云以 numpy ndarray (`Nx3` 或 `Nx4`) 返回，可直接喂给 Open3D / PCL。多雷达时通过 `lidar_name` 选择。

```python
from astribot_sdk import AstribotLidar
lidar = AstribotLidar()
lidar.activate_lidar()                       # 启动雷达数据流（首次必须调）

names = lidar.get_lidar_names()              # 列出可用雷达
points = lidar.get_latest_pointcloud(names[0])   # 拿最新一帧点云
clouds = lidar.get_all_pointclouds()         # 一次拿所有雷达的点云

# 或注册回调持续接收
def on_cloud(name, msg, points):
    print(name, points.shape)
handle = lidar.register_pointcloud_callback(on_cloud)
# ... 业务跑完
lidar.unregister_pointcloud_callback(handle)
lidar.deactivate_lidar()
```

`activate_lidar` / `deactivate_lidar` 控制数据流开关；不再需要时显式停掉以节省带宽。

### AstribotAudio —— 音频播放与录音

人机交互场景使用：让机器人说话、播提示音、录环境音做语音识别。底层封装机器人喇叭和麦克风。

```python
from astribot_sdk import AstribotAudio
audio = AstribotAudio()
audio.play(audio_data)              # 播放（PCM / wav 字节流）
samples = audio.record(duration=1.0) # 录 1 秒
```

参考 `examples/302-get_and_play_audio.py`。

### AstribotJoy —— 通用游戏手柄

读取插在客户端 PC 上的标准 USB / 蓝牙手柄输入，常用于遥操作、调试时手控底盘 / 机械臂。返回原始模拟轴和按钮值，按键映射由用户根据实际手柄决定。

```python
from astribot_sdk import AstribotJoy
joy = AstribotJoy()
axes = joy.get_axes()        # List[float]，每个轴 -1.0 ~ 1.0
buttons = joy.get_buttons()  # List[bool]
```

参考 `examples/320-joy_read_axes.py`、`321-joy_read_buttons.py`。

### XboxController —— Xbox 手柄专用封装

针对 Xbox 手柄做了按键命名（A/B/X/Y、LT/RT、左右摇杆等），免去自己查映射表。底盘遥操作用得最多。

```python
from astribot_sdk import XboxController
xbox = XboxController()
if xbox.button_a():
    bot.move_to_home()
lx, ly = xbox.left_stick()        # -1.0 ~ 1.0
```

底盘 joy 控制完整 demo：`examples/202-chassis_joy_control_local.py`、`203-chassis_joy_control_global.py`。

## 应用骨架

完整最小应用：

```python
import logging
from astribot_sdk import Astribot, DriverUnavailableError, PlanningError

logging.basicConfig(level=logging.INFO)

def main():
    bot = Astribot(node_name="my_app")
    bot.acquire_control()
    try:
        bot.move_to_home()
        # ... 业务逻辑
    except DriverUnavailableError:
        logging.error("driver offline")
    except PlanningError as e:
        logging.warning("plan failed: %s", e)
    finally:
        bot.release_control()
        bot.shutdown()

if __name__ == "__main__":
    main()
```

## 高频控制环路

```python
bot.acquire_control(objects=[bot.arm_left_name])
rate = bot.rate(125.0)
target = bot.get_current_joints_position(names=[bot.arm_left_name])[0]

while bot.ok():
    target[0] += 0.001
    bot.set_joints_position(names=[bot.arm_left_name], positions=[target])
    rate.sleep()
```

注意：

- 用 `set_*` 不是 `move_*`（后者阻塞）
- `bot.rate(freq).sleep()` 比 `time.sleep()` 准
- 默认推荐 125 Hz；如需更高频请联系 Astribot 评估

## 视觉抓取

```
感知（cam.get_image -> 你的视觉算法）
    -> 得到 target_pose (世界坐标)
    -> bot.get_inverse_kinematics 验证可达
    -> bot.move_cartesian_pose 移动到位
    -> bot.close_effector
```

## 多客户端协作

`examples/401-control_demo_user_a.py` 和 `402-control_demo_user_b.py` 演示两个客户端争用控制权。两个终端分别跑可见控制权协调过程。

## 轨迹回放

完整采集 + 回放 demo：`examples/208-traj_replay.py`。包含数据格式说明。

### 手柄逐步回放（joy_controller）

调用回放接口时传 `joy_controller=True`，可以用手柄控制回放进度而不是一口气跑完：

- 按住 **RT**：沿轨迹**正向**前进
- 按住 **LT**：沿轨迹**反向**回退
- 松开按键：回放暂停在当前位置

适合调试时一帧一帧看姿态、或者在不确定的关键路点附近反复确认。

## 高级配置

### SDK 启动参数

```python
Astribot(
    freq=125.0,            # 客户端控制环路频率
    ip=None,               # 机器人 IP，None=自动发现
    node_name="my_app",    # 客户端标识，用于日志和控制权追踪
    remote_wbc=True,       # 远程 WBC（False=本地跑 WBC）
)
```

### 自定义控制频率

`Astribot(freq=125.0)` 仅设置客户端环路节奏，与机器人内部环路无关。改这个不会让机器人跑得更快。如需更高频率请联系 Astribot 评估。

### 多客户端部署

同时多个客户端连同一台机器人 OK，SDK 通过控制权机制协调写指令冲突。无需额外网络配置。

### 仿真切换

仿真包提供独立 env.sh，source 它即切换到仿真。具体见 [Getting Started -- 仿真模式](getting_started.md#仿真模式)。
