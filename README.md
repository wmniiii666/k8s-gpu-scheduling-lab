# GPU 调度实验室 · 装箱、分散与队列回填

当 4 张卡分散在不同主机时，单机 4 卡任务仍得排队。用同一批任务比较四组调度策略，检查资源碎片、尾延迟和公平性。另附一项可单独运行的 CUDA 设备实验。

[实验记录](results/) · [测试与 AI 协作](AI_USAGE.md) · [术语](GLOSSARY.md) · [CI](.github/workflows/ci.yml)

![各档实验指标对比，详细样本与口径见下表](results/comparison.png)

## 数据流

```mermaid
flowchart LR
    A[固定种子任务流] --> B[到达或完成事件]
    B --> C{队首能放下吗}
    C -->|能| D[装箱或分散]
    C -->|不能| E[等待或检查后续任务]
    D --> F[更新主机余量与完成堆]
    E --> F
    F --> G[逐任务落点与等待分位数]
```

## 运行

核心工具只用 Python 3.12 标准库。在仓库根目录执行。

```sh
python -m unittest -v
python scheduler.py --policy pack --backfill --placements
python experiment.py
```

也可以在容器里跑相同示例。

```sh
docker build -t k8s-gpu-scheduling-lab .
docker run --rm --read-only k8s-gpu-scheduling-lab --policy pack --backfill
```

## 实验一 · 相同输入下的队列延迟

4 台同构主机，每台 4 张卡。每个种子生成 300 个单机任务，卡数从 `[1,1,1,2,2,4]` 抽取，运行 3 至 25 秒，到达间隔 0 至 4 秒。时钟按事件跳转，同一时刻先回收资源，再处理到达。以下是 [20 轮仿真](results/sweep.csv) 各项指标的算术平均值，每个策略使用相同的 6,000 个任务。

| 放置策略 | 队列 | P95 等待均值 s | 最长等待均值 s | 资源碎片时间 s | 卡时利用率 |
| --- | --- | ---: | ---: | ---: | ---: |
| 分散 | FIFO | 25.25 | 31.65 | 174.3 | 75.44% |
| 分散 | 回填 | 19.45 | 45.65 | 112.9 | 76.33% |
| 装箱 | FIFO | 21.30 | 27.30 | 108.5 | 75.60% |
| 装箱 | 回填 | 13.70 | 33.50 | 51.3 | 76.54% |

装箱优先选择剩余容量最少且放得下的主机，分散则相反。回填允许后续小任务越过暂时放不下的队首。装箱开启回填后，P95 等待均值下降 35.7%，最长等待均值却增加了 6.2 秒。对有时限的大任务，下一步值得测的是预留最早启动时间或按等待时长提权。

**最小反例**　单机 4 卡，先跑 3 卡任务 10 秒。第 1 秒提交 4 卡任务，第 2 秒提交 1 卡短任务。严格 FIFO 下，短任务要等到第 15 秒。回填让它第 2 秒就开始。见 [回归测试](test_scheduler.py)。

## 实验二 · CUDA 内核实测

在 NVIDIA GeForce RTX 3050 Laptop GPU 上跑 [向量相加](vector_add.cu)。输入为 4,194,307 个 FP32 元素，最后一个线程块只处理余数。每档预热 5 次，使用 CUDA Event 计时 31 次，与 NumPy 逐元素比较。所有档位最大绝对误差均为 0。

| 每块线程数 | 核函数中位耗时 ms | 有效带宽 GB/s |
| ---: | ---: | ---: |
| 32 | 0.4168 | 120.77 |
| 128 | 0.3142 | 160.20 |
| 256 | 0.2949 | 170.67 |
| 512 | 0.2857 | 176.17 |

需要 CUDA 12 和兼容驱动。在隔离的 Python 3.12 环境中执行。CPU 测试和默认镜像无需安装 CuPy。

```sh
python -m pip install -r requirements-cuda.txt
python cuda_probe.py
RUN_CUDA=1 python -m unittest test_cuda
```

PowerShell 可先设置 `$env:RUN_CUDA='1'`。带宽按两读一写共 12 字节/元素计算，计时不含编译与主机传输。[原始事件记录](results/cuda.json) 包含每次耗时。显卡功耗状态和运行顺序会影响结果，不能据此给所有 GPU 选择线程块大小。

## 与 Kubernetes 的关系和限制

可选的 [K3s Job 演练](deploy/README.md) 将固定种子的任务回放打包为一次性作业，并与本地结果核对。

调度器将扩展资源 `nvidia.com/gpu` 简化成整数槽位，先检查单机能否满足请求，再对可行节点打分。参考 [Kubernetes GPU 调度](https://kubernetes.io/docs/tasks/manage-gpus/scheduling/schedule-gpus/) 和 [Volcano 调度器](https://volcano.sh/en/docs/scheduler_introduction/)。这里没有接入真实的调度周期、跨节点通信、拓扑亲和性、MIG 或抢占。回填未预留队首容量，持续到达的小任务可能让大任务长期等待。单卡微基准独立于仿真，不用于推断线上模型吞吐。


## 边界复测

运行 `python scheduler.py --backfill --max-skip-wait 10`。某个放不下的任务已等待至少 10 秒时，本轮停止让后面的任务超越它。该值只限制新插队，无法撤回已运行的任务，因而不保证十秒内必定启动。上表未启用此选项，保持原始实验可比。

## 权利说明

© 2026 wmniiii666。保留所有权利。依赖项遵循各自的许可条款。
