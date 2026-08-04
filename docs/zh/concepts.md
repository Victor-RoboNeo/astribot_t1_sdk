# 核心概念

理解 SDK 设计的核心模型。本章只讲"为什么这么设计"，不讲"该写什么代码" —— 后者请看 [How-to](howto.md)。

## 机器人模型

机器人由若干 body part 组成。以 S1 为例：

| 名称（程序常量） | 字符串 | DOF |
|---|---|---|
| `Astribot.chassis_name` | `astribot_chassis` | 2 |
| `Astribot.torso_name` | `astribot_torso` | 4 |
| `Astribot.arm_left_name` | `astribot_arm_left` | 7 |
| `Astribot.arm_right_name` | `astribot_arm_right` | 7 |
| `Astribot.effector_left_name` | `astribot_gripper_left` | 1 |
| `Astribot.effector_right_name` | `astribot_gripper_right` | 1 |
| `Astribot.head_name` | `astribot_head` | 2 |

合计 24 DOF。所有 SDK 方法的 `names=` 参数都用这些字符串。

`bot.whole_body_names` 返回上述字符串列表，`bot.whole_body_dofs` 返回对应 DOF 列表。**实际部位组成与 DOF 因机型而异，请用 `get_info()` 查询当前机器人**。

## 函数命名约定

SDK 的方法名遵循统一前缀，看到前缀即可判断这个方法做什么、有没有副作用、是否阻塞：

| 前缀 | 含义 | 例子 |
|---|---|---|
| `get_xxx` | 读取机器人状态或传感器数据，无副作用 | `get_current_joints_position`、`get_lidar_pointcloud` |
| `set_xxx` | 连续控制 / 配置参数（滤波、自碰撞、头部跟手等）；非阻塞 | `set_joints_position`、`set_head_follow_effector`、`set_wbc_collision_avoidance` |
| `move_xxx` | **阻塞式**单路点 / 多路点运动，到位才返回 | `move_joints_position`、`move_cartesian_waypoints` |
| `activate_xxx` | 启动传感器或子系统 | `activate_lidar`、`activate_motor_control` |

记住前缀语义比记住方法名更重要 —— 同一个 body part 上的 `set_*` 和 `move_*` 行为差异很大。

## 坐标系

- `world`：世界坐标系，原点在机器人开机时脚下的地面位置；右手系，z 轴向上，x 轴向前
- `chassis`：底盘坐标系，原点在底盘几何中心，跟随底盘移动；右手系，z 轴向上，x 轴向前
- 各 link 坐标系：每个关节末端有自己的坐标系，FK/IK 用

机器人刚启动、底盘未移动时 world 与 chassis 重合；底盘移动后两者位置相对偏移。

### 位姿表示

SDK 中"位姿"有两种合法表示，看场景选：

| 类型 | 数据结构 | 用途 |
|---|---|---|
| `pose` | 长度 7 的向量 `[x, y, z, qx, qy, qz, qw]` | SDK 公开 API 默认形式（位置 + 四元数） |
| `transformation matrix` | `np.ndarray` 4×4 齐次变换矩阵 | 链式坐标变换 / 与第三方库（OpenCV、Open3D）互操作 |

平移分量统一以**米**为单位，旋转用四元数（顺序 `x, y, z, w`）。

### from→to 命名约定

变量名约定 `pose_<from>_to_<to>` / `T_<from>_to_<to>`，含义是「`<from>` 坐标系下的 `<to>` 坐标系位姿」（等价于把 `<to>` frame 中的点变换到 `<from>` frame 的矩阵）。

- `pose_world_to_head` —— world frame 下 head 末端的位姿
- `T_world_to_chassis` —— world → chassis 的 4×4 齐次变换

所有 `move_cartesian_*` / `get_*_cartesian_pose` 方法默认 world frame，可通过 `frame=` 参数切换。

## 控制权机制

一台机器人可能同时被多个客户端连接，控制权机制防止冲突指令同时下发。每个 body part 在某一时刻只能被一个客户端持有写权，写指令在缺权时立即抛 `ControlNotAcquiredError`。

### 分部位申请

可以申请整机或任意 body part 子集，未申请的部位仍可被其他客户端持有。

### 控制权等级

四档 priority：

| priority | 含义 | 用途 |
|---|---|---|
| 0 | critical | 安全相关 / 急停补救；**总是抢占**当前持有者，即使当前持有者也是 0 |
| 1 | realtime | 实时控制（如 teleop、低延迟视觉伺服） |
| 2 | task | 普通任务（默认值） |
| 3 | background | 后台 / 演示 / 数据采集 |

抢占规则：高优先级请求会从低优先级持有者手里夺权（被夺者下次写指令会抛 `ControlNotAcquiredError`）。同优先级请求若部位已被占，申请失败。

### 释放语义

客户端进程退出时控制权自动释放，但建议显式 `release_control` 让其他客户端尽快接管。

### 多客户端协作

两个客户端用不同 `node_name` 接入、申请重叠的部件时，后到者能否拿到租约取决于
priority：更高优先级会抢占，同级或更低则申请失败。被抢占方再发运动指令时抛异常，
应当捕获并重新申请或退出。

## 控制方式分类

### move_* vs set_*

| | `move_*` | `set_*` |
|---|---|---|
| 行为 | 阻塞式规划运动，到位才返回 | 直接发指令，立即返回 |
| 适合 | 离散动作、明确目标点 | 高频闭环、teleop |
| 安全检查 | 含轨迹规划 + 限位/碰撞校验 | 仅边界限位 |

### 关节空间 vs 笛卡尔空间

- 关节空间（`*_joints_*`）：直接给关节角，简单可控
- 笛卡尔空间（`*_cartesian_*`）：给末端位姿，SDK 内部跑 IK

### filter control vs direct control

`set_*` 系列指令进入机器人前，可选两条通路：

| 模式 | 行为 | 适合 |
|---|---|---|
| **filter control**（默认） | SDK 对用户指令做平滑滤波，避免突变 | 用户给的目标点跳变较大 / 上层算法节奏不稳 |
| **direct control** | 跳过滤波层，原样下发 | 上层已经保证轨迹平滑（如 MPC、规划器输出），追求最低延迟和最高精度 |

`set_joints_position` / `set_cartesian_pose` 等方法的 `use_filter` 参数控制此行为。direct 模式精度高但**要求输入指令本身足够平滑**，否则容易触发安全保护。

### WBC（全身控制）

WBC = Whole Body Control，让机器人为达到目标位姿协调多个 body part 一起动（最典型场景：让胳膊够更远时 torso 自动配合伸展、底盘自动调整位置），而不是孤立地动一个肢体。

**默认值因方法而异**，不要假设统一行为：

| 方法 | `use_wbc` 默认 |
|---|---|
| `move_cartesian_pose` | **True** |
| `move_cartesian_waypoints` | **True** |
| `set_cartesian_pose` | False |
| `move_joints_position` | False |
| `set_joints_position` | False |
| `move_joints_waypoints` | False |
| `set_joints_velocity` | False |
| `move_to_home` / `move_to_pack` | False |

设计思路：

- **笛卡尔阻塞规划（move_cartesian_*）默认开 WBC** —— 给末端目标位姿时，让 SDK 自动决定 torso/chassis 怎么配合达成，开发者不必手动指定每个肢体的角度
- **关节空间方法默认关 WBC** —— 你既然是给关节角，意图就是精准控制每个关节，不希望 SDK 替你协调其他部位
- **set_* 系列默认关 WBC** —— 高频闭环里 WBC 求解的开销和延迟不可接受
- **预设动作（home / pack）默认关 WBC** —— home/pack 本身就是定义好的整机配置，无需协调

何时手动改 `use_wbc`：

- 关节空间运动想让躯干自动配合伸展 → 传 `use_wbc=True`
- 高频笛卡尔闭环不想要 WBC 的开销 → 传 `use_wbc=False`（已经是 `set_cartesian_pose` 的默认）

#### add_default_torso

WBC 模式下若**只**给了手臂期望位姿、没指定 torso 位姿，求解器为达成手臂目标可能算出大幅腰部摆动 —— 这通常不是你想要的。

`add_default_torso=True`（部分 `move_cartesian_*` 方法支持）会让 SDK 自动补一个"保持当前 torso"的期望，把腰部行为约束在原地附近。建议在「只关心手臂、不关心 torso」的场景默认打开。

## 状态查询模型

每个 body part 有两条数据流，命名上严格区分：

| 术语 | 含义 | 对应方法 |
|---|---|---|
| **current**（当前值） | 驱动上报的实际状态 | `get_current_joints_position`、`get_current_cartesian_pose` |
| **desired**（期望值） | 已下发但可能未到位的指令目标 | `get_desired_joints_position`、`get_desired_cartesian_pose` |

> 早期文档里 "state" / "command" 这套叫法等价：state ≈ current，command ≈ desired。后续以 current / desired 为准。

二者在稳态下接近、在运动中存在小幅滞后或稳态误差。**控制环路的反馈用 current**（机器人真实位置），**链路诊断或前馈用 desired**。

所有查询都是同步阻塞调用，最新值实时拉取。需要持续流式数据的场景，用循环 + `bot.rate(freq).sleep()`。

## 安全机制

软件层（SDK 自动校验，违反时抛异常）：

- 关节位置/速度/扭矩限位
- 自碰撞检测（`get_self_closest_point`）
- 轨迹规划时的可达性校验

硬件层（不依赖 SDK）：

- 急停按钮（直接切电源）
- 关节力矩超限保护

SDK 不会越过的边界：

- 不允许下发超出限位的指令
- 急停状态下拒绝任何运动指令
- 不提供"关闭安全检查"开关

## 词汇表

| 术语 | 含义 |
|---|---|
| body part | 机器人的一个独立可控部位（chassis / torso / arm_left 等） |
| DOF | Degree of Freedom，自由度 |
| FK / IK | Forward / Inverse Kinematics，正/逆运动学 |
| WBC | Whole Body Control，全身协调控制 |
| home / pack | 标准位姿 / 折叠收纳位姿 |
| 客户端 | 一个 `Astribot()` 实例 |
| effector | 机器人末端执行机构（如夹爪） |
| waypoints | 关键点序列，用于多段轨迹或路径规划 |
| current / desired | 实际状态 / 期望指令；早期文档里也叫 state / command |
| pose | 长度 7 的位姿向量 `[x, y, z, qx, qy, qz, qw]` |
| filter / direct control | 平滑滤波后下发 / 跳过滤波直接下发 |
