from pathlib import Path
p=Path('/home/sbse/lab3/LAB3.md');s=p.read_text()
a='查询覆盖窗口、抓取及生命周期统计不同，不能直接视作相同计数，应按时间戳交叉核对。'
b='10分钟窗口从19:06:04开始，覆盖前一轮发布的末段；8101和8102在该窗口内各包含一次旧版本到新实例的启动时间变化。单独对自愈480秒查询时，三个实例均各变化6次，与systemd一致。证据见`runs/d2-heal/prometheus/prior-window-start-times.json`和`review/analyze-d2.py`；不同窗口不能直接比较。'
if s.count(a)!=1:raise SystemExit('target text not unique')
p.write_text(s.replace(a,b))
