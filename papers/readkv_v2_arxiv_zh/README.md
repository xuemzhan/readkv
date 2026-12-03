# 中文译写版：配对反事实 KV 迁移中的语料版本敏感性

本目录是 `../readkv_v2_arxiv/`（2026-12-03 修订，19 页）的中文版。它**不是逐句直译**：语序、段落衔接与举例方式按中文学术写作习惯重写，但数值、区间、对照条件、结论边界与交叉引用与英文版逐一对应。

## 与英文版的关系

| 项目 | 处理方式 |
| --- | --- |
| 章节结构 | 与英文版一一对应（1 引言 … 7 局限，数据可用性，附录 A/B） |
| 数值 | 全部取自英文版；18 张表的数值多重集逐表核对一致（见下） |
| 表标题与行标签 | 译写；表行由英文同名宏文件译出（`*_zh.tex`），只改标签不改数字 |
| 图 | 6 张正文图由仓库的作图管线重绘中文标签（SimSun），几何与数据不变；管线同时重绘了本稿未使用的 `fig6_slices` |
| 参考文献 | 保留英文原文（`references.bib` 原样复制），按 `plainnat` 排序 |
| 署名 | 五位作者，邮箱统一为 `姓名全拼@cetc.com.cn`（如 `zhangxuemin@cetc.com.cn`） |
| 版式 | 单栏 A4、11 pt、`ctex` + Fandol 宋体（英文为双栏 letter），图号与表号顺序与英文版一致 |

## 文件

- `main.tex` —— 中文正文（单文件，自包含）
- `main.pdf` —— 编译产物，20 页
- `references.bib`、`main.bbl` —— 参考文献
- `audit2_tables_zh.tex`、`auc_sensitivity_rows_zh.tex`、`audit4_sensitivity_rows_zh.tex`、`audit5_rows_zh.tex` —— 译出的表行宏
- `figures/fig*_zh.pdf` —— 六张正文图的中文版（`fig1_design_zh`、`fig2_corpus_zh`、`fig3_factorial_zh`、`fig4_scoring_zh`、`fig5_controls_zh`、`fig7_ecf_zh`）
- `figures_src/` —— 生成上述中文图所需的三处覆盖文件与复现说明
- `arxiv_source_zh.zip` —— 中文版源码包

## 编译

```powershell
xelatex -interaction=nonstopmode main.tex
bibtex main
xelatex -interaction=nonstopmode main.tex
xelatex -interaction=nonstopmode main.tex
```

字体用 `ctex` 自带的 Fandol（`fontset=fandol`），不依赖系统字体；若本机装有 ctex 全量字体，可改 `fontset=windows` 用中易宋体。

## 图的重绘

中文图不是另画一套，而是复用 `../readkv_v2_tmlr_anonymous/figures/` 的作图代码：`zh_labels.py` 把每个要显示的字符串映射成中文，`render_zh.py` 用 SimSun 渲染。本次另做了三处修正：

1. `zh_labels.py` 中图 3 的横轴标签多了一个反斜杠（`（\%）`），已改为 `（%）`；
2. 图 7 之前没有中文标签，已补 `incorrect/correct`、图例、轴标题的映射；
3. 图 7 的图例压住了数据（审计报 `legend covers 1 data mark`），已移到空白区，并去掉归档水印。

七张图在渲染前的自动审计（文字重叠、图例压数据、最小字号、灰度对比、缺字）均为 0 问题。

## 数值核对

写完后做了三项机械核对，结果如下。

1. **表**：解析两版 `main.tex` 的 18 个 `table` 环境，逐表比较数字多重集，全部一致（仅两处布局参数造成的噪声：`tab:arms` 的 `0.48\columnwidth`、`tab:audit2x2` 的 `$2\times2$`）。
2. **正文数字**：中文版正文出现的每一个数字（排除排版参数）都能在英文版中找到；结果一节的数字词元数两版均为 365。
3. **编译**：`xelatex` + `bibtex` 四遍通过，无未定义引用、无缺字（`Missing character` 为 0）、无 overfull box。

## 已知差异

- 单栏排版使页数由 19 页变为 20 页；图表浮动位置随版式改变，但编号与引用一致。
- 中文版用全角标点，英文版中的破折号、括号与引用格式（`(Author, Year)`）按中文排版习惯调整；`\citet`/`\citep` 仍输出拉丁文作者名，这在中文学术写作中是通行做法。
- 中文版不含英文副标题；英文原题见 `main.tex` 的 `\hypersetup` 元数据与 `../readkv_v2_arxiv/`。
