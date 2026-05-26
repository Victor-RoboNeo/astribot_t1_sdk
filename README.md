# Astribot SDK

Astribot S1 人形机器人统一控制 SDK 的客户发布仓库。

每次 SDK 发版，构建好的 wheel 会作为 GitHub Release 附件挂在本仓库；本仓库本体只保存安装脚本、文档和示例索引。

> 该仓库仅向获得授权的客户开放。如需访问请联系 Astribot 团队。

## 5 分钟上手

> 系统要求：Linux x86_64 或 aarch64，Python 3.8+，建议 Python 3.10。

```bash
git clone https://github.com/astribot/sdk-release.git
cd sdk-release
./scripts/install.sh
```

安装脚本会从最新 GitHub Release 下载与本机匹配的 wheel 并装到当前 Python 环境。

完成后跑一遍示例，确认链路通：

```bash
astribot-examples copy ./my_examples
cd my_examples
python 100-get_robot_properties.py
```

终端如果打印出本机器人的关节自由度等信息，说明 SDK 已经能连上机器人。

## 你的第一个程序

```python
from astribot_sdk import Astribot

bot = Astribot(node_name="hello_astribot")
bot.acquire_control()           # 申请整机控制权
bot.move_to_home()              # 移动到 home 姿态
print(bot.get_current_joints_position())
bot.release_control()
```

更详细的代码模式见 [QUICKSTART.md](QUICKSTART.md) 和 [DEVELOPMENT.md](DEVELOPMENT.md)。

## 文档导航

| 我想... | 文档 |
|---|---|
| 装好 SDK 跑一个示例 | [QUICKSTART.md](QUICKSTART.md) |
| 详细了解每一步安装 / 系统要求 / 离线场景 | [INSTALL.md](INSTALL.md) |
| 写自己的应用，理解 SDK 架构 | [DEVELOPMENT.md](DEVELOPMENT.md) |
| 装的时候报错 / 跑的时候报错 | [TROUBLESHOOTING.md](TROUBLESHOOTING.md) |
| 看看新版本改了什么 | [CHANGELOG.md](CHANGELOG.md) |

## SDK 提供的能力

- **整机运动控制**：关节空间、笛卡尔空间、末端执行器、轨迹回放
- **状态查询**：关节位置/速度/扭矩、笛卡尔位姿、自碰撞最近点
- **运动学**：正向 / 逆向运动学，支持全身约束
- **传感器**：相机图像、激光雷达扫描、音频播放/录制
- **输入设备**：手柄（Xbox / 通用 joystick）
- **多用户协作**：通过控制权租约机制管理多客户端

每个能力对应一组 examples，可通过 `astribot-examples list` 列出。

## 升级到新版本

```bash
cd sdk-release
git pull
./scripts/install.sh           # 重新安装最新 wheel
```

历史版本可在本仓库的 [Releases](https://github.com/astribot/sdk-release/releases) 页找到。

## 联系与支持

- 技术问题与功能建议：直接在本仓库提 Issue
- 商务合作：联系 Astribot 团队邮箱
- 安全漏洞披露：security@astribot.com

## License

本 SDK 二进制在私有许可下分发，使用前请阅读 LICENSE 文件中的条款。客户被授予在已购买的 Astribot 机器人上运行 SDK 的权利，**不**包括反编译、再分发、二次售卖。
