# 快速入门

## 系统要求

| 项目 | 要求 |
|---|---|
| 操作系统 | Ubuntu 22.04 (x86_64 / aarch64) |
| Python | >= 3.10 |
| 网络 | 客户端必须有 192.168.0.x 网段 IP（与机器人同 LAN） |
| 机器人侧 | 机器人已开机、已开通 SDK 使用授权 |

## 安装

### 获取 release

```bash
git clone https://github.com/Astribot-Dev/astribot_sdk.git
cd astribot_sdk
```

仓库里有 README、安装脚本、文档源、示例；wheel 文件挂在 GitHub Releases。

### 一键安装

```bash
./install.sh
```

脚本自动检测 OS / 架构 / Python，下载匹配 wheel，装到**当前激活的 Python 环境**。脚本不替你管虚拟环境 —— 想隔离就先 conda / venv 激活再跑：

```bash
# conda
conda activate my_env
./install.sh

# venv
python3 -m venv ./venv && source ./venv/bin/activate
./install.sh
```

### 升级与卸载

升级：

```bash
git pull && ./install.sh --upgrade
```

卸载：

```bash
pip uninstall astribot-sdk astribot-link astribot-deps
```

## 验证安装

### import smoke test

```bash
python -c "import astribot_sdk; print(astribot_sdk.__version__)"
```

打印版本号即装好。此时还不需要连机器人。

### 浏览 / 拷出 examples

仓库自带 `examples/` 目录，直接进去跑：

```bash
cd examples
python 100-get_robot_properties.py
```

或拷一份到独立工作目录：

```bash
astribot-examples copy ./my_examples
```

`astribot-examples list` 可查看清单。

## 第一个程序

```python
from astribot_sdk import Astribot

bot = Astribot(node_name="hello")
bot.acquire_control()
bot.move_to_home()
print(bot.get_current_joints_position())
bot.release_control()
```

四步：构造 → 申请控制权 → 发动作 → 释放。

## 仿真模式

仿真包独立分发，联系 Astribot 获取。装好后：

```bash
source /path/to/astribot_simulation/env.sh
python my_first_demo.py
```

仿真和真机的差异：

- 仿真和真机都需要本机 192.168.0.x 网段 IP；区别是仿真链路完全在本机内部跑，不需要连到真实机器人
- 仿真**只支持 `Astribot` 主类**：运动控制 / 状态查询 / 运动学这些主类提供的能力都能用；子模块（相机、雷达、音频、手柄）不支持，相关示例需要在真机上跑

## 真机模式

### 操作清单（按顺序）

1. 上电：机器人主开关 → 电源稳定后绿灯亮
2. 上驱动：跑 `python examples/000_robot_operations.py` 中的 `power_on / activate_robot`
3. 回零位：`bot.move_to_home()`
4. 开始作业

### 紧急停止 SOP

**任意时刻按机器人本体的紧急停止按钮即可硬切电源**。代码层 `bot.shutdown()` 是软停，**不替代物理急停**。

代码层快速停止：

```bash
python examples/999-stop_robot.py
```

### 第一次连接 checklist

- [ ] 客户端 IP 是 `192.168.0.x`（`ip -4 -o addr show | grep 192.168.0`）
- [ ] `ping 192.168.0.10` 通
- [ ] `python -c "from astribot_sdk import Astribot; Astribot()"` 不抛红字 banner
- [ ] 急停按钮位置已知
- [ ] 机器人四周无障碍物 / 人员
