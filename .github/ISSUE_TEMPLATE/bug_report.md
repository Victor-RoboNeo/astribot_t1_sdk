---
name: Bug 报告
about: 提交一个 SDK 的 bug
title: "[Bug] "
labels: bug
assignees: ''

---

## 现象描述

简短描述你看到的现象、和你期望的行为。

## 复现步骤

1. ...
2. ...
3. ...

## 环境信息

请运行以下命令并附上输出：

```bash
ASTRIBOT_LOG=1 python your_script.py 2>&1 | tee /tmp/astribot.log
```

- SDK 版本：`python -c "import astribot_sdk; print(astribot_sdk.__version__)"` 输出
- OS / 架构：`uname -a` 输出
- Python 版本：`python --version` 输出
- 机器人 SN：（在机器人本体上能看到）
- 机器人型号：S1 / T1 / 其他

## 日志

附上 `/tmp/astribot.log` 的相关片段。

## 其他

如有截图、视频、出错时机器人状态等任何有助于定位的信息请附上。
