import json
from pathlib import Path

def read(quota):
    rows = [json.loads(s) for s in Path(f'runs/o7-q{quota}/q{quota}-cgroup.jsonl').read_text().splitlines()]
    def stat(row):
        return {k:int(v) for k,v in (line.split() for line in row['cpu.stat'].splitlines())}
    a,b=stat(rows[0]),stat(rows[-1])
    return {'seconds': rows[-1]['unix']-rows[0]['unix'], 'avg_cores': (b['usage_usec']-a['usage_usec'])/1e6/(rows[-1]['unix']-rows[0]['unix']), 'periods': b['nr_periods']-a['nr_periods'], 'throttled_periods': b['nr_throttled']-a['nr_throttled'], 'throttled_seconds': (b['throttled_usec']-a['throttled_usec'])/1e6}

data={str(q):read(q) for q in (100,50)}
Path('review/o7/derived.json').write_text(json.dumps(data,indent=2)+'\n')
p=Path('LAB3.md');s=p.read_text()
old='### O7\n\n尚未完成。'
new=f'''### O7：迁移到小组项目

使用 IssueScope 当前工作区代码快照（基础提交 `d539c02b11f0f49ba85ce409e4a54b8c4ce6245f`，包含当时未提交修改），运行真实 `/api/issues/analyze`，一个 Python worker、绑 CPU 1、内存上限 512 MiB，禁用数据库及外部模型等集成，使用合成请求。指标测试 3 项通过，依赖版本见 `review/o7/requirements-frozen.txt`。先校准每次请求约 2.64 ms CPU，再以 152 rps 对比 CPUQuota 100% 与 50%，各 60 秒、同一进程。

两组各 9,090 次请求、均零错误；100% 配额全程 p99 为 13.72 ms，50% 为 24.57 ms；逐 30 秒的 p99 分别为 15.06/10.82 ms 与 13.58/69.87 ms。按 cgroup 首尾采样计算，100% 平均 {data['100']['avg_cores']:.3f} 核、节流 {data['100']['throttled_periods']}/{data['100']['periods']} 个周期；50% 平均 {data['50']['avg_cores']:.3f} 核、节流 {data['50']['throttled_periods']}/{data['50']['periods']} 个周期。采样窗口略长于压测，结果反映本次条件而非普遍倍数；50% 下虽平均占用低于半核，短周期突发仍可触发节流。详见 `runs/o7-calibration`、`runs/o7-q100`、`runs/o7-q50` 和 `review/o7/derived.json`。初次测试因缺异步测试插件失败，补齐后通过，失败记录也保留。
'''
assert old in s
p.write_text(s.replace(old,new,1))
