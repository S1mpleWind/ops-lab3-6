"""Apply O2 only after mandatory-complete tag; default behavior remains unchanged."""
from pathlib import Path
import subprocess
root=Path('/home/sbse/lab3')
subprocess.run(['git','rev-parse','--verify','mandatory-complete'],cwd=root,check=True)
p=root/'cmd/scaler/main.go';s=p.read_text()
assert 'NodeSlots' not in s
s=s.replace('type options struct {','type options struct {\n\tNodeSlots int `json:"node_slots"`\n\tNodeDelay time.Duration `json:"node_delay"`',1)
s=s.replace('func (o *options) check() error {','func (o *options) check() error {\n\tif o.NodeSlots < 0 || o.NodeDelay < 0 { return errors.New("node-slots and node-delay must be nonnegative") }',1)
s=s.replace('flag.Parse()','flag.IntVar(&o.NodeSlots, "node-slots", 0, "O2: existing-node slots; 0 disables node wait")\n\tflag.DurationVar(&o.NodeDelay, "node-delay", 240*time.Second, "O2: extra wait for instances beyond existing-node slots")\n\tflag.Parse()',1)
needle='\ts.insts = append(s.insts, in)\n\ts.logInst(in, "created", why)'
assert s.count(needle)==1
s=s.replace(needle,'\t// O2: model unavailable node capacity before image pulling; count reserved slots too.\n\tif delay := nodeWait(s.opt.NodeSlots, len(s.insts), s.opt.NodeDelay); delay > 0 {\n\t\tin.pullUntil = in.pullUntil.Add(delay)\n\t\twhy += fmt.Sprintf("; node capacity wait %s", delay)\n\t}\n'+needle,1)
s+='\n// nodeWait keeps the original fast path when slots is zero or capacity remains.\nfunc nodeWait(slots, reserved int, delay time.Duration) time.Duration {\n if slots > 0 && reserved >= slots { return delay }; return 0\n}\n'
p.write_text(s)
(root/'cmd/scaler/node_wait_test.go').write_text('''package main
import("testing";"time")
func TestNodeWaitCapacityBoundary(t *testing.T){
 for _,tc:=range []struct{slots,reserved int;want time.Duration}{{0,8,0},{2,0,0},{2,1,0},{2,2,240*time.Second},{2,3,240*time.Second}}{
  if got:=nodeWait(tc.slots,tc.reserved,240*time.Second);got!=tc.want{t.Fatalf("slots=%d reserved=%d got=%s want=%s",tc.slots,tc.reserved,got,tc.want)}
 }
}
func TestNodeWaitRejectsNegativeOptions(t *testing.T){
 for _,o:=range []options{{NodeSlots:-1},{NodeDelay:-time.Second}}{
  if o.check()==nil{t.Fatal("negative node capacity settings accepted")}
 }
}
''')
print('O2 source patch applied')
