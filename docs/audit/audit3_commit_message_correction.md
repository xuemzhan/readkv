# commit 197509f message 更正（lab-lead，2026-12-03）

> 性质：更正文档。不改写已推送历史。

## 错误表述

commit `197509f` 的 message 中写有“E2 M0–M6 43 格”。该表述错误。

## 正确口径（来源：`docs/audit/audit3_remaining_tasks.md` §一，已核实）

- E2 新跑的 run 目录共 **36 个**：M0×3、M1×3、M2×3、M3×15、M4×6、M5×3、M6×3。
- M3 的 λ=1e-3 与 M4 的 n=120 复用 M0，**不计为新格**。
- GPU 已完成的产物应分列，不合并为单一“格数”：
  - E1：7 格（C1、C2 p0–p2、C3 p0–p2）
  - E2：36 个新 run 目录
  - E3：K1 3 格（scratch 实现）
  - E5：9 格（V0、V1、V2 各 3 seed；V3/V4 无产物）
- 导出数据集核对：`reports/data/gpu_experiments/audit3_v1/` 共 55 个 run（7 + 36 + 3 + 9），与上述一致。

## 处理

按规定，已推送历史不改写。本文件作为更正记录随文档提交入库。
