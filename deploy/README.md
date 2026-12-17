# 在单节点 K3s 上运行一次调度回放

这个实验运行一个普通 CPU Job。它不访问集群 API，不影响节点上的调度器。适用于已有 Docker、K3s 和 kubectl 的单机学习环境。

```sh
docker build -t k8s-gpu-scheduling-lab:local .
docker save k8s-gpu-scheduling-lab:local | sudo k3s ctr images import -
kubectl config current-context
kubectl create --dry-run=client -f deploy/job.yaml
```

确认当前上下文属于自己的实验集群，再创建任务。使用 generateName，允许多次对照运行。

```sh
job=$(kubectl create -f deploy/job.yaml -o name)
kubectl wait --for=condition=complete --timeout=90s "$job"
kubectl logs "$job"
python scheduler.py --seed 3 --jobs 300 --policy pack --backfill
```

对比两份 JSON。若出现 ErrImageNeverPull，先核对镜像标签和当前节点的 containerd 本地镜像列表。Job 完成 600 秒后由 TTL 控制器回收。多节点环境需要将镜像导入可能被选中的每台机器。CI 覆盖镜像构建和命令行示例，K3s 步骤需要额外的集群环境。
