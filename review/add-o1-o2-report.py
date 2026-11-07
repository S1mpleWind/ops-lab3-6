from pathlib import Path
p=Path('/home/sbse/lab3/LAB3.md');s=p.read_text()
old='必做提交时O1–O7尚未执行；以必做完成的Git提交和 mandatory-complete 标记为分界，随后追加独立预测、数据与分析。'
new='''必做基线为提交 `6b62db0460b470f66c02e2aea37bcd86de16fc6a`，选做在该提交与 `mandatory-complete` 标记之后执行。各项先保存预测，再运行，原始记录和补测均保留。

### O1 GOMEMLIMIT

预测见`runs/predictions/o1.md`。相同200MiB硬限制和禁用swap下，原A3在20rps阶段成功36/396次后OOM；设置`GOMEMLIMIT=170MiB`后该阶段成功393/396次，随后仍OOM，30rps阶段无成功。设置GOMEMLIMIT的10rps阶段GC频率1.57143次/s、CPU每请求1.9539ms；20rps阶段GC频率3.07143次/s、CPU每请求1.44597ms，见`runs/o1-gomemlimit/red.csv`。原A3的20rps服务指标因OOM缺样，无法做同阶段GC和CPU的可靠定量比较。GOMEMLIMIT是Go运行时的软目标，不能替代cgroup的MemoryMax硬限制，也不保证活跃数据和其他内存开销不会导致OOM。结果限于本次负载。

### O2 两层伸缩

预测见`runs/predictions/o2.md`。在必做B2 CPU方案的相同曲线下，模拟前两个空位可用、额外实例需等待240秒。新增8103、8104在第156.9秒创建、第417.9秒启动、第480.9秒首次就绪；相对第120秒的爬升起点约360.9秒。常规B2第一新增实例在第226.2秒就绪，从爬升起约106.2秒。额外等待240秒，加上首次决策在本次晚约14.7秒，使两者相差约254.7秒。

| 方案 | 缺口 | 错误 | 实例·分钟 | 证据 |
|---|---:|---:|---:|---|
| 必做B2 CPU | 100秒 | 18309 | 37.0 | `runs/b2-cpu/summary.md` |
| O2 节点等待 | 338秒 | 80381 | 36.8 | `runs/o2-node-delay/summary.md` |

汇总工具将“创建→启动”的261秒列为拉镜像；本项其中240秒是模拟节点等待，正常模拟拉镜像约21秒，不能称真实镜像拉取耗时261秒。实例·分钟按创建时开始计算，已包含等待期间，未单独模拟节点成本；两次决策时刻和云主机扰动也不同，因此缺口差异不能全归因于240秒。修改的可选参数和边界测试见`cmd/scaler/`与`review/o2-build-test.log`。

### O3～O7

O3正在测量；O4～O7尚未完成。'''
if s.count(old)!=1:raise SystemExit('section 7 marker mismatch')
p.write_text(s.replace(old,new))
