# 中文图的重绘脚本（覆盖层）

`figures/` 下的中文图由 `../../readkv_v2_tmlr_anonymous/figures/` 的同一套作图代码生成，
本目录只放三处改动的文件。复现步骤：

```powershell
# 1) 复制整套作图代码到一个工作目录
Copy-Item ../../readkv_v2_tmlr_anonymous/figures/* <work>/figures -Recurse
Copy-Item ../../readkv_v2_tmlr_anonymous/{results.json,evaluation.json} <work>
# 2) 用本目录的三个文件覆盖 <work>/figures 中的同名文件
# 3) 渲染
cd <work>/figures; python render_zh.py
# 4) 把 *_zh.pdf 复制回本目录的 figures/
```

三处改动：

1. `zh_labels.py` —— 图 3 的横轴标签 `（\%）` 改为 `（%）`；补图 7 的中文标签
   （`incorrect/correct`、两条图例、两个坐标轴标题）。
2. `render_zh.py` —— 把 `gen_fig7_ecf_validity` 加入 `MODULES`；在每个模块 `main()` 前
   重新应用 CJK 字体（`gen_fig7` 在导入时调用的 `use_style()` 会把字体改回 Times New Roman，
   导致 `判对/判错` 缺字）。
3. `gen_fig7_ecf_validity.py` —— 图注脚注 `stamp=False`（去掉归档水印）；图例从
   `upper left` 移到 `center left`，避开数据（原审计报 `legend covers 1 data mark`）。

渲染自检（文字重叠、图例压数据、最小字号、灰度对比、缺字）在改动后为 0 问题；
七张中文图与其英文版共享同一几何与同一份数值。
