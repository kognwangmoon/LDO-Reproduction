# 从零配置与排错 · Windows 11 / WSL 2 / Ubuntu 24.04 x86-64

**已在这台电脑上跑过同一实验的同学，先双击 START.cmd 按 1。通过就不用重装。** 其他同学从第 1 步开始。首次安装需要网络和本机安装权限。此包没有内置 Ubuntu、Python、PyTorch 或工艺库，平时运行使用本地文件。

历史环境确认过 Python 3.8.20、PyTorch 2.4.0+cpu、ngspice 42 和下面的 SKY130A。其余依赖按兼容版本整理，尚未在空白电脑上全程实测。requirements-cpu.txt 是建议清单。新运行的 config.json 记录实际使用的版本，方便对比。

## 1 · Windows 安装 Ubuntu

在**管理员 PowerShell** 输入下列命令。已有 WSL 时先运行 `wsl -l -v`。如果已有配置好的 Ubuntu，直接使用它，不必为了名称不同重新安装。

```powershell
wsl --install -d Ubuntu-24.04
```

如有提示，重启后在开始菜单打开 Ubuntu-24.04。首次创建 Linux 用户名和密码，输入密码时不会显示字符。下文命令除特别注明外都在 **Ubuntu 终端** 运行。原生 Ubuntu 用户直接从第 2 步开始。

## 2 · 安装电路仿真器

```bash
sudo apt update
sudo apt install -y ngspice curl python3-venv
ngspice --version
```

看到 ngspice 的版本即可。无需安装显卡驱动或 CUDA。

## 3 · 准备 Conda

输入 `conda --version`。能看到版本就跳过本节。新机器可用 Miniforge 提供 Conda。以下命令适用于 x86_64，先用 `uname -m` 核对。

```bash
curl -fL https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh -o "$HOME/Miniforge3-Linux-x86_64.sh"
bash "$HOME/Miniforge3-Linux-x86_64.sh"
```

按提示阅读安装条款，自行决定是否接受。使用默认目录 ~/miniforge3。新装完成后在当前窗口执行：

```bash
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda --version
```

## 4 · 进入项目根目录并安装 Python 依赖

示例假设 Windows 中 START.cmd 位于 D:\LDO-Reproduction。若实际多一层目录，下面的 cd 也要多写一层。执行 ls 必须能列出这两个文件。

```bash
cd '/mnt/d/LDO-Reproduction'
ls START.cmd env/requirements-cpu.txt
conda env list
```

仅当没有 sky130_repro_cpu 时创建。每一段成功后再执行下一段。

```bash
conda create --override-channels -c conda-forge -n sky130_repro_cpu python=3.8.20 pip -y
```

```bash
conda activate sky130_repro_cpu
python --version
python -c 'import sys; print(sys.executable)'
```

确认路径包含 sky130_repro_cpu，Python 为 3.8.20。若显示 base 或激活报错，先停下来检查，不要把下面的包装进 base。已有完整环境的同学跳过安装。

```bash
python -m pip install torch==2.4.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r env/requirements-cpu.txt
python -m pip check
python -c 'import torch, torch_geometric, gymnasium, numpy, IPython, matplotlib, tabulate; print("OK", torch.__version__)'
```

## 5 · 安装 SKY130A 工艺模型

先在 Ubuntu 检查是否已有模型。

```bash
find "$HOME" /usr/local/share/pdk -path '*/sky130A/libs.tech/ngspice/sky130.lib.spice' -print 2>/dev/null
```

已有所需版本直接去第 6 步。若未安装，用 Ubuntu 的系统 Python 单独给 Ciel 建环境，不占用训练环境。下面使用独立的 ~/pdk/ciel 目录。enable 会设置该目录中当前启用的工艺版本。

```bash
/usr/bin/python3 -m venv "$HOME/.venvs/ldo-ciel"
"$HOME/.venvs/ldo-ciel/bin/python" -m pip install ciel
export PDK_ROOT="$HOME/pdk/ciel"
REV=0fe599b2afb6708d281543108caf8310912f54af
"$HOME/.venvs/ldo-ciel/bin/ciel" enable --pdk-family sky130 "$REV"
find "$PDK_ROOT" -path '*/sky130A/libs.tech/ngspice/sky130.lib.spice' -print
```

若下载失败，先检查网络和 `"$HOME/.venvs/ldo-ciel/bin/ciel" ls-remote --pdk-family sky130` 是否列出该版本。版本不可用时联系组员确认版本，避免悄悄换用其他模型。一定要用 sky130A 的 ngspice 目录，不要选 sky130B 或 combined。

## 6 · 试跑并验收

在项目根目录的 Ubuntu 终端运行：

```bash
bash scripts/start.sh test
```

Windows 也可直接双击 START.cmd 按 1。默认寻找 ~/miniconda3、~/miniforge3、~/anaconda3、~/.conda 下的 envs/sky130_repro_cpu 和常用工艺路径。请核对第一屏的 Python 和 SKY130A 路径。出现下列样式的末行才表示成功，仿真次数会因重置而变化。

```text
TEST PASS | steps=8 | updates=4 | simulations=...
```

打开 Results 指向的文件夹。reward.csv 应有 1 行表头和 8 行数据，config.json 应有 "completed": true。best_design.json 记录最大得分，best_parameters.spice 记录实际尺寸。正式训练从头开始，双击 START.cmd 按 2 再按 Y。

## 常见问题

- **WSL 找不到发行版或进入了错误的系统**。启动菜单显示 `WSL: default` 时自动使用默认发行版，未运行的系统会自动启动。若有多个系统，在 PowerShell 运行 `wsl -l -v`，星号表示默认系统。要指定其他系统，请在 configs 里新建 distro.txt，第一行照抄已配好环境的 NAME（例如 Ubuntu），不要带星号、引号、尾随空格或版本列。若曾配置了错误的名称，将这个文件改名即可恢复默认。此操作不会更改 Windows 的默认发行版。
- **找不到解释器或模型**。在 Ubuntu 激活对应环境，运行 `which python`，再使用第 5 步的 find。把 configs/local.env.example 复制成 configs/local.env，去掉要设置的那几行开头的 #。LDO_PYTHON 填解释器完整路径，LDO_PDK 填到 sky130A 为止。不要把 .txt 留在 local.env 后面。可以用 LDO_RESULTS_ROOT 指定有写权限的 Ubuntu 绝对路径。
- **找不到依赖**。核对控制台的 Python 路径，按第 4 步检查。若提示 Gymnasium 的 (12, 13) 形状警告，这符合当前电路图输入，继续观察最后的通过标志。
- **提示缺少仿真输出**。查看窗口最下面的 ngspice 日志和报错，检查 SKY130A 的 corners、r+c、.spiceinit 文件是否齐全。请勿手改 original 的源网表。
- **脚本启动后没有进度**。第一次导入 PyTorch、初始化电路需要等待，模型更新也会花时间。报错时保留窗口最后 20 行，分享前遮住私人路径。

[WSL 安装](https://learn.microsoft.com/windows/wsl/install) · [Miniforge](https://github.com/conda-forge/miniforge) · [PyTorch 旧版本](https://pytorch.org/get-started/previous-versions/) · [Ciel](https://github.com/fossi-foundation/ciel) · [返回项目说明](../README.md)
