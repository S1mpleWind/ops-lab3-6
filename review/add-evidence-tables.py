from pathlib import Path
p=Path('/home/sbse/lab3/LAB3.md');s=p.read_text()
marker='## 5. 任务 D：发布与自愈'
addition='''### C3 按实例延迟核对

在负载开始后70–170秒的注入窗口内，对Prometheus按backend计算的每秒p99估算值取时间中位数：不摘除时8101为18.78ms、限额至15%的8102为41.36ms、8103为18.90ms。计算方法见`review/analyze-c3.py`，原始查询和结果见`runs/c3-slow/prometheus/backend_p99.json`。该时间中位数不是合并请求样本的整体p99。全程客户端p99：不摘除17.54ms，离群摘除16.50ms；两组均无200ms缺口。离群摘除后8102在注入后69秒首次被摘除，共摘除2次；复核表见`review/C3-review.md`。

'''
if s.count(marker)!=1:raise SystemExit('C3 insertion point ambiguous')
s=s.replace(marker,addition+marker)
marker='## 6. 分析问题'
addition='''### D1 发布时长与结果对照

| 做法 | 替换动作跨度 | 从首次新实例创建到全部新实例首次就绪 | 到最后旧实例停止 | 错误数 | 缺口 |
|---|---:|---:|---:|---:|---:|
| 直接替换 | 约10.1秒（30.7→40.8秒） | 约72.2秒（30.7→102.9秒） | 约10.1秒 | 9269 | 68秒 |
| 就绪加排空 | 逐个完成 | 约255.2秒（30.6→285.8秒） | 约257.5秒（30.6→288.1秒） | 0 | 0秒 |

时间来自第5节实例表，原始文件为各自`instances.csv`。直接替换的动作跨度不含脚本最后的5秒等待，也不代表新版本已经可用；就绪和旧实例停止是不同结束口径。

'''
if s.count(marker)!=1:raise SystemExit('D1 insertion point ambiguous')
s=s.replace(marker,addition+marker)
p.write_text(s)
print('Added C3 and D1 evidence tables')
