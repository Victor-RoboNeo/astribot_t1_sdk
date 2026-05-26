# 常见问题排查

按发生阶段分组：安装期 / 启动期 / 运行期。每个症状都给出原因 + 修复方法。

## <a id="install"></a>安装阶段

### `error: externally-managed-environment`

Ubuntu 23.04+ / Python 3.11+ 的系统 Python 默认禁止 `pip install`。

**修复任选一**：
- （推荐）用 venv：`./scripts/install.sh`（默认就走 venv）
- 装到用户目录：`pip install --user --break-system-packages ...`

### `pip` 下载 wheel 失败 / 401 / 404

GitHub Release 私有仓库下载需要认证。

**修复**：先在本地 `gh auth login` 或导出 GITHUB_TOKEN：

```bash
export GITHUB_TOKEN=ghp_xxx
./scripts/install.sh
```

### `ImportError: libxxx.so` (例如 librclpy / libfastrtps)

SDK 通过 `astribot-deps` 携带了大部分二进制依赖，但少量 ROS2 运行时库需要系统提供。

**修复**：

```bash
sudo apt install ros-humble-rclpy ros-humble-rmw-fastrtps-cpp
source /opt/ros/humble/setup.bash
```

如果完全不打算用 ROS2 接口，可以忽略这条 —— SDK 主路径是 zenoh，与 ROS2 解耦。

### Wheel 架构不匹配（`is not a supported wheel on this platform`）

下错了 wheel（例如 x86_64 的 wheel 装到 aarch64）。

**修复**：

```bash
uname -m                       # 查本机架构
./scripts/install.sh           # 让脚本自动选
```

如果脚本选错，可强制：

```bash
./scripts/install.sh --arch aarch64
```

### 装完后 `import astribot_sdk` 报 `ModuleNotFoundError`

通常是装到了别的 Python 解释器。

**修复**：

```bash
which python                   # 确认你用的 Python
python -m pip show astribot-sdk
```

如果 `pip show` 失败说明没装到这个 Python。改用 `python -m pip install ...` 而不是 `pip install ...`。

---

## <a id="startup"></a>启动阶段（红字 banner）

### `Cannot reach robot LAN (no 192.168.0.x address)`

本机没有 192.168.0.x 网段的 IP，SDK 没法把自己的 IP 报给 server，无法连接。

**修复**：
- 检查网线 / WiFi 是否连上机器人路由器
- `ip -4 -o addr show | grep 192.168.0`，应该看到一条
- 如果你机器有多张网卡，确认默认路由不要把流量送出公网（`ip route`）

### `No SDK access. Please purchase SDK.`

server 端 `access_guard` 拒绝了。两种可能：
1. **本机器人未购买 SDK 授权** → 联系 Astribot 商务
2. **运维侧 config 没开开关** → 让运维检查 `/etc/astribot_config/app_whitelist.json` 里 `sdk.sdk.astribot_external_access` 是否为 `true`

### `SDK server not ready`

server 进程在跑但还没激活完成（比如驱动没起来）。

**修复**：稍等 30 秒重试。如果一直这样，登 RK 板看 `sudo systemctl status astribot-meta-sdk-server`。

### `Astribot()` 卡住不返回

通常是连接超时但没快速失败。

**修复**：
- 看 RK 板上 `astribot-meta-sdk-server` 是否 active
- `ping 192.168.0.10`（主板）应通
- 设 `ASTRIBOT_LOG=1` 重跑，会打出连接进度

---

## <a id="runtime"></a>运行阶段（已经成功 `Astribot()`）

### `DriverUnavailableError: ... driver unavailable (session DEGRADED)`

机器人驱动心跳丢了 —— 可能驱动板挂了 / 通信中断 / 紧急停止按下。

**修复**：
- 检查机器人物理状态（急停按钮、电源、网线）
- 等驱动恢复（SDK 会自动重连，会话从 DEGRADED → RECOVERY → READY）
- `bot.session_state` 可查询当前会话状态

代码模式：

```python
import time
from astribot_sdk import DriverUnavailableError

while True:
    try:
        bot.move_to_home()
        break
    except DriverUnavailableError:
        time.sleep(2)
```

### `ControlNotAcquiredError: No write lease for objects [...]`

写指令前没申请控制权。

**修复**：

```python
bot.acquire_control()         # 申请整机
# 或
bot.acquire_control(names=["astribot_arm_left"])   # 仅左臂
bot.move_to_home()
```

### `RobotNotReadyError` / `StateError: Position unavailable for ... (robot not ready)`

机器人状态数据还没观测到（驱动刚启动、关节还没上报第一帧）。

**修复**：在第一次写指令前等一下：

```python
bot = Astribot()
bot.wait_for_robot_alive(timeout=10.0)      # 等关节状态就绪
bot.acquire_control()
bot.move_to_home()
```

### `PlanningError`

规划失败 —— 目标姿态不可达、有自碰撞、超关节限位等。

**修复**：
- 检查目标位姿是否在合理范围内
- 用 `bot.get_inverse_kinematics(...)` 先验证可达性
- 把大幅度运动拆成多个 waypoint

### `ConfigMissingError: No home pose defined ...`

机器人配置文件缺 home 或 pack 姿态定义。这通常是机器人配置版本太旧。

**修复**：联系运维更新机器人的 `robot_profile.yaml`。

### 每次 RPC 卡 100-200ms

如果在拉相机数据的同时 RPC 偶尔卡顿，是 zenoh IO 线程被相机解码占住。

**修复**：升级到最新 SDK，新版本已修复（IO 线程不再跑 Python 代码）。如果还在请提 issue。

---

## <a id="error-codes"></a>异常类索引

完整列表见 [DEVELOPMENT.md#错误处理](DEVELOPMENT.md#错误处理)。catch 顺序建议：

```python
try:
    ...
except DriverUnavailableError:        # 链路 / 驱动问题，可恢复
    ...
except ControlNotAcquiredError:        # 缺租约，立即修
    ...
except StateError:                     # 数据未就绪
    ...
except PlanningError:                  # 规划失败
    ...
except AstribotError:                  # 其它 SDK 错误兜底
    ...
```

不要 `except Exception:` —— 会吞掉用户编程错误（拼错参数名、传错类型），让 bug 难定位。

---

## 还是没解决？

提 issue 时附上：

```bash
ASTRIBOT_LOG=1 python your_script.py 2>&1 | tee /tmp/astribot_log.txt
```

把 `/tmp/astribot_log.txt`、SDK 版本（`python -c "import astribot_sdk; print(astribot_sdk.__version__)"`）、本机架构（`uname -m`）一起贴在 issue 里。

紧急情况联系：support@astribot.com
