// O4 launcher pins only the application to CPU 1, matching the systemd experiments.
package main
import("os";"syscall";"unsafe";"fmt")
func main(){
 mask:=[]byte{2,0,0,0,0,0,0,0}
 _,_,err:=syscall.RawSyscall(syscall.SYS_SCHED_SETAFFINITY,0,uintptr(len(mask)),uintptr(unsafe.Pointer(&mask[0])))
 if err!=0 {fmt.Fprintln(os.Stderr,err);os.Exit(1)}
 if e:=syscall.Exec("/enrolld",append([]string{"/enrolld"},os.Args[1:]...),os.Environ());e!=nil{panic(e)}
}
