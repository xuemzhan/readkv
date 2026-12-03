# arXiv 投稿副本（署名邮箱统一为 cetc.com.cn）

本目录是 `../readkv_v2_arxiv/` 的**逐字副本**，唯一改动是把五位作者署名脚注中的邮箱换成
`姓名全拼@cetc.com.cn`（拼音连写、小写，姓在前）：

| 作者 | 原邮箱 | 本副本 |
| --- | --- | --- |
| Zhang Xuemin | zxm0813@gmail.com | zhangxuemin@cetc.com.cn |
| Zhong Liheng | lihengzhong@berkeley.edu | zhongliheng@cetc.com.cn |
| Hu Liangbin | huliangbing2000@163.com | huliangbin@cetc.com.cn |
| Yu Junpeng | yujunpeng@cetc.com.cn | yujunpeng@cetc.com.cn（未变，本就符合规则） |
| Yi Kun | yikun@bit.edu.cn | yikun@cetc.com.cn |

正文、摘要、表格数值、图、参考文献与交叉引用均未改动。`git diff --no-index` 显示
`main.tex` 仅 `\author` 块不同，其余逐字节相同。

## 文件

- `main.tex` —— 与 `../readkv_v2_arxiv/main.tex` 相同的源文件（仅邮箱不同）
- `main.pdf` —— 由本目录源文件编译，19 页，与 `../readkv_v2_arxiv/main_audit5.pdf` 逐页文本一致
- `main.bbl`、`references.bib` —— 参考文献
- `audit2_tables.tex`、`auc_sensitivity_rows.tex`、`audit4_sensitivity_rows.tex`、`audit5_rows.tex` —— 由账本生成的表行
- `figures/*.pdf` —— 六张图（原样复制）
- `arxiv_source_cetc.zip` —— 可直接上传 arXiv 的源码包

## 编译

```powershell
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

## 核对

- 首页五位作者邮箱均为 `姓名全拼@cetc.com.cn`，全文检索无 `gmail`、`berkeley`、`163.com`、`bit.edu` 残留，也无旧用户名（`zxm0813`、`lihengzhong`、`huliangbing2000`）。
- 与原始 PDF 的正文文本一致（差异仅为邮箱字符串）。
