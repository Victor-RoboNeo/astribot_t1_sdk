# 关于本文档与 Astribot SDK

## 读者与路径建议

读者：使用 Astribot 机器人进行二次开发的工程师。

路径建议：

- 第一次接触 SDK：从 [Getting Started](getting_started.md) 开始，跑通第一个程序
- 写应用之前：先读 [Concepts](concepts.md)，理解控制权 / 坐标系 / WBC 等核心模型
- 知道要写什么代码、查具体调用模式：去 [How-to](howto.md)
- 查 API 签名 / 参数 / 返回值：见在线 API Reference 站点
- 出错：[Troubleshooting](troubleshooting.md)

## SDK 概述

Astribot SDK 是控制 Astribot 系列人形机器人（S1 / T1 等）的 Python 接口，同一份 SDK 代码兼容多个机型。能做的事：

- 整机运动控制（关节空间、笛卡尔空间、轨迹回放）
- 状态查询（关节、位姿、传感器）
- 运动学（FK / IK / 自碰撞）
- 系统级操作（电源、驱动激活、制动）—— `AstribotOps`
- 传感器与外设支持（相机、激光雷达、音频、手柄）
- 多客户端协作（控制权管理）

## 版本与兼容性

- 版本号语义：`MAJOR.MINOR.PATCH`，遵循 SemVer。MAJOR 变更代表 breaking change，MINOR 兼容增强，PATCH 仅 bugfix
- 公开 API 在同一 MAJOR 内保证向后兼容；标记为 advanced / 实验性的接口不保证
- 机器人固件兼容矩阵见 [Upgrade & Compatibility](upgrade.md)

## 文档约定

- 警告 / 安全注意事项以 `**注意**` 开头，必读
- 代码块默认 Python >= 3.10
- "客户端"指你的 Python 程序实例（一个 `Astribot()` 对象一个客户端）。机器人本体在文档里不区分内部组件，统称"机器人"

## 安装包仓库与授权

SDK 二进制以 wheel 形式在私有 GitHub 仓库分发，仅向获得授权的客户开放。

- 仓库地址：<https://github.com/Astribot-Dev/astribot_sdk>
- 授权咨询：licensing@astribot.com

每台机器人需要在购买后开通 SDK 使用授权。未授权的机器人不接受外部客户端连接。
