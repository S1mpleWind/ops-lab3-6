# O4 设计与资料来源（准备阶段，尚未执行）

- 使用官方 k3s v1.37.2+k3s1 单节点，安装包和离线镜像 SHA256 已与发布校验文件一致。
- 必做完成并标记 mandatory-complete 后安装；不复用正在执行必做的服务进程。
- 应用 CPU request/limit=250m，内存上限128MiB，HPA min=2/max=4、CPU目标70%；应用预热60s。
- 独立启动器仅将应用绑定CPU1，保留主机压测CPU0口径；Kubernetes控制面自身开销仍会使环境与必做有差别，需在结论中说明。
- 镜像本地导入，imagePullPolicy=Never，因此真实拉镜像时间接近缓存路径，不人工伪造20s拉取；按实测事件分解与scaler的差异。
- readinessProbe每1s检查，连续2次成功；不配置会误杀预热进程的livenessProbe。
- HPA未覆盖默认behavior，记录实际控制器、Metrics Server参数和采样周期。读取Pod/HPA/Endpoints状态与事件，单独计算Pod生命周期，不把缺少scaler实例记录时的0实例·分钟当真。
- 保留原始kubectl JSON、事件、指标、客户端CSV、部署清单和镜像构建材料。Kubeconfig、集群令牌与证书不进入作业仓库或备份包。

参考：
- https://docs.k3s.io/installation/configuration
- https://docs.k3s.io/cli/server
- https://github.com/k3s-io/k3s/releases/tag/v1.37.2%2Bk3s1
- https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/

官方文档说明CPU初始化期默认5分钟、初始就绪延迟默认30秒；解释时结合实际版本参数及Pod状态，不能只由默认值推断每个Pod一定等待5分钟才能伸缩。

实际执行口径补充：API server 为满足本机 Pod 通信监听 16443，实验期间用独立的临时主机防火墙链阻止该端口从 eth0 进入，脚本结束时移除自己创建的链；没有放通云安全组。流量经 lbd 转发到 Kubernetes ClusterIP，再由 Service 分配给 Pod；与必做 lbd 直接按请求轮询各后端的路径不同，连接复用和 Service 分配都可能影响对照，不能把所有差异归因于 HPA。监控查询与 Pod 状态采样独立保存。
