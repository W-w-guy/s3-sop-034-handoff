# ACCEPTANCE — 逐条验收标准判定

每条 AC 的四元组：**原文 / 判定方式 / 复核命令 / 实际输出原文**。
「实际输出原文」是 `python tools/verify.py` 在交付包内的真实 stdout，逐字抄录、未经修改。

## AC1

**原文**：sop-lint 检查通过，导入后可以成功发布

**判定方式**：sop-lint 检查通过，导入后可以成功发布 —— 另用两条独立验证路径：路径一跑 sop_lint 命令行，路径二用引擎 lint_template() 重算（V03）；边界压在 E03 取 2 个步骤（下限 5）与 E04 取 1 条检查项（下限 2，差一）上；反向对照：检查器恒返回无错后 test_ac1_lint_e01_missing_field 必须变红（变异 M9 实测 CAUGHT）；全称断言：13 类规则逐条各有一条反例、四个断言逐个比对。

**复核命令**：`python tools/verify.py`

**实际输出原文**：

[PASS] [AC1] V01 sop-lint 0 error rc=0 lint=LINT 0 error / 0 warn
[PASS] [AC1] V02 发布成功 PUBLISH OK {"version": "1.0.0", "warns": 0}
[PASS] [AC1] V03 模板零 error（引擎自算） errors=0
[PASS] [AC1] V04 lint 正反向用例 lint pytest 19 passed 0 failed
[PASS] [AC1] V40 全量 pytest 42 passed / 0 failed
[PASS] [AC1] V50 PII 扫描 0 命中 hits=0

## AC2

**原文**：冻结时间测试：工作日 17:55 发起的转人工，接单截止落在下一工作日 09:10

**判定方式**：冻结时间测试：工作日 17:55 发起的转人工，接单截止落在下一工作日 09:10 —— 另用两条独立验证路径：路径一读实例第①步 due_at 字段（P01），路径二读 docs/steps.csv 这个独立数据源逐行比对（V21）；边界压在 17:45 与 17:46 两个值上（17:45+15 分钟恰好停在当日 18:00，17:46 溢出到下一工作日 09:01，差一分钟），另测周六 10:00 发起从周一 09:00 起算得 09:15（P04）；反向对照：把工时边界 left<=avail 改成 left<avail 后 P02 必须变红（变异 M3 实测 CAUGHT）；全称断言：5 个步骤逐条比对、两两不同、09:10 落在周一个别断言。

**复核命令**：`python tools/verify.py`

**实际输出原文**：

[PASS] [AC2] V20 引擎重算 == 手写字面量表 steps=5 不一致=0 
[PASS] [AC2] V21 CSV 期望值 == 手写字面量表 csv 行数=5 不一致=0
[PASS] [AC2] V22 两个源之间互相一致（CSV 与引擎） 两侧相同=True
[PASS] [AC2] V23 时间基准参与推算（基准挪 1 天后截止必须变化） 触发基准步骤=1 未变化=0 
[PASS] [AC2] P01 周五 17:55 发起，接单截止落在下一工作日 09:10 17:55 -> 2026-12-14T09:10
[PASS] [AC2] P02 边界：17:45+15 分钟恰好停在当日 18:00（不溢出） 17:45 -> 2026-12-11T18:00
[PASS] [AC2] P03 边界：17:46+15 分钟溢出 1 分钟到周一 09:01 17:46 -> 2026-12-14T09:01
[PASS] [AC2] P04 边界：周六发起从周一 09:00 起算得 09:15 周六 10:00 -> 2026-12-14T09:15
[PASS] [AC2] P05 边界：工作日 10:00 起算为 10:15（不跨边界） 10:00 -> 2026-12-11T10:15
[PASS] [AC2] P06 跨的是周末而不是日历日（09:10 落在周一） weekday=0（0=周一）

## AC3

**原文**：第②步未选需转交时第③步自动跳过（测试）

**判定方式**：第②步未选需转交时第③步自动跳过 —— 另用两条独立验证路径：路径一读第③步 status（P07），路径二读 skip_reason 原文与 i['skipped'] 列表（P08）；边界压在「无需转交」与「需转交」两个值上（前者必须 skipped、后者必须 pending），另测尚未回复时必须保持 pending 而非提前跳过（P10）；反向对照：把条件 expect 改反后 P07 必须变红（变异 M4 实测 CAUGHT）；全称断言：5 个步骤逐个断言状态、跳过原因逐字相等。

**复核命令**：`python tools/verify.py`

**实际输出原文**：

[PASS] [AC3] P07 选「无需转交」时第③步 skipped code=ok status=skipped
[PASS] [AC3] P08 跳过原因逐字等于模板声明 原因='第②步未选择「需转交」，转交步骤自动跳过'
[PASS] [AC3] P09 反证：选「需转交」时第③步仍 pending status=pending
[PASS] [AC3] P10 边界：尚未回复时第③步保持 pending（不提前跳过） status=pending
[PASS] [AC3] P11 边界：不填「是否需转交」被门禁拦（不默认成无需转交） code=missing_required_fields

## AC4

**原文**：第④步选择需要补充时调用一次知识缺口接口（mock 断言）

**判定方式**：第④步选择需要补充时调用一次知识缺口接口 —— 另用两条独立验证路径：路径一读 mock_calls('kb.gap_create') 的实际调用次数（P12），路径二读当日总调用数 len(mock_calls())（P14）并核对载荷里的工单号（P13）；边界压在选「是」与选「否」两个值上（是 必须 1 次、否 必须 0 次），另测不填该字段必须被门禁拦下（P16）；反向对照：把条件放宽成「是或否都调用」后 P15 必须变红（变异 M6 实测 CAUGHT）；全称断言：5 个步骤逐个断言状态、调用次数逐个核对。

**复核命令**：`python tools/verify.py`

**实际输出原文**：

[PASS] [AC4] P12 选「是」时知识缺口接口恰好被调用 1 次 code=ok kb.gap_create=1 次
[PASS] [AC4] P13 调用载荷带本单工单号 ticket_id='HT-2026-0001'
[PASS] [AC4] P14 当日总调用数为 1（无多余调用） 总调用=1
[PASS] [AC4] P15 反证：选「否」时一次都没调 code=ok kb.gap_create=0 次
[PASS] [AC4] P16 边界：不填该字段被门禁拦（不默认成否） code=missing_required_fields

## 汇总

```
SUMMARY 35/35 PASS
MUTATION SUMMARY  CAUGHT 12 / MISSED 0 / INVALID 0
```
