# SKY130 LDO1 尺寸优化复现

ICCAD 2023 · Fig. 5(a) 中的 **RGCN + DDPG 单条曲线** · CPU · seed 0

[第一次配置电脑](env/README.md) · [查看历史示例](examples/LDO1_RGCN_seed0/) · [上传 GitHub](GITHUB.md) · [上游与改动](CHANGELOG.md)

## 已经跑过实验的电脑

1. 在 Windows 中解压整个 ZIP，打开能看到 `START.cmd` 的那一层。请保留所有子目录。在 GitHub 下载时用 **Code → Download ZIP**。
2. 双击 **START.cmd**，按 **1**。看到 WSL: default 表示使用 Windows 默认的 WSL 发行版。启动器会自动查找 CPU 环境、ngspice 和 SKY130A，无需提前打开 Ubuntu 或激活 Conda。若找不到，按[环境教程](env/README.md)设置。
3. 等待初始化和每一步的进度。看到 **TEST PASS | steps=8 | updates=4** 才算通过。仅看到 Step 8/8 时还要等最后一次模型更新和文件核验。奖励为负也可以通过。
4. 正式复现时重新打开菜单，按 **2** 再按 **Y**。会从头开始独立训练，运行时间可能很长。按 0 退出菜单。运行中 Ctrl+C 可停止，当前版本没有断点续训。

| 模式 | 候选方案数 | 随机探索阈值 | 每批经验 | 预期模型更新 |
|---|---:|---:|---:|---:|
| 1 自检 | 8 | 4 | 4 | 4 |
| 2 正式 | 10,000 | 1,000 | 128 | 9,000 |

自检调用真实电路仿真和训练。作者的 ddpg.py 用步号小于阈值判断纯随机动作，大于阈值时才更新，因此正式版第 1001 步首次更新。初始化和回合重置也会调用 ngspice，仿真调用数会多于候选方案数。自检只检查流程，不判断最优电路是否达标。

Ubuntu 用户可在本项目根目录执行以下命令。若已正确配置，无须手动激活环境。

```bash
bash scripts/start.sh test
```

正式训练用 `bash scripts/start.sh full`。命令行直接启动，无第二次确认。

## 怎么实时看进度

训练窗口在每个候选方案写入 reward.csv 后显示进度条、当前步数、总步数、百分比、已用时间、当前奖励和最佳奖励。从第 3 步开始按平均耗时估算剩余时间。正式训练第 1001 步开始更新网络，之后估计时间可能变长。100% 表示候选方案已记录，请等最后的 PASS 确认核验完成。

**要单独查看进度**，保留原训练窗口，再双击一次 START.cmd，按 **3**。Ubuntu 下可运行 `bash scripts/start.sh watch`。它选中最近写入的自检或正式实验目录，显示目录名并每 2 秒检查一次。看到已完成的实验会显示结果并停止刷新。若之后启动了新训练，重新打开查看窗口。连续 30 秒无新记录会提示查看训练窗口，不能据此判断训练已结束。

选项 3 只读取结果，关闭查看窗口不会影响训练。不要关闭正在训练的窗口。单独查看不会多跑一次仿真或产生额外的实验文件。

## 结果在哪里

每次启动查看窗口的 **Results** 行。优先使用自定义的 LDO_RESULTS_ROOT。若未指定且电脑有 `D:\论文复现2\数据`，就保存在那里。其余电脑默认使用本项目的 `results/`。每次新建 `LDO1_Fig5a/RGCN_seed0_模式_日期_时间_进程号/`，不会覆盖之前的 RGCN_seed0。

| 文件 | 用法 |
|---|---|
| reward.csv | 第一列步号，第二列奖励。每步写一次，可用 Excel 查看或画图。 |
| best_design.json | 截至当前最高奖励的步号、13 个归一化动作以及仿真性能。 |
| best_parameters.spice | 对应该方案的实际器件尺寸及电路参数。 |
| config.json | 本次训练参数、库版本和工艺路径。顺利结束后有 completed、updates 和 simulations。 |

不保存全部临时波形、训练权重或经验池。控制台逐步显示进度，训练时不弹图。自检时还会检查仿真输出、观测、奖励、损失和结果文件。更新次数统计的是完成的 update_model 调用。

## 先读哪份文件

| 目录 | 内容 |
|---|---|
| original/python/ | 作者代码。main.py 是作者的 LDO1 入口，ddpg.py 负责训练，ldo.py 负责仿真与奖励，models.py 定义网络。 |
| scripts/ | 组内启动入口。start.sh 选解释器，run.py 使用作者模块建立训练器、调用训练并保存结果。 |
| configs/ | 非标准路径才需要复制并修改模板。 |
| env/ | 从零安装和排错教程、CPU 依赖清单。 |
| examples/ | 以前一次完整训练的结果，供查看和核对。启动脚本不读取这些数据。 |
| results/ | 本机的新结果，默认不提交到 GitHub。 |

## 历史结果

一次独立复现，最高奖励 **−0.537964**，第 **9505** 步。这个数值不作为其他电脑的通过条件。只包含单次 RGCN 训练，不能据此比较论文中的四个模型。随机种子 0 是本复现选择的设置。

![历史训练奖励曲线](examples/LDO1_RGCN_seed0/LDO1_RGCN_seed0_reward.png)

[作者仓库](https://github.com/ChrisZonghaoLi/sky130_ldo_rl) · [论文](https://ieeexplore.ieee.org/document/10323720) · [作者说明](original/README.md) · [Apache-2.0](original/LICENSE)
