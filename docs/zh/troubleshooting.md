# 错误处理与故障排查

## 异常体系

所有 SDK 异常继承 `AstribotError`：

```
AstribotError
├── AstribotConnectionError       连接 / 网络
├── InitializationError           组件初始化失败
│   └── WbcUnavailableError
├── DriverUnavailableError        驱动心跳丢失
├── ControlNotAcquiredError       缺控制权
├── StateError / RobotNotReadyError   状态未观测到
├── PlanningError                 规划失败（不可达 / 自碰撞）
├── SafetyError                   安全模块异常
└── ConfigMissingError            机器人配置缺字段
```

每个异常的详细触发条件见在线 API Reference。

## 推荐 catch 顺序

```python
try:
    bot.move_to_home()
except DriverUnavailableError:        # 链路 / 驱动 -> 等恢复
    time.sleep(2)
except ControlNotAcquiredError:        # 缺控制权 -> 申请
    bot.acquire_control()
except RobotNotReadyError:             # 状态未就绪 -> 等
    time.sleep(1)
except PlanningError as e:             # 规划失败 -> 检查目标
    log.warning(e)
except AstribotError:                  # 兜底
    raise
```

避免 `except Exception:` —— 会吞 ValueError / TypeError 等用户编程错误。

## logger

```python
from astribot_sdk import logger
logger.set_level("INFO")
logger.info("hello")
```

`logger` 是用户级 logger，默认 WARNING。需要更详细输出时调 `logger.set_level("DEBUG")`。

## 抓取详细日志

默认情况下运行时错误只打 `logger.error` 一行。报问题时附上更详细日志便于排查：

```python
from astribot_sdk import logger
logger.set_level("DEBUG")
```

加在脚本最顶部即可让日志包含完整调用栈和内部状态。

## 错误码速查

| 错误现象 | 多半是 |
|---|---|
| 红字 banner `Cannot reach robot LAN` | 本机不在 192.168.0.x 网段 |
| 红字 banner `No SDK access` | 该机器人未开通 SDK 授权，联系 Astribot 商务 |
| 红字 banner `SDK server not ready` | 机器人启动尚未完成，稍等再试 |
| `DriverUnavailableError` | 驱动挂 / 急停按下 |
| `ControlNotAcquiredError` | 没调 acquire_control |
| `StateError: robot not ready` | 关节状态还没上报 |
| `PlanningError` | 目标不可达 / 自碰撞 |
| `ConfigMissingError` | 机器人配置文件缺字段 |

## 装机阶段问题

| 症状 | 原因 / 修复 |
|---|---|
| `error: externally-managed-environment` | 先激活一个 conda / venv 环境，再 `pip install ./*.whl` |
| 在 Releases 看不到 / 下不了 zip | 浏览器未登录 GitHub，或账号未被授予本仓库访问权限，联系 Astribot 团队 |
| `is not a supported wheel on this platform` | 下错架构的 zip，`uname -m` 确认后下对应的 x86_64 / aarch64 |
| `ERROR: ... requires a different Python` | Python 不是 3.10，`python3 --version` 确认 |
| `ImportError: libxxx.so` | 缺 ROS2 运行时，`sudo apt install ros-humble-rclpy` |
| 装完 `ImportError: astribot_sdk` | 装到了别的 Python，用 `python -m pip install ./*.whl` 而不是裸 `pip` |
| `pip install ./*.whl` 报找不到 numpy 等 | 当前环境无法访问 PyPI，确认网络或配置国内 pip 镜像源 |

## 启动阶段问题

红字 banner 已在上面"错误码速查"中列出，按提示处理。

## 运行阶段问题

| 异常 | 修复 |
|---|---|
| `DriverUnavailableError` | 检查急停 / 驱动 / 网线，sleep + retry |
| `ControlNotAcquiredError` | 调 `acquire_control()` |
| `RobotNotReadyError` | `bot.wait_for_robot_alive(10.0)` |
| `PlanningError` | 用 `get_inverse_kinematics` 先验证可达 |
| `ConfigMissingError` | 联系 Astribot 团队检查机器人配置 |

## 性能问题

- 调用偶尔卡 100-200ms：升级到最新 SDK，已修复
- 控制环路抖动：检查机器是否高负载、网络是否稳定

## 提交 issue 需附

抓详细日志后保存到文件：

```python
import logging
from astribot_sdk import logger

logging.basicConfig(filename="/tmp/astribot.log", level=logging.DEBUG)
logger.set_level("DEBUG")

# ... 你的脚本 ...
```

附上：

- `/tmp/astribot.log`
- `python -c "import astribot_sdk; print(astribot_sdk.__version__)"`
- `uname -m` 输出
- 机器人 SN
