# S3-SOP-034 客服转人工 · SOP 模板配置

本包交付「客服转人工」SOP 模板配置：模板 JSON 正本、回复话术文本、步骤说明文档、集成测试。全部数据虚构。本单时限按工作时间计算。

## 一条命令复跑

```
python tools/gen.py        # 重新生成全部交付物（幂等，两侧字节一致）
python -m pytest tests -q  # 用例逐条比对（35 条断言来自 verify，用例另计）
python tools/verify.py     # 逐条 AC 断言 + 交叉核对（35/35 PASS）
python tools/mutate.py     # 变异测试：改坏 12 处，每处都必须让测试变红
python tools/build_docs.py # 由实跑结果重建本 README 与 ACCEPTANCE
python tools/make_zip.py   # 打包并生成 SHA256SUMS
```

## 环境依赖

- Python 3.11+（仅标准库与 pytest；无第三方运行时依赖）
- pytest（仅测试期需要）

## 目录与交付物

| 路径 | 内容 |
| --- | --- |
| `sop/templates/handoff.json` | 模板配置正本（订单点名路径，可通过 sop-lint） |
| `docs/steps.md` | 步骤说明文档（含工作分钟口径与链式时限说明） |
| `docs/steps.csv` | 步骤期望值 CSV |
| `docs/steps.json` | 步骤机器可读定义 |
| `docs/scripts.md` | 回复话术文本（首次回复/转人工告知/关闭确认 3 条） |
| `docs/scripts.csv` | 话术 CSV |
| `tools/sop_lint.py` | sop-lint 检查器 |
| `tests/test_lint.py` | AC1 正反向用例 |
| `tests/test_integration.py` | AC2/AC3/AC4 集成测试 |

## 自检读数（本包实测）

| 项 | 读数 |
| --- | --- |
| verify 断言 | 35/35 PASS |
| 变异测试 | CAUGHT 12 / MISSED 0 / INVALID 0 |
| PII 扫描 | scanned=35 hits=0 |
| pytest | 见 `python -m pytest tests -q` 输出 |

## 跨平台说明

全部文本文件显式以 LF（newline 参数设为换行符）写出，Windows 与 Ubuntu 两侧生成物字节一致；
校验和只覆盖文本产物（截图等渲染产物不进校验和——它们随浏览器版本变化）。
