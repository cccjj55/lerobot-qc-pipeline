# 机器人示教轨迹质检 · Demonstration QC

**示教回放中有 426.7 ms 没有记录，能直接插值补上吗？** 假设操作员正遥控机械臂把零件放入周转箱，这段空白可能跨越抓取或释放。流水线先定位空白，分段重采样，再列出需要回看的动作跳变。

![合成轨迹 episode 000 的时间间隔与动作曲线。阴影覆盖 426.7 ms 的采样空白，红点为六个待复核时刻](reports/episode_audit.png)

[数据卡](dataset_card.md) · [采样间隔报告](reports/profile.md) · [分段质检报告](reports/quality.md) · [被标记帧和时间戳](reports/flags.json)

## 这批数据发生了什么

固定 seed 7 生成 **3 条合成轨迹、600 帧**。图中第 1 条轨迹从第 161 帧到 162 帧相隔 426.7 ms，约为全体帧间隔中位数 33.2 ms 的 13 倍。时间戳只能提示录制异常，不能确定具体丢了几帧。

| 阶段 | 我实现的检查 | 示例输出 |
| --- | --- | --- |
| [输入验证](pipeline/episode.py) | 拒绝重复或倒序时间戳、非有限数值、空向量和维度变化，定位到文件与行 | 3 条轨迹进入后续处理 |
| [采样诊断](pipeline/profile.py) | 按单条轨迹间隔中位数的 2.5 倍筛查长间隔 | 1 处分段，5.4708–5.8975 s |
| [分段重采样](pipeline/quality.py) | 只在连续片段内用 30 Hz 时间网格插值，结束位置不外推 | 599 个采样点 |
| [动作复核](reports/flags.json) | 逐维计算绝对一阶差分，超过其中位数加 6 倍缩放 MAD 的帧单独标记 | 筛出 12 帧（2.00%），保留 587 帧 |

**筛除后的时间戳不再等间隔。** 动作跳变可能来自真实快速操作，单个尖峰也可能影响相邻帧。先回看被标记片段，再决定修复、切分或丢弃。这里没有生成 LeRobot 标准数据集，也没有用实机或训练结果验证效果。

## 从仓库根目录复现

```bash
python -m pip install pytest matplotlib
python pipeline/make_synthetic.py --data data --n-episodes 3 --frames 200 --seed 7
python pipeline/profile.py --data data --synthetic
python pipeline/quality.py --data data --target-hz 30 --k 6 --out clean --synthetic
python -m pipeline.audit_example
python -m pytest tests -q
```

前两份报告分别来自输入目录的画像与质检。最后的[绘图脚本](pipeline/audit_example.py)在内存中重新生成固定样例，写出图和标记清单。14 项测试覆盖异常输入、长间隔、零 MAD、时间边界和非法采样率。

## 使用自己的日志

每条轨迹一个 `episode_*.jsonl`，每行包含秒级时间戳与定长数值向量。质检输出只保留这三个字段。请保留原始录制，另选输出目录。

```json
{"t": 1.2333, "obs": [0.12, -0.03, 0.44, 0.01, 0.0, 0.98], "action": [0.31, -0.02, 0.05]}
```

```bash
python pipeline/profile.py --data recordings --out review/profile.md
python pipeline/quality.py --data recordings --out review/episodes --report review/quality.md
```

[相关项目 · 仓储任务与 UR5e 拣选回归](https://github.com/cccjj55/nav2-mission-fsm)
