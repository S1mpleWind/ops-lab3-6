from pathlib import Path
p=Path('/home/sbse/lab3/LAB3.md');s=p.read_text()
old='### O3～O7\n\nO3正在测量；O4～O7尚未完成。'
new='''### O3 扩错层：共享磁盘写入

预测见`runs/predictions/o3-initial-512.md`和`o3-comparison-512.md`。各实例使用`-sync each`，每条记录等待同步，日志分别位于同一块虚拟磁盘上的实例目录。首轮128MiB以及补测512MiB的单实例在高负载均OOM，过程和未能保全的首轮iostat文本见`review/O3-preflight-review.md`；首轮监控历史已单独导出。512MiB校准中600rps阶段无错误、成功吞吐609.3rps，但p99=1449.97ms，已经超过200ms阈值；按无错误上限乘0.7得到426.51rps的容量线，用于构造171→1710rps曲线，并不代表600rps满足延迟目标。

| 方案 | 峰值阶段计划时长 | 峰值成功吞吐 | 全程缺口 | 全程错误率 | OOM死亡次数 | 证据 |
|---|---:|---:|---:|---:|---:|---|
| 固定2实例 | 300秒 | 20.5 rps | 391秒 | 90.48% | 6 | `runs/o3-write-fixed2-512/` |
| CPU反应式 | 300秒 | 25.6 rps | 434秒 | 91.38% | 6 | `runs/o3-write-cpu-512/` |
| 到达率反应式 | 300秒 | 44.0 rps | 373秒 | 88.92% | 8 | `runs/o3-write-qps-512/` |
| 固定4实例 | 两个各30秒的恒定峰值 | 全程1711.8 rps | 0秒 | 0% | 0 | `runs/o3-write-four-512/` |

固定4实例的60秒短测全部102710个请求成功，全程客户端p99=43.07ms；其第一阶段去掉前5秒的25次`iostat`采样中，vda平均`%util`为100%、平均设备flush约1493.8次/秒，见`review/o3-derived.json`和`review/o3-iostat.log`。虚拟磁盘的`%util`与设备flush并不直接等同于物理硬盘容量或应用的fsync次数。三组630秒峰值后段包含实例OOM、重建及无可用后端，不能将其平均吞吐或平均磁盘利用率当作纯磁盘上限；固定4只测了60秒，也不能直接证明同等条件下可持续300秒。

本次数据表明：扩容到4个写入实例在该短测中确实提高了吞吐，独立日志文件上的同步操作可能重叠；共享设备仍有有限容量，不能据此推出能无限线性扩张。CPU反应式在第171.9秒信号0.439、低于目标0.7，未扩容，两实例随后OOM，之后的`create 2`是补足最少实例。到达率方案第157秒决定扩到4，但需要等待新实例就绪；它的最终结果仍受8次OOM影响。样本峰值发送滞后最高达毫秒级，且p99仅统计成功请求；具体警告见各`steps.csv`。因此本实验说明单一CPU信号可能漏掉写入排队，也说明内存限制、健康检查和共享I/O共同影响了结果，不能把全部故障归因于单一磁盘瓶颈。

额外的实例内存事件采样为`review/o3-cgroup-all.jsonl`，写入日志保全链接和归档存于服务器`~/lab3-runtime-evidence/`；保全在部分早期OOM后才开始，不能补回已删除的早期实例日志。`review/o3-guard.log`显示整机保护只记录启动，没有触发。完整口径和限制见`review/O3-preflight-review.md`。

### O4～O7

O4正在测量；O5～O7尚未完成。'''
if s.count(old)!=1:raise SystemExit('O3 section marker mismatch')
p.write_text(s.replace(old,new))
