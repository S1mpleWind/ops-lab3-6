from pathlib import Path

p = Path('LAB3.md')
s = p.read_text()
old = '### O5～O7\n\n尚未完成。'
new = '''### O5：HAProxy 对照

使用 HAProxy 轮询三实例，主动 HTTP 检查间隔 1 秒、超时 500 ms、fall 3、rise 2；实际业务请求经过 HAProxy，辅助 lbd 仅供 scaler 注册。240 秒、167 rps 的停止及暂停故障实验，客户端 40,264 次请求中错误 381 次，缺口 10 秒；必做 lbd 对照为 182 次错误、缺口 6 秒。HAProxy 自身每秒采样的状态显示，停止后约 3.08 秒、暂停后约 5.17 秒首次观测为 DOWN；采样精度约 1 秒。具体检查策略、运行环境和采样都会影响结果，单次实验不能推及所有配置。

慢实例实验将 8102 CPU 配额降到 15% 持续约 120 秒；HAProxy 健康检查没有把它标记为 DOWN，40,264 次请求全部成功，全程客户端 p99 为 17.20 ms、没有缺口。这里只配置主动健康检查，没有配置业务延迟离群摘除；健康检查未摘除不能证明业务延迟没有变化。原始数据在 `runs/o5-c1`、`runs/o5-c3`，自身状态分析在 `review/o5/derived.json`；run3 摘要中 lbd 判定表属于辅助组件，不能当作 HAProxy 判定。

### O6～O7

尚未完成。'''
assert old in s
p.write_text(s.replace(old, new, 1))
