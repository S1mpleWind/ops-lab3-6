from pathlib import Path
p=Path('/home/sbse/lab3/LAB3.md');s=p.read_text()
a='样本峰值发送滞后最高达毫秒级，且p99仅统计成功请求；具体警告见各`steps.csv`。'
b='三组长曲线的峰值发送滞后p99为8.52～10.76ms，压测端出现发送滞后警告；成功请求p99不包含失败和未发送请求，不能单独代表用户体验。具体见各`steps.csv`。'
if s.count(a)!=1:raise SystemExit('not unique')
p.write_text(s.replace(a,b))
