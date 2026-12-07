# Astribot SDK：状态读取与控制接口（当前实机 T1）

本文以本机 conda `astribot` 环境已安装的 **SDK 3.1.3** 的 `client.py` 为接口依据，并核对配套 wheel 的源码。仓库 examples 含较新版本示例，不能直接作为 3.1.3 的签名依据。SDK 签名通过离线源码核对；另曾 SSH 到机器人 `.11` 查询 ROS 图并订阅状态。未下发运动指令。

## 当前实机与证据范围

- **当前机器人是 T1，由用户明确确认。不得用 S1 的关节限位、运动学模型或末端位置解释这台实机。** T1 的具体硬件修订版及实际加载的模型路径尚未从机器确认，不能因为本地存在 `astribot_t1_v3` 就认定实机为 v3。
- 用户要求优先读取实际 state，再核对机器人正在加载的模型、坐标变换和工具参考点；本地 SDK 默认配置只能作待核对材料。
- 已登录检查的主机是 `astribot@192.168.0.11`，平台为 RK3588。`.11` 的配置角色为 slave，与 `.10` 存在 Zenoh 连接；这不能直接证明所有机器人接口都经由 Zenoh。
- 最近重新连接 `.11` 超时，尚未完成 T1 双臂 EEF state、运行模型及工具变换的实机核验。此前读取过右夹爪关节反馈，不等于读取过双臂 EEF pose。
- 第 6 节已替换为 **SDK 3.1.3 本地 T1 v3 配置的逐关节范围表**，包含单位、角度换算与实机确认列；实机限位均未确认。不把本地配置或此前 S1 的末端偏移推断作为 T1 实机结论。

安装包配套版本：`astribot-sdk==3.1.3`、`astribot-link==2.21.1`、`astribot-deps==1.4.0`。

```python
from astribot_sdk import Astribot
astribot = Astribot(freq=125.0, ip=None, node_name="use_astribot", remote_wbc=True)
# 3.1.3 构造函数无 auto_acquire_control 参数，且会无条件调用 acquire_control()。
# 因此即使只读状态，实例化也会尝试申请整机控制权。
try:
    q = astribot.get_current_joints_position()
finally:
    astribot.shutdown()  # 释放本客户端控制权和连接
```

3.1.3 不支持 `get_current_elbow_pose`、`set_joints_position(..., velocity=)`、`set_cartesian_pose(..., redundancy=)`、IK 的 `seed_joints` / `tracking_weights`。以下涉及 3.4.8 的段落仅作版本对照，不能在 3.1.3 中执行。

`names=None` 时按 `whole_body_names` 返回整机。顺序是：

`chassis, torso, arm_left, gripper_left, arm_right, gripper_right, head`

关节状态查询返回值是 `List[List[float]]`：外层跟 `names` 对齐，内层是该部位的关节。

SDK 本地 T1 profile 中的部位（实际 DOF 仍以实机 `get_dof()` 为准）：

| 常量 | 字符串 | 文档 DOF |
|---|---|---|
| `chassis_name` | `astribot_chassis` | 3：`[x, y, yaw]`（本地 T1 profile） |
| `torso_name` | `astribot_torso` | 4 |
| `arm_left_name` / `arm_right_name` | `astribot_arm_left` / `astribot_arm_right` | 7 / 7 |
| `effector_left_name` / `effector_right_name` | `astribot_gripper_left` / `astribot_gripper_right` | 1 / 1 |
| `head_name` | `astribot_head` | 2 |
| `elbow_left_name` / `elbow_right_name` | `astribot_left_elbow` / `astribot_right_elbow` | 肘部是冗余坐标系，没有自己的关节向量 |

单位：转动关节位置 rad、速度 rad/s、力矩 Nm；底盘 x/y 是 m、m/s，yaw 是 rad、rad/s。笛卡尔位姿 `[x, y, z, qx, qy, qz, qw]`，平移为米。夹爪位置无量纲：`0` 全开，`100` 全闭。

每条部位有两路数据：

| 名称 | 含义 | 用途 |
|---|---|---|
| `current` | 驱动上报的实际值 | 反馈、记录 state |
| `desired` | 最后一次下发的指令 | 和实际值对比、作为下一步 action 的起点 |

读状态接口不要求写权，但 3.1.3 构造函数仍会申请整机写权。构造完成后应检查 `get_control_rights_status()`；构造时申请不等于一定获批。

## 1. 关节 state 和 EEF pose

关节 state 用 `examples/101-get_joint_states.py` 这一组，`names` 省略就是整机：

```python
astribot.get_current_joints_position(names=None)    # rad
astribot.get_current_joints_velocity(names=None)    # rad/s
astribot.get_current_joints_acceleration(names=None)
astribot.get_current_joints_torque(names=None)      # Nm
astribot.get_desired_joints_position(names=None)
astribot.get_desired_joints_velocity(names=None)
astribot.get_desired_joints_torque(names=None)
```

只要某一侧手臂和夹爪时：

```python
names = [astribot.arm_left_name, astribot.effector_left_name]
q, dq, tau = (
    astribot.get_current_joints_position(names),
    astribot.get_current_joints_velocity(names),
    astribot.get_current_joints_torque(names),
)
# q[0] 长度 7，q[1] 长度 1
```

力矩语义以 API 说明为准：`get_current_joints_torque` 是实际力矩里去掉逆动力学之后的测量值；`get_desired_joints_torque` 是最近一次用户力矩指令，同样不含逆动力学。Python docstring 只写了 “current / desired joint torques”。

EEF 位姿就是左右臂末端的笛卡尔位姿，夹爪本身没有 7 维 pose。

```python
left = astribot.get_current_cartesian_pose(
    names=[astribot.arm_left_name],
    frame=astribot.chassis_frame_name,   # "chassis"
)[0]   # [x, y, z, qx, qy, qz, qw]

desired = astribot.get_desired_cartesian_pose(
    names=[astribot.arm_left_name, astribot.arm_right_name],
    frame="chassis",
)
```

`frame` 只接受 `"chassis"` 和 `"world"`。函数签名的默认值是 `"chassis"`。远程连接走状态缓存时，缓存里的笛卡尔量是底盘系；代码里对 `frame="world"` 会直接 `ValueError`。要世界系，需要走本地模式。`examples/102-get_cartesian_states.py` 对 current 传了 `world`，在默认远程缓存路径上会撞上这条限制。

`get_desired_wbc_pose` 在参考文档里有说明（按期望关节算全身协调位姿，可用「当前 torso + 期望 arms」）。**3.1.3 和 3.4.8 的公开类里都没有这个方法**，只在内部状态缓存的 key 表里留了 `des_wbc_pose`。单臂/单腿的期望末端位姿用 `get_desired_cartesian_pose`。

肘部（link_4）不在 `get_current_cartesian_pose` 里。3.4.8 用：

```python
elbow = astribot.get_current_elbow_pose([astribot.elbow_right_name])
# { "astribot_right_elbow": [x, y, z, qx, qy, qz, qw] }，底盘系
```

这是用当前 torso + 手臂关节做的正运动学，WBC 只跟踪其中的 XYZ。

离线由关节角推末端、或由末端推关节。下面这组 `names` 同时满足两边的限制：正运动学必须包含 torso、不能包含夹爪；逆运动学只接受 torso、手臂、肘。头可以做正运动学，不能做逆运动学，所以这里不放头。

`joints_position` 和 `names` 等长、同顺序。torso 4 个数，一条手臂 7 个数，单位 rad。`get_forward_kinematics` 返回的是字典，键是部位名，值是 7 维位姿 `[x, y, z, qx, qy, qz, qw]`（米 + 四元数）。这两个函数都没有 `frame` 参数。

逆运动学的第二个参数 `cartesian_pose_list` 是列表，不是字典。顺序必须和这次传入的 `names` 一致。正运动学的结果要按 `names` 抽出来再传进去。

3.1.3 的 IK 签名是 `(names, cartesian_pose_list, max_iter=1, tol=0.0)`，没有种子参数。`max_iter=1` 是单步 DiffIK；返回 `(是否成功, 关节角字典)`，角度单位 rad。返回成功仍需检查限位与轨迹，不能直接认定可执行。

```python
names = [astribot.torso_name, astribot.arm_left_name]
# "astribot_torso", "astribot_arm_left"

joints_position = [
    [0.275, -0.55, 0.275, 0.0],                                      # torso, 4
    [-0.09622, -0.4218, -1.1273, 1.6168, -0.4149, 0.0645, 0.4225],   # arm_left, 7
]

pose_dict = astribot.get_forward_kinematics(names, joints_position)
# {
#   "astribot_torso":    [x, y, z, qx, qy, qz, qw],
#   "astribot_arm_left": [x, y, z, qx, qy, qz, qw],
# }

cartesian_pose_list = [pose_dict[name] for name in names]
# [
#   [x, y, z, qx, qy, qz, qw],   # 对应 names[0] torso
#   [x, y, z, qx, qy, qz, qw],   # 对应 names[1] arm_left
# ]

ok, joints = astribot.get_inverse_kinematics(
    names,
    cartesian_pose_list,
    max_iter=1,
    tol=0.0,
)
# ok == True 时
# joints == {
#   "astribot_torso":    [q0, q1, q2, q3],
#   "astribot_arm_left": [q0, q1, q2, q3, q4, q5, q6],
# }
```

也可以不经过正运动学，直接写目标位姿。`examples/205` 的数值是：

```python
cartesian_pose_list = [
    [-0.2, 0.0, 1.317, 0.0,   0.0, 0.0, 1.0],       # torso
    [-0.2, 0.2, 0.55,  0.707, 0.0, 0.0, 0.7071],    # arm_left
]
```

## 2. 速度参数

分三类：读到的速度、速度上限、下发时附带的速度。

**读当前/期望速度**（`examples/101`）：

```python
astribot.get_current_joints_velocity(names=[astribot.arm_left_name])  # rad/s
astribot.get_desired_joints_velocity(names=[astribot.arm_left_name])
```

夹爪速度的单位在 `examples/106` 里写成「开合幅度/秒」，幅度范围 0–100。正速度闭合，负速度张开。示例里闭合用 `200`，张开用 `-40`，并注释设置范围 0–1000。

**读速度上限**（`examples/100`）：

```python
vel_limit = astribot.get_joints_velocity_limit(names=None)   # 每个部位一组上限，rad/s
# factory_only=True 时忽略运行中 set_joint_velocity_limit 的改写
```

位置限位的返回顺序，docstring 以及 `103`、`210` 都是 `(lower, upper)`。`100` 把两个变量名写成了 `upper_limit, lower_limit`，和签名相反。按 `(lower, upper)` 解包。

位置、力矩上限：

```python
lower, upper = astribot.get_joints_position_limit(names)
torque_limit = astribot.get_joints_torque_limit(names)
```

速度限位可以运行时改，下限和上限可以不对称；不传的那一侧会回到出厂值（出厂时 lower = `-v_max`，upper = `+v_max`）：

```python
astribot.set_joint_velocity_limit(names, lower=..., upper=...)
astribot.set_joint_position_limit(names, lower=..., upper=...)
```

**笛卡尔速度**没有单独的 `get_current_cartesian_velocity`。实时笛卡尔指令可以带 6 维 twist，`[vx, vy, vz, wx, wy, wz]`，交给 WBC，SDK 不再自己差分：

```python
astribot.set_cartesian_pose(names, poses, cartesian_twist=twists, use_wbc=True)
```

**3.4.8 的位置指令可以同时带关节速度。** 传入 `velocity` 后，位置和速度成对直发，不再做滤波，也不走 WBC，只作用于这次给出的部位：

```python
astribot.set_joints_position(names, position, velocity=vels)
```

底盘示例不调用 `set_joints_velocity`。手柄 `get_vel()` 得到 `[vx, vy, wz]`，客户端按 `pos += vel / freq` 积成 3 维关节位置，再 `set_joints_position`。局部系是 `examples/202`，全局系是 `examples/203`（用当前 yaw 把全局速度旋到底盘系再积分）。

## 3. 发送关节信息和 action

写指令前要持有对应部位的控制权。缺权会抛 `ControlNotAcquiredError`。

```python
astribot.acquire_control(objects=[astribot.arm_left_name], priority=2)
# priority: 0 critical, 1 realtime, 2 task（默认）, 3 background
astribot.release_control()
```

同一控制周期里只能调用一次 `set_*`。

**关节 action，阻塞等待执行结果**（`examples/103`）：

```python
astribot.move_joints_position(
    names,                  # 部位名列表
    commands,               # 与 names 等长，每个部位一个关节向量
    duration=3.0,           # 秒，默认 5
    use_wbc=False,          # 关节空间默认关 WBC
    add_default_torso=True,
)
```

多路点（`examples/206`）：`waypoints` 是「路点序列」，每个路点又是「各部位关节向量」；`time_list` 与路点一一对应。`joy_controller=True` 时用手柄 RT/LT 进退，松开暂停（`examples/208`）。

**关节 action，非阻塞，每个周期发一次**（`examples/104`、`105`）：

```python
astribot.set_joints_position(
    names,
    position,                    # 关键字是 position
    control_way="filter",        # 或 "direct"
    use_wbc=False,
    add_default_torso=True,
    dt=None,                     # MotionLimiter 步长，None 用服务器默认
)
```

`filter`：SDK 先做低通再下发，目标跳变时用。`direct`：原样下发，上层轨迹已经平滑时用。`examples/105` 就是 `control_way="direct", use_wbc=False`。滤波系数越小越平滑，没有 Hz 语义：

```python
astribot.set_filter_parameters(filter_scale, gripper_filter_scale)
```

**关节速度 action**（`examples/106`，仿真不响应）：

```python
astribot.set_joints_velocity([astribot.effector_right_name], [[200.0]])
```

**关节力矩 action**（`examples/210`、`404`，仿真不响应）。力矩异常会使关节发散。零力矩向量会被驱动补上逆动力学，示例把它当作重力补偿 / 拖动示教：

```python
astribot.set_joints_torque([astribot.arm_right_name], [[0.0]*7])
```

**同一周期里混合 action**（`examples/110`）：手臂用笛卡尔，头用关节角。

```python
astribot.set_different_type_command(
    names=[astribot.arm_left_name, astribot.arm_right_name, astribot.head_name],
    types=["cartesian", "cartesian", "joints"],
    command_list=[left_pose7, right_pose7, head_joints],
    control_way="filter",
    use_wbc=False,
)
```

笛卡尔 action 见下一节。预设整机动作：`move_to_home(duration=-1.0)`（`-1` 按速度上限自己算时间）、`move_to_pack(duration=5.0)`。

下发后用 `get_desired_*` 读回最后一次 action，用 `get_current_*` 看实际跟上没有。

## 4. 发送 EEF 信息

夹爪有三条路。

**阻塞开合**（`examples/109`）。`names=None` 时两只一起动。

```python
astribot.set_effector_max_force(astribot.effector_names, max_force=[40, 40])  # 牛顿
astribot.close_effector(names=astribot.effector_names, duration=1.0)
astribot.open_effector(names=astribot.effector_names, duration=1.0)
```

3.1.3 的 `client.py` 未声明默认夹持力；应读取控制器配置，不能假定 48 N。最小 10 N。上限随机器人模式变化：safe 40 N，standard 60 N，extreme 80 N。代码里的模式枚举名是 `safe` / `professional` / `extremity`（另有 `simulation`、`unknown`），和这句话里的 standard / extreme 不是同一套拼写。

**把夹爪当成 1 维关节放进关节 action。** 可以单独发，也可以和手臂放在同一次 `move_joints_position` / `set_joints_position` 里。`examples/103` 用 `50.0` 表示半开合。

**放进笛卡尔 action 时，夹爪仍然是 1 个数，不是 7 维 pose**（`examples/107`）：

```python
astribot.move_cartesian_pose(
    [astribot.arm_left_name, astribot.effector_left_name],
    [[0.4, 0.4, 1.1, 0.0, 0.0, 0.707, 0.707], [50.0]],
    duration=3.0,
    use_wbc=True,
)
```

实时末端（`examples/108`）：

```python
astribot.set_cartesian_pose(
    [astribot.arm_left_name, astribot.arm_right_name],
    [left_pose7, right_pose7],
    control_way="filter",
    use_wbc=True,
)
```

3.4.8 可以给肘部冗余（`examples/115`）。`use_wbc=True` 才接受非空 `redundancy`。pose 是底盘系 XYZ 或 7 维，只跟踪 link_4 的 XYZ；gain 为 0 等于关掉该肘任务：

```python
astribot.set_cartesian_pose(
    names, end_poses,
    use_wbc=True,
    redundancy={
        "frame_pose": {astribot.elbow_right_name: [x, y, z]},
        "frame_gain": {astribot.elbow_right_name: 20.0},
    },
)
```

头跟手是独立开关，打开后头不再接受其他头部位姿，直到关掉（`examples/201`）：

```python
astribot.set_head_follow_effector(enable=True, arm_name="dual")  # "left" / "right"
astribot.set_head_follow_weight(yaw_weight=(1, 1), pitch_weight=(1, 1))
astribot.set_head_follow_effector(enable=False)
```

## 5. 当前支持的控制模式

运动接口叠了四层，一次调用会同时落在每一层上。

**阻塞 / 流式**

| 前缀 | 行为 | 接口 |
|---|---|---|
| `move_*` | 阻塞等待服务端执行结果 | `move_joints_position`、`move_cartesian_pose`、`move_joints_waypoints`、`move_cartesian_waypoints`、`move_to_home`、`move_to_pack`、`open_effector`、`close_effector` |
| `set_*` | 立刻返回，要在循环里按频率重发 | `set_joints_position`、`set_joints_velocity`、`set_joints_torque`、`set_cartesian_pose`、`set_different_type_command` |

示例高频环用 250 Hz；构造函数和文档推荐默认 125 Hz。`Astribot(freq=...)` 只改客户端节拍。

**指令空间**

| 空间 | 指令 | 默认 `use_wbc` |
|---|---|---|
| 关节位置 | `move_joints_position` / `set_joints_position` | False |
| 关节速度 | `set_joints_velocity` | 无 `use_wbc` 参数。仿真不响应 |
| 关节力矩 | `set_joints_torque` | 无此参数。仿真不响应。全 0 即示例里的重力补偿 |
| 笛卡尔位姿 | `move_cartesian_pose` / `move_cartesian_waypoints` | True |
| 笛卡尔位姿 | `set_cartesian_pose` | False |
| 混合 | `set_different_type_command`，每个部位 `"joints"` 或 `"cartesian"` | False |
| 关节路点 / 笛卡尔路点 | `move_*_waypoints` | 关节 False，笛卡尔 True |
| 预设 | `move_to_home` / `move_to_pack` | home 为 False；pack 没有 `use_wbc` 参数 |

`use_wbc=True` 时，torso 也是求解变量，末端指令的几何边界不等于全身关节运动边界。`add_default_torso=True`（多数运动接口的默认）会补上「保持当前 torso」。跟踪权重：

```python
astribot.set_wbc_tracking_weights(torso, left_ee, right_ee, left_elbow=0.0, right_elbow=0.0)
astribot.set_wbc_collision_avoidance(True)
astribot.reset_wbc_first_loop()   # 切换控制方式后清 WBC 内部首拍状态
```

构造参数 `remote_wbc=True`（默认）表示 WBC 在机器人侧算。

**实时通路 `control_way`**（`ControlWay` 枚举，只有这两档）

| 值 | 行为 |
|---|---|
| `"filter"` | 默认。低通后再下发 |
| `"direct"` | 跳过滤波，原样下发 |

仅 3.4.8：`set_joints_position(..., velocity=...)` 带速度后固定直发。3.1.3 不接受该关键字。

**机器人运行模式**（`RobotMode`，控制器上报，不是运动函数的参数）

`safe`、`professional`、`extremity`、`simulation`、`unknown`。

夹爪力上限文案对应 safe 40 N / standard 60 N / extreme 80 N。生命周期另有 `RobotState`：`idle`、`running`、`error`；会话状态 `session_state()` 为 `ready`、`degraded`、`recovery`。

**其它已在示例里出现的模式**

- 头跟手：`dual` / `left` / `right`，开启期间头不接受别的控制。
- 重力补偿：持续 `set_joints_torque` 零向量。`examples/404` 注释里称驱动侧为 mode=3，SDK 本身没有名为 mode=3 的参数；驱动负责逆动力学、关节限位和电机阻尼。
- 底盘：仍是 `set_joints_position`，3 维 `[x, y, yaw]`。`202` 在底盘系积分速度，`203` 在全局系积分后再旋回来。
- 路点回放的 `joy_controller`：手柄进退，不是另一套关节控制器。
- `AstribotOps.get_motion_state()` / `get_body_state()` 能向服务器要运动状态和部位使能，Python 层没有写明返回字段；这次没有调用。

## 6. T1 每个关节的位置范围和单位

### 数据来源与实机确认状态

**本地配置数据**：以下数值直接提取自本机 SDK 3.1.3 安装包的 `robot_config/astribot_t1_v3`。文件夹名表明这是 T1 v3 的随包模型，但当前实机仅由用户确认为 T1，具体修订版、实际加载的模型以及控制器生效限位尚未核验。表中本地数值不能视为当前实机的已确认限位。

**实机确认数据**：此前经 `.11` 订阅过右夹爪关节状态，但未读取任何部位的实机位置限位。本节每一行的“实机位置范围”因此均标为 **未确认**；某一时刻的 `position` 反馈不等于关节上下限。最近连接 `.11` 超时，本次表格更新仅读取本地文件。

按本地 `robot_profile.yaml` 顺序，共 **25 个 SDK 位置坐标**：底盘 3、腰 4、左臂 7、左夹爪 1、右臂 7、右夹爪 1、头 2。表内“部位内索引”和“整机索引”均从 **0** 开始；后者仅适用于按该 profile 顺序展平的位置向量。转动关节角度列由 rad 换算，仅供阅读，不能把角度直接传给 SDK。

### 底盘 `astribot_chassis`（3 个坐标）

| 部位内索引 | 整机索引 | 关节/坐标名 | 本地下限 | 本地上限 | 位置单位 | 约合角度范围（°） | 实机位置范围 |
|---|---|---|---:|---:|---|---|---|
| 0 | 0 | `astribot_chassis_x` | -99999999 | 99999999 | m | — | 未确认 |
| 1 | 1 | `astribot_chassis_y` | -99999999 | 99999999 | m | — | 未确认 |
| 2 | 2 | `astribot_chassis_z_rot` | -99999999 | 99999999 | rad | — | 未确认 |

本地 `±99999999` 是位置配置占位值，不是实际可达工作范围；yaw 也不能据此认定已折返到 `[-π, π]`。底盘任务范围需另外限定。

### 腰部 `astribot_torso`（4 个坐标）

| 部位内索引 | 整机索引 | 关节/坐标名 | 本地下限 | 本地上限 | 位置单位 | 约合角度范围（°） | 实机位置范围 |
|---|---|---|---:|---:|---|---|---|
| 0 | 3 | `astribot_torso_joint_1` | -0.002 | 0.805 | rad | -0.11 ～ 46.12 | 未确认 |
| 1 | 4 | `astribot_torso_joint_2` | -2.316 | 0.001 | rad | -132.70 ～ 0.06 | 未确认 |
| 2 | 5 | `astribot_torso_joint_3` | -0.049 | 2.604 | rad | -2.81 ～ 149.20 | 未确认 |
| 3 | 6 | `astribot_torso_joint_4` | -1.627 | 1.645 | rad | -93.22 ～ 94.25 | 未确认 |

### 左臂 `astribot_arm_left`（7 个坐标）

| 部位内索引 | 整机索引 | 关节/坐标名 | 本地下限 | 本地上限 | 位置单位 | 约合角度范围（°） | 实机位置范围 |
|---|---|---|---:|---:|---|---|---|
| 0 | 7 | `astribot_arm_left_joint_1` | -3.172 | 1.579 | rad | -181.74 ～ 90.47 | 未确认 |
| 1 | 8 | `astribot_arm_left_joint_2` | -1.538 | 0.201 | rad | -88.12 ～ 11.52 | 未确认 |
| 2 | 9 | `astribot_arm_left_joint_3` | -2.321 | 0.745 | rad | -132.98 ～ 42.69 | 未确认 |
| 3 | 10 | `astribot_arm_left_joint_4` | -0.053 | 2.575 | rad | -3.04 ～ 147.54 | 未确认 |
| 4 | 11 | `astribot_arm_left_joint_5` | -2.103 | 2.098 | rad | -120.49 ～ 120.21 | 未确认 |
| 5 | 12 | `astribot_arm_left_joint_6` | -0.755 | 0.744 | rad | -43.26 ～ 42.63 | 未确认 |
| 6 | 13 | `astribot_arm_left_joint_7` | -1.449 | 1.485 | rad | -83.02 ～ 85.08 | 未确认 |

### 左夹爪 `astribot_gripper_left`（1 个坐标）

| 部位内索引 | 整机索引 | 关节/坐标名 | 本地下限 | 本地上限 | 位置单位 | 约合角度范围（°） | 实机位置范围 |
|---|---|---|---:|---:|---|---|---|
| 0 | 14 | `astribot_gripper_joint` | 0 | 100 | 无量纲开合值 | — | 未确认 |

`0` 全开、`100` 全闭；`50` 是开合指令的区间中值，不保证物理指间距恰好为最大间距的一半。虽然配置标为 prismatic，这里的 SDK 值是无量纲开合值，不是 m 或 mm。左右夹爪使用相同配置关节名，以部位名区分。

### 右臂 `astribot_arm_right`（7 个坐标）

| 部位内索引 | 整机索引 | 关节/坐标名 | 本地下限 | 本地上限 | 位置单位 | 约合角度范围（°） | 实机位置范围 |
|---|---|---|---:|---:|---|---|---|
| 0 | 15 | `astribot_arm_right_joint_1` | -1.606 | 3.158 | rad | -92.02 ～ 180.94 | 未确认 |
| 1 | 16 | `astribot_arm_right_joint_2` | -1.539 | 0.192 | rad | -88.18 ～ 11.00 | 未确认 |
| 2 | 17 | `astribot_arm_right_joint_3` | -0.741 | 2.331 | rad | -42.46 ～ 133.56 | 未确认 |
| 3 | 18 | `astribot_arm_right_joint_4` | -0.052 | 2.574 | rad | -2.98 ～ 147.48 | 未确认 |
| 4 | 19 | `astribot_arm_right_joint_5` | -2.09 | 2.108 | rad | -119.75 ～ 120.78 | 未确认 |
| 5 | 20 | `astribot_arm_right_joint_6` | -0.76 | 0.757 | rad | -43.54 ～ 43.37 | 未确认 |
| 6 | 21 | `astribot_arm_right_joint_7` | -1.477 | 1.447 | rad | -84.63 ～ 82.91 | 未确认 |

### 右夹爪 `astribot_gripper_right`（1 个坐标）

| 部位内索引 | 整机索引 | 关节/坐标名 | 本地下限 | 本地上限 | 位置单位 | 约合角度范围（°） | 实机位置范围 |
|---|---|---|---:|---:|---|---|---|
| 0 | 22 | `astribot_gripper_joint` | 0 | 100 | 无量纲开合值 | — | 未确认 |

`0` 全开、`100` 全闭；`50` 是开合指令的区间中值，不保证物理指间距恰好为最大间距的一半。虽然配置标为 prismatic，这里的 SDK 值是无量纲开合值，不是 m 或 mm。左右夹爪使用相同配置关节名，以部位名区分。

### 头部 `astribot_head`（2 个坐标）

| 部位内索引 | 整机索引 | 关节/坐标名 | 本地下限 | 本地上限 | 位置单位 | 约合角度范围（°） | 实机位置范围 |
|---|---|---|---:|---:|---|---|---|
| 0 | 23 | `astribot_head_joint_1` | -1.611 | 1.605 | rad | -92.30 ～ 91.96 | 未确认 |
| 1 | 24 | `astribot_head_joint_2` | -0.583 | 0.534 | rad | -33.40 ～ 30.60 | 未确认 |

### 底盘四个轮关节（URDF 电机侧，另列）

SDK 的底盘位置向量是 `[x, y, yaw]`，不是四个轮子的转角。本地 profile 的 `motor_dof=4` 对应电机侧通道数；以下模型关节不额外计入上述 25 个 SDK 位置坐标。

| URDF 轮关节名 | 本地类型 | 本地位置范围 | 位置单位 | 实机位置范围 |
|---|---|---|---|---|
| `wheel_RF_Joint` | continuous | 未设位置上下限，可连续旋转 | rad | 未确认 |
| `wheel_LF_Joint` | continuous | 未设位置上下限，可连续旋转 | rad | 未确认 |
| `wheel_RR_Joint` | continuous | 未设位置上下限，可连续旋转 | rad | 未确认 |
| `wheel_LR_Joint` | continuous | 未设位置上下限，可连续旋转 | rad | 未确认 |

肘部 `astribot_left_elbow` / `astribot_right_elbow` 是参考坐标系，没有独立关节限位，相关关节已计入各臂的 7 维向量。

### 与同级 simulation 的 T1 URDF 交叉核对

已按 `astribot_simulation` 锁定的子模块提交 `ca8b9f4e3737869570d5c3cf97ca3ccba0168a6e` 检出 `astribot_descriptions`，核对的是 `astribot_t1`，不是 S1。此次跳过 LFS 网格下载，已取得用于核对的 URDF/XML 文本，未启动仿真。

| 核对内容 | simulation T1 与 SDK 本地 T1 v3 的比较结果 |
|---|---|
| 腰部 4 个转动关节 | 名称及 URDF limit 属性一致 |
| 左臂 7 个转动关节 | 名称及 URDF limit 属性一致 |
| 右臂 7 个转动关节 | 名称及 URDF limit 属性一致 |
| 头部 2 个转动关节 | 名称及 URDF limit 属性一致 |
| 底盘 4 个轮关节 | 名称及 URDF limit 属性一致，均为 continuous |
| SDK 底盘 `[x, y, yaw]` 与夹爪 `0–100` | 来自 SDK profile 的接口定义，不能把轮关节转角或夹爪连杆角度直接替换进去 |

因此，上表 20 个转动关节的本地范围同时得到 simulation T1 URDF 的支持；这仍是模型文件交叉确认，不是实机限位确认。

仿真配置的部位顺序为 `chassis, torso, head, arm_left, gripper_left, arm_right, gripper_right`，与 SDK profile 将 head 放在最后的顺序不同。比较时必须按部位名和关节名对齐，不能直接按展平数组下标对齐。仿真配置使用 `astribot_chassis_zrot` 和夹爪 `joint_L1`，也不同于 SDK profile 中的 `astribot_chassis_z_rot` 和 `astribot_gripper_joint`。

- [simulation T1 腰部 URDF](/home/basal/Astri_workspace/astribot_simulation/astribot_descriptions/astribot_t1/model/urdf/astribot_torso.urdf)
- [simulation T1 左臂 URDF](/home/basal/Astri_workspace/astribot_simulation/astribot_descriptions/astribot_t1/model/urdf/astribot_arm_left.urdf)
- [simulation T1 右臂 URDF](/home/basal/Astri_workspace/astribot_simulation/astribot_descriptions/astribot_t1/model/urdf/astribot_arm_right.urdf)
- [simulation T1 头部 URDF](/home/basal/Astri_workspace/astribot_simulation/astribot_descriptions/astribot_t1/model/urdf/astribot_head.urdf)
- [simulation T1 底盘 URDF](/home/basal/Astri_workspace/astribot_simulation/astribot_descriptions/astribot_t1/model/urdf/astribot_chassis.urdf)
- [simulation T1 配置](/home/basal/Astri_workspace/astribot_simulation/config/astribot_t1/sim.yaml)

### 本地配置来源

以下链接均为本机安装包文件；它们不是从机器人拷回的运行配置：

- [profile/robot_profile.yaml](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/profile/robot_profile.yaml)
- [profile/astribot_chassis.yaml](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/profile/astribot_chassis.yaml)
- [profile/astribot_torso.yaml](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/profile/astribot_torso.yaml)
- [model/urdf/astribot_torso.urdf](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/model/urdf/astribot_torso.urdf)
- [profile/astribot_arm_left.yaml](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/profile/astribot_arm_left.yaml)
- [model/urdf/astribot_arm_left.urdf](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/model/urdf/astribot_arm_left.urdf)
- [profile/astribot_gripper_left.yaml](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/profile/astribot_gripper_left.yaml)
- [profile/astribot_arm_right.yaml](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/profile/astribot_arm_right.yaml)
- [model/urdf/astribot_arm_right.urdf](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/model/urdf/astribot_arm_right.urdf)
- [profile/astribot_gripper_right.yaml](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/profile/astribot_gripper_right.yaml)
- [profile/astribot_head.yaml](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/profile/astribot_head.yaml)
- [model/urdf/astribot_head.urdf](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/model/urdf/astribot_head.urdf)
- [model/urdf/astribot_chassis.urdf](/home/basal/miniconda3/envs/astribot/lib/python3.10/site-packages/astribot_sdk/robot_config/astribot_t1_v3/model/urdf/astribot_chassis.urdf)

### 实机限位核验方式（尚未执行）

连接成功后，记录机器人返回的部位顺序、DOF、当前生效限位和出厂限位，以及采集时间与实际模型路径。`factory_only=False` 是当前生效范围，包含运行时覆盖；`True` 按 SDK 文档返回出厂限位。二者都要和上面的本地文件值分开记录。

以下代码使用已经建立的 `astribot` 会话，只调用查询接口。SDK 3.1.3 的构造函数会尝试申请控制权，因此不要把新建会话误称为完全无控制权操作。

```python
names = list(astribot.whole_body_names)
dofs = astribot.get_dof(names)
effective_lower, effective_upper = astribot.get_joints_position_limit(
    names, factory_only=False,
)
factory_lower, factory_upper = astribot.get_joints_position_limit(
    names, factory_only=True,
)
if not all(len(values) == len(names) for values in (
    dofs, effective_lower, effective_upper, factory_lower, factory_upper,
)):
    raise ValueError("incomplete limit response")
for i, name in enumerate(names):
    bounds = (effective_lower[i], effective_upper[i],
              factory_lower[i], factory_upper[i])
    if any(len(row) != dofs[i] for row in bounds):
        raise ValueError(f"{name}: limits do not match DOF")
    for j in range(dofs[i]):
        print({
            "part": name, "joint_index": j,
            "effective_lower": effective_lower[i][j],
            "effective_upper": effective_upper[i][j],
            "factory_lower": factory_lower[i][j],
            "factory_upper": factory_upper[i][j],
        })
```

## 7. 3.1.3 关键签名（从已安装 client.py 静态提取）

以下关键字可直接对照版本；不实例化 Astribot 即可核验。

```python
def __init__(self, freq: float=125.0, ip: Optional[str]=None, node_name: str='use_astribot', remote_wbc: bool=True): ...
def get_joints_position_limit(self, names: Optional[List[str]]=None, factory_only: bool=False): ...
def get_joints_velocity_limit(self, names: Optional[List[str]]=None, factory_only: bool=False): ...
def get_current_cartesian_pose(self, names: Optional[List[str]]=None, frame: str='chassis'): ...
def get_desired_cartesian_pose(self, names: Optional[List[str]]=None, frame: str='chassis'): ...
def get_forward_kinematics(self, names: List[str], joints_position: List[List[float]]): ...
def get_inverse_kinematics(self, names: List[str], cartesian_pose_list: List[List[float]], max_iter: int=1, tol: float=0.0): ...
def move_joints_position(self, names: List[str], commands: List[List[float]], duration: float=5.0, use_wbc: bool=False, add_default_torso: bool=True): ...
def set_joints_position(self, names: List[str], position: List[List[float]], control_way: str='filter', use_wbc: bool=False, add_default_torso: bool=True, dt: Optional[float]=None): ...
def set_joints_velocity(self, names: List[str], velocity: List[List[float]]): ...
def set_joints_torque(self, names: List[str], torque: List[List[float]]): ...
def move_joints_waypoints(self, names: List[str], waypoints: List[List[List[float]]], time_list: List[float], use_wbc: bool=False, joy_controller: bool=False, add_default_torso: bool=True): ...
def move_cartesian_pose(self, names: List[str], commands: List[List[float]], duration: float=5.0, use_wbc: bool=True, add_default_torso: bool=True): ...
def set_cartesian_pose(self, names: List[str], cartesian_pose: List[List[float]], control_way: str='filter', use_wbc: bool=False, add_default_torso: bool=True, cartesian_twist: Optional[List[List[float]]]=None, dt: Optional[float]=None): ...
def move_cartesian_waypoints(self, names: List[str], waypoints: List[List[List[float]]], time_list: List[float], use_wbc: bool=True, joy_controller: bool=False, add_default_torso: bool=True): ...
```

`client.py` 多数方法是装饰器转发到编译中间层。其签名和 docstring 可核验；是否到位、控制器如何执行以及传感器反馈语义，仍需实机验证，不能仅由 `move_*` 返回或 `desired` 回读认定。

## 8. YZ 圆轨迹与离线验证

```bash
python eef_yz_circle.py --help  # 不加载 SDK、不连接
python eef_yz_circle.py         # 连接、读取和检查状态；不发送运动，但构造会申请控制权
python eef_yz_circle.py --move  # 仍需输入 yes 才运动
python -m unittest discover -s tests -v
```

轨迹：左臂以期望末端位置为圆心，半径 0.02 m，底盘系 YZ 平面，X 和四元数保持不变；右臂维持原期望位姿。先保持 1 s，再用 2 s 平滑展开、16 s 绕一圈、2 s 平滑收回、1 s 保持。阶段使用五次 smoothstep，按 monotonic 实际经过时间推进。`--move` 确认前后都检查双臂状态，异常或中断时只关闭会话，不再发送“返回起点”。这不是急停指令；需要急停时应使用机器人既有急停机制。

离线测试覆盖完整轨迹边界、无运动模式、异常清理及 3.1.3 调用关键字。尚未验证实机 WBC 跟踪精度或机身运动；末端 2 cm 指令范围不能视为全身安全范围。

## 9. T1 的 EEF pose：已确认接口与待核验物理定义

| 问题 | 当前可确认内容 | 还需要实机确认的内容 |
|---|---|---|
| 能否直接获得 EEF pose | 3.1.3 提供 `get_current_cartesian_pose()` 和 `get_desired_cartesian_pose()` | 当前 T1 双臂返回值、状态时间及所用模型；尚未读取本次双臂 EEF state |
| 能否通过 EEF pose 控制机械臂 | 提供阻塞 `move_cartesian_pose()` 和流式 `set_cartesian_pose()`，目标格式为 `[x, y, z, qx, qy, qz, qw]` | 当前 T1 的实际跟踪行为、可达范围和 WBC 对腰部的影响；未执行运动测试 |
| 坐标系与正方向 | SDK 文档约定右手系，底盘系 `+X` 向前、`+Y` 向机器人左、`+Z` 向上；3.1.3 查询默认 `chassis`，远程状态缓存不支持 `world` | 对照 T1 实际模型和参考 frame 核验，不能把单帧 pose 数值本身当作坐标轴方向的证据 |
| 位置对应哪个物理点 | 返回的是配置所定义的末端参考点位姿，不能仅凭接口名认定是指尖或两指中心 | T1 实际端点 link、工具变换、TCP 校准值；此前依据 S1 得出的局部 `-Y` 15 cm 结论不适用于本机 |

### EEF、夹爪与坐标方向图

![T1 EEF 原点、夹爪与坐标正方向](figures/t1-eef-reference.png)

图中夹爪轮廓由锁定 T1 模型的 STL 按 URDF 全部夹爪关节为零的构型投影得到，不代表 SDK 开合值为 0 或实机当前状态。EEF 相对夹爪 base 约为 `[0, 0, 0.105]` m；URDF 的 `rpy=1.5708` 是近似 π/2，因此实际矩阵运算有亚微米量级的另一轴分量。图上按 90° 展示方向和毫米级尺寸。

“夹爪中心”若指 base 原点，则与 EEF 相差约 105 mm；若指两指抓取区域中心，URDF 并未定义这个 frame。零关节角构型的指尖远端轮廓在 base 的约 `z=169.747 mm`，比 EEF 沿伸出方向远约 `64.747 mm`；这是该构型的网格几何极值，不是厂家标定的指尖接触点。开合角度变化时，指尖与其几何中点相对 EEF 的位置会变化，不能把这个距离当固定工具偏移。

EEF 局部坐标与夹爪 base 的方向关系约为 `X_E=X_B`、`Y_E=-Z_B`、`Z_E=Y_B`，所以图中 EEF 的 `+Y_E` 指向手腕、`+Z_E` 进入纸面。它与底盘系的“+Y 向机器人左”不同；二者之间的旋转由末端姿态四元数描述。

**T1 仿真 URDF 已确认的末端定义**：`astribot_t1/model/urdf/astribot_whole_body.urdf` 中，左右臂的 `tool_link` 和 `end_effector` 均直接连接各自的 `link_7`，固定变换为 `xyz="0 -0.15 0"`、`rpy="0 0 0"`。因此，这份 T1 模型中的工具/末端原点位于手腕 `link_7` 原点沿局部 −Y 方向 15 cm 处，姿态与该 link 相同。该结果独立核对自 T1 模型，不是从 S1 推断。

同一 T1 URDF 的夹爪 base 相对 `link_7` 则为 `xyz="0 -0.045 0"`、`rpy="1.5708 0 0"`，所以工具原点不等于夹爪 base 原点。是否对应实机指尖或抓取中心，仍需核对实机实际工具配置和安装尺寸。

来源：[simulation T1 整机 URDF](/home/basal/Astri_workspace/astribot_simulation/astribot_descriptions/astribot_t1/model/urdf/astribot_whole_body.urdf:570)。仿真场景实际通过 MJCF 加载模型，不能仅由 URDF 的定义认定运行中的 SDK/控制器或所有仿真端点使用同一参考点。

四元数表示末端相对于参考系的朝向。底盘参考轴和随手腕旋转的工具局部轴必须区分；左右臂不能仅因左右安装就把底盘 Y 方向反过来。

恢复连接后，读取并记录双臂 `endpoint_current_states`、关节 state、实际机型/模型路径以及工具变换，再用同一时间的关节状态对照 FK 和 EEF 状态，确认物理参考点。只读数值不能独立确定模型的几何定义。

## 10. `.11` 可见的 ROS 2 机器人接口与主机关系

以下是此前在 `.11`、`ROS_DOMAIN_ID=25` 下查询到的观测，不是本次连接失败后的实时快照。

左右夹爪均可发现以下话题，将 `left` 换成 `right` 即为右侧：

| 话题 | 消息类型 | 检查时的发布/订阅关系 |
|---|---|---|
| `/astribot_gripper_left/joint_space_command` | `astribot_msgs/msg/RobotJointController` | 左右各 0 个发布者、1 个订阅者 |
| `/astribot_gripper_left/joint_space_command_forward` | `astribot_msgs/msg/RobotJointController` | 已查左侧：1 个发布者、0 个订阅者 |
| `/astribot_gripper_left/joint_space_states` | `astribot_msgs/msg/RobotJointState` | 已查左侧：1 个发布者；曾订阅读到右侧一帧反馈 |
| `/astribot_gripper_left/motor_commands` | `astribot_msgs/msg/RobotJointState` | 已查左侧：1 个发布者、0 个订阅者 |
| `/astribot_gripper_left/motor_states` | `astribot_msgs/msg/RobotJointState` | 已查左侧：1 个发布者、0 个订阅者；未成功获取该话题样本 |

`RobotJointController` 字段为 `header`、`mode`、`name[]`、`command[]`。字段存在不能证明当前所需的 mode 编码，未验证前不能据此直接发布控制。未发布任何运动消息。

`.11` 的 `/etc/astribot_env` 包含 `ASTRIBOT_ROLE=slave` 和 `ZENOH_CONNECT=tcp/192.168.0.10:7447`，并观测到实际 TCP 连接。同时可发现机器人 ROS 2 DDS 接口：通过 ROS 通信可以不经过 Zenoh 的 7447 通路，但不等于绕过 `.10` 的硬件控制节点。

普通网络发现能看到整机及硬件节点，本机回环范围的独立发现没有发现这些节点，且 `.11` 的进程检查未发现对应硬件驱动。这支持节点在其他主机上的判断；**节点是否确实运行在 `.10` 尚未直接确认**。

| 类别 | `.11` 本机观测 | 证据边界 |
|---|---|---|
| 相机 | 相机服务和网关运行；检查时网关日志为 `cameras=[]`、接收帧数 0 | 不能据此认定没有物理相机；未完成 USB/video 设备核对 |
| 夹爪 | 未发现 USB 串口及可确认的本地夹爪驱动 | ROS 话题和右夹爪反馈可见，不代表夹爪物理连接在 `.11` |
| 底盘 | 底盘命令、电机状态和整机 IMU 话题可见 | 本机底盘硬件连接尚未确认 |
| 串口 | 存在 `/dev/ttyS5`，对应 `feb80000.serial`；无 `/dev/ttyUSB*`、`/dev/ttyACM*` | `ttyS5` 用途未知，不能认定为夹爪接口 |
| RS485 | udev 存在 `embedded_rs485_driver` 规则，但实际设备别名不存在 | 不能由规则推断当前夹爪使用 RS485 或 Modbus |
| 雷达 | 雷达相关服务运行 | 尚未确认实际传感器连接及数据 |

完整的硬件链路仍待核对驱动主机、实际设备占用、串口/总线配置与协议实现。当前未确认夹爪串口号、波特率及设备协议。

## 11. T1 EEF 交互命令行（right-cartesian-v4）

脚本：`eef_console.py`。按用户已在 T1 上正常运行的 107 / 108 调整：直接使用 SDK 的笛卡尔 WBC 路径，移除上一版自行 IK / FK 后发送关节目标的做法。交互命令采用 108 的实时下发方式，便于逐帧生成目标并监测反馈。

当前本地 `examples/108-set_cartesian_pose.py` 已由用户改成 `names=[astribot.arm_right_name]`；它读取该右臂的 desired pose，再以 250 Hz 调用 `set_cartesian_pose(..., use_wbc=True)`。107 使用 `move_cartesian_pose(..., use_wbc=True)` 阻塞下发，示例目标同时包含 torso、双臂和夹爪。两者正常运行是用户提供的实机观察，不能据旧 console 的异常推断 SDK 的笛卡尔接口有问题。

```bash
conda activate astribot
# 默认预览：读取状态和打印 EEF 目标，不发送运动
python /home/basal/Astri_workspace/astribot_sdk/eef_console.py
# 执行右臂笛卡尔目标
python /home/basal/Astri_workspace/astribot_sdk/eef_console.py --execute
```

启动打印 `REVISION=right-cartesian-v4`、脚本绝对路径和 PID。退出旧进程再启动；磁盘文件的修改不会更新已运行的 Python 进程。`--help` 不导入 SDK、不连接机器人。程序在导入 SDK 前设置 `ROBOT_TYPE=T1`，环境已指定其他机型时拒绝启动。旧的 `--no-wbc`、`--max-joint-step` 参数不再接受，避免悄悄改变旧命令的含义。

```text
pose
move x 0.01
move [0.01, 0, -0.01]
rot yaw 0.05
rot [0, 0, 0.05]
duration 5
quit
```

### 实际反馈与命令起点

- 实际 EEF 始终读取 `get_current_cartesian_pose(names=["astribot_arm_right"], frame="chassis")[0]`，显示为 `current`。
- 与 108 一致，每条命令读取 `get_desired_cartesian_pose(names=["astribot_arm_right"], frame="chassis")[0]` 作为命令起点，显示为 `start (desired)`。因此 `move x 0.01` 的目标 X 是 **desired X + 0.01 m**，不应解释为实际位置必然精确移动 1 cm。程序同时打印 current、start 和 target，明确区分反馈与目标。
- current / desired 的位置误差大于 0.02 m 或姿态误差大于 0.1 rad 时，拒绝开始新动作。
- 查询仅包含明确命名的右臂，不通过双臂返回列表猜索引。返回必须恰好有一条有效 7 维位姿。`arm left` 和 `--arm left` 拒绝；`arm right` 仅查询。
- `move` 是 chassis 固定 XYZ 方向的平移增量（m）。`rot` 的 roll / pitch / yaw 是绕 chassis 固定 XYZ 轴按右手规则旋转（rad）：`q_target = q_delta ⊗ q_desired`，`R_delta = Rz(yaw) Ry(pitch) Rx(roll)`。旋转时目标 EEF 原点位置不变。左右按机器人自身定义。

### 笛卡尔控制路径

1. 读取右臂 current / desired，检查起始跟踪误差，计算 desired 加增量后的目标。
2. XYZ 使用三次平滑插值，姿态使用最短弧四元数 SLERP；用单调时钟计算进度。
3. 通过 `bot.rate(250).sleep()` 调度，默认 250 Hz。每帧只指定右臂目标：

```python
astribot.set_cartesian_pose(
    names=["astribot_arm_right"],
    cartesian_pose=[right_pose],  # [x, y, z, qx, qy, qz, qw]
    use_wbc=True,
    add_default_torso=True,
)
```

这里的 `add_default_torso=True` 是 108 未显式填写时的 SDK 默认值，含义是自动补充腰部保持目标。`control_way` 仍使用 SDK 默认的 `filter`。这两个参数与当前 108 的调用一致。

4. 轨迹结束后默认继续发布终点 1 s（`--hold-time`），让 SDK 的滤波器跟踪终点；随后重新读取实际状态，打印它相对本次 target 的位置 / 姿态误差。超过 5 mm / 0.03 rad 时报告未到位并结束会话，不将“调用返回”当成到达成功。

启动不执行示例中的整机 `move_to_home()`，不调用 108 中的 `set_wbc_collision_avoidance(False)`；保留控制器现有的碰撞检测设置。程序也不修改 WBC 跟踪权重和关节限位。107 / 108 原文件保持用户当前内容。

### 非右臂参与的边界与监测

**仅指定右臂 EEF 目标，不等于硬锁其他关节。** `add_default_torso=True` 提供保持目标，不是零位移约束。对本地安装的 SDK 3.1.3 做了离线替身检查：给 `MotionController` 的 WBC 求解器替身返回 torso、左臂、右臂三个关节解时，内部笛卡尔下发路径会发送这三个部位，哪怕外部 names 只有右臂。此检查说明内部路径不能仅靠 names 推断隔离性；它不是机器人服务端实测，也不能证明旧异常的根因。

每条动作开始前记录左臂、torso、chassis 的实际关节状态，流式下发期间约每 0.05 s 检查相对起点的变化，结束后再次检查：

- 左臂及 torso 旋转关节：默认阈值 0.01 rad（`--max-other-rotation`）。
- T1 torso 第一个伸缩关节：默认阈值 0.003 m（`--max-other-translation`）。
- chassis 的 XY 平移距离：默认阈值 0.003 m；yaw：默认阈值 0.01 rad，并处理角度跨越 ±π。

状态不完整时拒绝开始；变化超阈值时停止继续发送并结束会话。监测依赖 SDK 状态缓存和循环调度，会在变化发生后才发现，不能称作非右臂硬锁或硬件急停，也不能撤回已发送的目标。因此本版不能承诺腰、左臂、底盘在实机上绝对零运动。若必须做到严格关节锁定，还需机器人端提供并验证相应的求解约束或执行隔离，不能从 107 / 108 的正常运行直接推导。

### 控制权、会话与参数

SDK 3.1.3 构造会申请整机控制权。程序构造后先 `release_control()` 释放初始化控制权；预览不再申请，执行模式只申请 `objects=["astribot_arm_right"]`，未获批就退出。若服务器拒绝右臂控制权下的 WBC 调用，程序报告错误，不自动扩大控制范围。构造和释放之间仍有 SDK 自动申请整机控制权的阶段，期间不发运动指令。

流式循环检查 `ok()` 和 `session_state()`，周期性复查控制权；driver degraded / recovery 或控制权丢失后停止继续发送，不自动恢复动作、不重新申请控制权。退出关闭会话，不发回原位指令；关闭客户端不是实体急停。

单次平移范数默认上限 0.2 m；旋转的 `|roll|+|pitch|+|yaw|` 默认上限 0.5 rad。插值时长取 `duration`（默认 3 s）、`1.5 × 平移距离 / 0.03`、`1.5 × 旋转角度量 / 0.15` 的最大值，系数 1.5 对应三次平滑曲线的峰值导数。这是目标轨迹参数，不是硬件速度或工作区限制。`--freq` 默认 250 Hz，实际频率还受查询、SDK 和操作系统调度影响。

验证：`python -m unittest discover -s /home/basal/Astri_workspace/astribot_sdk/tests -v`。离线测试覆盖 actual / desired 区分、右臂笛卡尔 WBC 参数、平移与旋转插值、终点发布、会话与控制权丢失、非右臂异常变化、未到位报告以及 SDK 3.1.3 参数兼容性。23 项测试通过；本版未执行实机运动，未宣称已复现实机异常或验证其消失。
