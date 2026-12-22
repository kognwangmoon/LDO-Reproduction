"""Team runner. Run inside Ubuntu using scripts/start.sh."""
import contextlib
import csv
import json
import os
import random
import re
import shutil
import sys
import tempfile
import time
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "original" / "python"
PDK_REV = "0fe599b2afb6708d281543108caf8310912f54af"
REQUIRED = ("sky130.lib.spice", "corners/tt.spice",
            "r+c/res_typical__cap_typical.spice",
            "r+c/res_typical__cap_typical__lin.spice",
            "corners/tt/specialized_cells.spice")
OUTPUTS = ("op", "dc", "load_reg", "psrr_minload", "psrr_maxload",
           "loop_gain_minload", "loop_gain_maxload")


def get_pdk():
    home = Path.home()
    if os.getenv("LDO_PDK"):
        candidates = [Path(os.environ["LDO_PDK"]).expanduser()]
    else:
        bases = [home / "pdk/ciel", home / ".ciel", Path("/usr/local/share/pdk")]
        if os.getenv("PDK_ROOT"):
            bases.insert(0, Path(os.environ["PDK_ROOT"]))
        candidates = [b / "sky130/versions" / PDK_REV / "sky130A" for b in bases]
        candidates.extend(b / "sky130A" for b in bases)
        for base in bases:
            candidates.extend(sorted(base.glob("sky130/versions/*/sky130A")))
    for folder in candidates:
        if all((folder / "libs.tech/ngspice" / f).is_file() for f in REQUIRED):
            return folder.resolve()
    raise SystemExit("缺少完整 SKY130A 模型，请按 env/README.md 设置 LDO_PDK。")


def prepare(tmp, pdk):
    sim = tmp / "simulations"
    sim.mkdir()
    (tmp / "sky130A").symlink_to(pdk, target_is_directory=True)
    src = CODE / "simulations"
    for name in (".spiceinit", "ldo_tb_op_mean_std.json"):
        shutil.copyfile(src / name, sim / name)
    for name in ("ldo_tb.spice", "ldo_tb_analysis.spice", "ldo_tb_vars.spice",
                 "ldo_tb_dev_params.spice"):
        body = (src / name).read_text(encoding="utf-8")
        body = body.replace("/usr/local/share/pdk/sky130A", str(tmp / "sky130A"))
        body = re.sub(r'/autofs/[^"\s]*/simulations/', "", body)
        (sim / name).write_text(body, encoding="utf-8")
    return sim


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False,
                               default=lambda x: x.tolist()) + "\n", encoding="utf-8")


def results_folder():
    previous = Path("/mnt/d/论文复现2/数据")
    base = Path(os.getenv("LDO_RESULTS_ROOT") or (previous if previous.is_dir() else ROOT / "results"))
    return base.expanduser().resolve() / "LDO1_Fig5a"


def progress_text(step, total):
    filled = 20 * step // total
    bar = "#" * filled + "-" * (20 - filled)
    return "[{}] Step {}/{}  {:.2%}".format(bar, step, total, step / total)


def duration(seconds):
    minutes, secs = divmod(max(0, round(seconds)), 60)
    hours, mins = divmod(minutes, 60)
    return "{:02d}:{:02d}:{:02d}".format(hours, mins, secs)


def watch(folder):
    # 只读已有结果，不导入训练模块，不触发仿真。
    print("只读进度窗口 | 每 2 秒检查一次 | Ctrl+C 退出不影响训练")
    print("结果位置", folder)
    current, previous, last_notice = None, None, None
    while True:
        try:
            if current is None:
                runs = [p for mode in ("test", "full")
                        for p in folder.glob("RGCN_seed0_" + mode + "_*")
                        if (p / "config.json").is_file()]
                def last_write(p):
                    return max(f.stat().st_mtime_ns for f in
                               (p / "config.json", p / "reward.csv") if f.is_file())
                current = max(runs, key=last_write, default=None)
                if current is not None:
                    print("正在查看", current.name, flush=True)
            if current is None:
                if last_notice is None:
                    print("等待首个实验写入配置。请在另一个窗口启动训练。", flush=True)
                    last_notice = "waiting"
                time.sleep(2)
                continue
            config = json.loads((current / "config.json").read_text(encoding="utf-8"))
            total = int(config["steps"])
            path = current / "reward.csv"
            stamp = path.stat() if path.exists() else None
            key = (stamp.st_size if stamp else 0, stamp.st_mtime_ns if stamp else 0)
            if key != previous:
                step, reward, best = 0, None, -float("inf")
                if stamp:
                    with path.open(encoding="utf-8", newline="") as stream:
                        for line in stream:
                            if not line.endswith("\n") or line.startswith("step,"):
                                continue
                            index, score = line.strip().split(",")
                            step, reward = int(index), float(score)
                            best = max(best, reward)
                detail = (" | 当前奖励 {:.4f} | 最佳 {:.4f}".format(reward, best)
                          if step else " | 等待第一个结果")
                print(progress_text(step, total) + detail, flush=True)
                previous = key
                last_notice = time.monotonic()
            if config.get("completed") and step == total:
                print("已完成 | 模型更新 {} 次 | 仿真 {} 次".format(
                      config.get("updates"), config.get("simulations")), flush=True)
                return
            if time.monotonic() - last_notice >= 30:
                print("近 30 秒没有新增记录，请查看训练窗口的状态。", flush=True)
                last_notice = time.monotonic()
        except (FileNotFoundError, json.JSONDecodeError):
            # 首次创建文件或训练结束重写配置时，下一轮重新读取。
            pass
        time.sleep(2)


@contextlib.contextmanager
def quiet_simulator():
    # ngspice 通过子进程输出，Python 的 redirect_stdout 无法隐藏它的重复启动横幅。
    # 仅暂时重定向标准输出，保留标准错误及原有的 ngspice 日志。
    saved_fd = os.dup(1)
    try:
        with open(os.devnull, "w") as sink:
            os.dup2(sink.fileno(), 1)
            yield
    finally:
        os.dup2(saved_fd, 1)
        os.close(saved_fd)


def train(mode, pdk, out, sim):
    # ldo.py 在导入时就读取工作目录，因此先进入临时目录。
    sys.path.insert(0, str(CODE))
    import gymnasium as gym
    import numpy as np
    import torch
    from ckt_graphs import GraphLDO
    from ddpg import DDPGAgent
    from models import ActorCriticRGCN
    from ldo import LDOEnv

    steps, warmup, batch = (8, 4, 4) if mode == "test" else (10000, 1000, 128)
    random.seed(0)
    np.random.seed(0)
    torch.manual_seed(0)
    gym.register(id="LDO1Repro-v0", entry_point="ldo:LDOEnv", max_episode_steps=50)
    env = gym.make("LDO1Repro-v0")
    env.action_space.seed(0)
    model = ActorCriticRGCN()
    agent = DDPGAgent(
        env, GraphLDO(), model.Actor(GraphLDO()), model.Critic(GraphLDO()),
        100000, batch, 2, 0.1, 0.999, initial_random_steps=warmup, noise_type="uniform",
    )
    config = dict(model="RGCN", seed=0, steps=steps, initial_random_steps=warmup,
                  batch_size=batch, memory_size=100000, episode_limit=50,
                  noise_type="uniform", noise_sigma=2, noise_sigma_min=0.1,
                  noise_sigma_decay=0.999, reward="upstream 95adf17",
                  pdk=str(pdk), torch=str(torch.__version__), mode=mode,
                  python=sys.version.split()[0], gamma=agent.gamma, tau=agent.tau,
                  packages={k: version(k) for k in ("numpy", "gymnasium", "torch-geometric",
                                                   "matplotlib", "tabulate", "ipython")})
    out.mkdir(parents=True, exist_ok=False)
    save(out / "config.json", config)
    progress = sys.stdout
    print("Results:", out)
    print("Steps:", steps, "| batch:", batch, "| torch:", torch.__version__)
    print(progress_text(0, steps), "| 初始化电路，等待第一次仿真", flush=True)
    started = time.monotonic()
    best, updates, simulations = -float("inf"), 0, 0
    old_step, old_update = agent.step, agent.update_model
    old_simulate = env.unwrapped._do_simulation

    def checked_simulation(action):
        nonlocal simulations
        # 上游用 os.system 调用仿真。先移除本次临时目录的旧读数，防止误用上一步。
        required = [sim / ("ldo_tb_" + key) for key in OUTPUTS]
        for path in required:
            path.unlink(missing_ok=True)
        with quiet_simulator():
            old_simulate(action)
        for path in required:
            if not path.is_file() or not path.stat().st_size:
                raise RuntimeError("ngspice 未生成有效文件 " + path.name)
        simulations += 1

    def checked_update():
        nonlocal updates
        losses = old_update()
        if not all(np.isfinite(float(x)) for x in losses):
            raise ValueError("Actor 或 Critic 的损失无效")
        updates += 1
        return losses

    def record_step(action):
        nonlocal best
        result = old_step(action)
        reward = float(result[1])
        if not np.isfinite(reward) or not np.isfinite(result[0]).all():
            raise ValueError("观测或奖励无效，步数 " + str(agent.total_step))
        writer.writerow((agent.total_step, reward))
        stream.flush()
        if reward > best:
            best = reward
            shutil.copyfile(sim / "ldo_tb_vars.spice", out / "best_parameters.spice")
            save(out / "best_design.json", dict(step=agent.total_step, reward=reward,
                 action=np.asarray(action).tolist(), metrics=result[4]))
        step = agent.total_step
        elapsed = time.monotonic() - started
        # 包括已经完成的模型更新，前几步耗时还不稳定，暂不估计。
        eta = duration(elapsed * (steps - step) / step) if step >= 3 else "估算中"
        timing = "等待最终核验" if step == steps else "预计剩余 " + eta
        print(progress_text(step, steps) + " | 已用 " + duration(elapsed) + " | " + timing,
              file=progress, flush=True)
        print("  当前奖励 {:.6f} | 最佳奖励 {:.6f}".format(reward, best),
              file=progress, flush=True)
        return result

    env.unwrapped._do_simulation = checked_simulation
    agent.step, agent.update_model = record_step, checked_update
    with (out / "reward.csv").open("w", newline="") as stream, open(os.devnull, "w") as quiet:
        writer = csv.writer(stream)
        writer.writerow(("step", "reward"))
        with contextlib.redirect_stdout(quiet):
            agent.train(steps, plotting_interval=steps+1)
    if len(agent.memory) != steps or updates != steps-warmup or simulations < steps+1:
        raise RuntimeError("经验池、仿真次数或模型更新次数异常")
    with (out / "reward.csv").open() as f:
        rows = list(csv.DictReader(f))
    design = json.loads((out / "best_design.json").read_text(encoding="utf-8"))
    if ([int(row["step"]) for row in rows] != list(range(1, steps+1))
            or max(float(row["reward"]) for row in rows) != design["reward"]
            or len(design["action"]) != 13 or not design["metrics"]
            or not (out / "best_parameters.spice").stat().st_size):
        raise RuntimeError("保存的结果未通过完整性检查")
    config.update(completed=True, updates=updates, simulations=simulations)
    save(out / "config.json", config)
    print("{} PASS | steps={} | updates={} | simulations={}".format(
          mode.upper(), steps, updates, simulations))
    print("Results:", out)


def main(mode):
    if mode == "watch":
        try:
            watch(results_folder())
        except KeyboardInterrupt:
            print("已关闭查看窗口，训练不受影响。")
        return
    if mode not in ("test", "full"):
        raise SystemExit("Mode must be test, full or watch")
    print("Python:", sys.executable, sys.version.split()[0])
    if not shutil.which("ngspice"):
        raise SystemExit("找不到 ngspice，请看 env/README.md。")
    pdk = get_pdk()
    print("SKY130A:", pdk)
    if PDK_REV not in str(pdk):
        print("注意：模型路径中未识别到历史工艺版本，请核对后再做对比。")
    out = results_folder() / (
        "RGCN_seed0_{}_{}_{}".format(mode, datetime.now().strftime("%Y%m%d_%H%M%S"), os.getpid()))
    with tempfile.TemporaryDirectory(prefix="ldo_", dir="/tmp") as folder:
        tmp = Path(folder)
        sim = prepare(tmp, pdk)
        os.chdir(tmp)
        try:
            train(mode, pdk, out, sim)
        except BaseException:
            log = sim / "ldo_tb.log"
            if log.exists():
                print("最近一次 ngspice 日志末尾", file=sys.stderr)
                print("\n".join(log.read_text(errors="replace").splitlines()[-22:]), file=sys.stderr)
            raise
        finally:
            os.chdir(ROOT)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "test")
