# 快速上手

走完本文档大约 10 分钟，你会获得：

1. 一份可运行的最小程序
2. 拷出来一份完整的示例库
3. 知道每个示例编号对应什么主题

## 前置条件

- SDK 已经装好（见 [installation.md](installation.md)）
- 本机连入了机器人局域网（IP 是 `192.168.0.x`）
- 机器人 RK 主板已上电、SDK server 已激活

可以这样验证：

```bash
python -c "from astribot_sdk import Astribot; bot = Astribot(); print('connected'); bot.shutdown()"
```

打印 `connected` 即通；红字 banner 见 [troubleshooting.md](troubleshooting.md)。

## 拷出示例

SDK 自带 33 个示例（按 100s/200s 编号分类）。安装后可一行命令复制到任意工作目录：

```bash
astribot-examples copy ./my_examples
cd my_examples
ls
```

如果只想看清单不复制：

```bash
astribot-examples list
```

## 5 分钟跑通：从 home 姿态到读取关节状态

```python
# my_first_demo.py
from astribot_sdk import Astribot

bot = Astribot(node_name="demo")

# 1. 申请控制权，没有这一步无法发任何写指令
bot.acquire_control()

# 2. 让机器人回到 home 姿态
bot.move_to_home()

# 3. 读取关节状态
positions = bot.get_current_joints_position()
print("Joint positions:", positions)

# 4. 释放控制权（其他 client 才能用）
bot.release_control()
```

运行：

```bash
python my_first_demo.py
```

> 提示：上述代码隐式做了非常多事情：建立 zenoh 链路、拿到机器人 profile、加载本地运动学引擎、注册控制权租约。如果你想理解这些，看 [development.md](development.md)。

## 示例索引

| 编号段 | 主题 | 适合什么时候看 |
|---|---|---|
| `000` | 机器人电源 / 驱动 / 制动管理 | 第一次接入新机器人时 |
| `100s` | 基础查询和关节/笛卡尔运动 | 学习基本控制指令 |
| `200s` | 高级运动学、轨迹、全身控制 | 写运动算法时 |
| `300s` | 传感器（相机 / LiDAR / 音频 / 手柄） | 写感知或交互应用时 |
| `400s` | 多用户控制权演示 | 调多进程协作 |
| `999` | 紧急停止 | 任何时候都该知道 |

### 必看的几个示例

```bash
# 完整的电源/驱动启停流程
python 000_robot_operations.py

# 查询机器人能动什么、范围多大
python 100-get_robot_properties.py

# 关节空间运动（最常用的写操作）
python 103-move_to_joint_position.py

# 笛卡尔空间运动（拿物体常用）
python 107-move_to_cartesian_pose.py

# 多点轨迹（写规划算法时学这个）
python 207-move_cartesian_waypoints.py

# 相机图像（视觉应用入口）
python 300-get_images.py

# 紧急停止（每次开发都跑一次确认 SOP）
python 999-stop_robot.py
```

## 推荐学习路径

刚拿到机器人：

```
000 → 100 → 103 → 107 → 109 → 999
```

要做视觉抓取：

```
300 → 205（IK）→ 107（笛卡尔运动）→ 109（夹爪）
```

要做多人协作：

```
401（用户 A）+ 402（用户 B），两个终端并跑
```

要做轨迹回放：

```
208-traj_replay.py（含数据采集到回放完整 demo）
```

## 下一步

- 想深入 SDK 架构、自己写复杂应用 → [development.md](development.md)
- 遇到错误 → [troubleshooting.md](troubleshooting.md)
