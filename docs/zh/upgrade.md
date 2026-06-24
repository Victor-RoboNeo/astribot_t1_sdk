# 升级与版本兼容

## 版本号语义

`MAJOR.MINOR.PATCH`：

- MAJOR：breaking change（删 API / 改语义）
- MINOR：兼容增强（加新方法 / 新参数有默认值）
- PATCH：bugfix only

## 升级流程

到 [Releases](../../../releases) 页下载新版本对应平台的 zip，解压后在解压目录重新安装：

```bash
unzip astribot_sdk-<新版本>-cp310-linux_x86_64.zip
cd astribot_sdk-<新版本>-cp310-linux_x86_64
pip install --upgrade ./*.whl
```

升级前推荐 `bot.shutdown()` 关闭所有客户端进程。

## Breaking change 处理

发布 MAJOR 版本时同步更新 CHANGELOG.md 的 "Breaking" 区块；提供迁移示例。要固定在某个版本，只需保留并安装对应版本的 zip，不要升级到新版即可。

## 兼容矩阵

| SDK | 机器人固件 |
|---|---|
| 0.x | 待补 |
| 1.x | 待补 |

## 示例编号约定

按编号段：

| 段 | 主题 |
|---|---|
| 000 | 机器人电源 / 驱动 / 制动 |
| 100s | 基础查询 + 关节/笛卡尔运动 + 末端执行器 |
| 200s | 高级运动学、轨迹、全身控制、头部跟随 |
| 300s | 传感器（相机 / 雷达 / 音频） |
| 320s | 手柄输入 |
| 400s | 多客户端控制权演示 |
| 999 | 紧急停止 |

推荐学习路径：

- 新手：000 → 100 → 103 → 107 → 109 → 999
- 视觉抓取：300 → 205 → 107 → 109
- 高频控制：105 → 106 → 110
- 多人协作：401 + 402 同跑

## 联系与支持

- Issue：astribot_sdk 仓库
- 邮件：support@astribot.com
- 商务：licensing@astribot.com
- License：EULA 见仓库根 LICENSE 文件

## 关节名称速查

```
chassis      : ['chassis_x', 'chassis_y']
torso        : ['torso_1', 'torso_2', 'torso_3', 'torso_4']
arm_left     : ['joint_1' .. 'joint_7']
arm_right    : ['joint_1' .. 'joint_7']
gripper_*    : ['gripper']
head         : ['head_1', 'head_2']
```

## CHANGELOG

见 astribot_sdk 仓库 CHANGELOG.md。
