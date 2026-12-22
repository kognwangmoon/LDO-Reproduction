# 代码来源和改动

本包按作者 [95adf17](https://github.com/ChrisZonghaoLi/sky130_ldo_rl/tree/95adf17fc59804000ef6dc901241f0d4c7c419a1) 整理。original/ 收录该提交的 186 个 Git 文件对象，包括作者文档、两套入口、仿真文件、历史输出、模型和许可证。文件内容按上游 Git 对象逐个核对。

- 保留作者 Python 源码、网络结构、奖励函数和网表原文。original/python/simulations/ 内的旧输出属于上游。本项目只复制所需输入到临时目录，按本机 PDK 路径改写临时网表。用作者的 ldo_tb_op_mean_std.json 归一化。
- 团队入口在 scripts/run.py。按先前 LDO1 个人脚本设置 RGCN、DDPG、seed 0、10000 步，加入简短自检与每步显示、结果保存、丢失仿真文件检查。跳过交互绘图和作者主程序里的其他实验选项。
- examples/ 取自以前完成的一次训练。示例 config.json 用 PDK 版本号代替私人路径。每次正式训练都重新初始化，不读旧权重。
- 新增 START.cmd、手册、依赖清单、配置模板和 Git 规则。根目录 LICENSE 复制自作者。
- Windows ZIP 仅保留文件内容。上游 caravel 是指向 0f16ba8eaae841a6f122fc0d5837005d3312fd2b 的 Git 链接，未带入外部工程。openlane/Makefile 以链接目标文本保存，Unix 可执行位和 Git 历史未传递。此包的范围是 LDO1 训练，做版图或流片请按上游仓库说明准备完整工程。
- 软件环境和工艺库不随包分发。需本机完成真实的 8 步检查后，再判断当前机器是否可用。

## Windows 启动修复

默认交给 WSL 选择系统，不再硬编码 Ubuntu-24.04。保留 configs/distro.txt 指定其他发行版的选项。菜单使用英文 ASCII 字符，避免部分 Windows 终端误解析中文批处理。启动失败时列出已安装的发行版。
