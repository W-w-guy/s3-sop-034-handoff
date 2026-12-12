# -*- coding: utf-8 -*-
"""本单专属断言探针。工单 AC 与通用组的错位：
  AC2 = 冻结时间测试（17:55 发起 → 下一工作日 09:10）——通用 due 组已覆盖，这里补边界三值
  AC3 = 第②步未选需转交时第③步自动跳过
  AC4 = 第④步选择需要补充时调用一次知识缺口接口（mock 断言）
"""
from datetime import datetime

import engine as E

REPLY = {"checklist_all_confirmed": True, "回复方式": "文字"}


def due():
    """AC2：主判据 + 三个边界值（恰好 18:00 / 溢出 1 分钟 / 周六发起）。"""
    rows = []

    def due_of(at):
        return E.step_of(E.on_event(E.make_event(at=at)), "S01")["due_at"]

    d1755 = due_of(datetime(2026, 12, 11, 17, 55))
    d1745 = due_of(datetime(2026, 12, 11, 17, 45))
    d1746 = due_of(datetime(2026, 12, 11, 17, 46))
    dsat = due_of(datetime(2026, 12, 12, 10, 0))
    d1000 = due_of(datetime(2026, 12, 11, 10, 0))
    rows.append(("P01 周五 17:55 发起，接单截止落在下一工作日 09:10",
                 d1755 == "2026-12-14T09:10", "17:55 -> %s" % d1755))
    rows.append(("P02 边界：17:45+15 分钟恰好停在当日 18:00（不溢出）",
                 d1745 == "2026-12-11T18:00", "17:45 -> %s" % d1745))
    rows.append(("P03 边界：17:46+15 分钟溢出 1 分钟到周一 09:01",
                 d1746 == "2026-12-14T09:01", "17:46 -> %s" % d1746))
    rows.append(("P04 边界：周六发起从周一 09:00 起算得 09:15",
                 dsat == "2026-12-14T09:15", "周六 10:00 -> %s" % dsat))
    rows.append(("P05 边界：工作日 10:00 起算为 10:15（不跨边界）",
                 d1000 == "2026-12-11T10:15", "10:00 -> %s" % d1000))
    d = datetime.strptime(d1755, "%Y-%m-%dT%H:%M")
    rows.append(("P06 跨的是周末而不是日历日（09:10 落在周一）", d.weekday() == 0,
                 "weekday=%d（0=周一）" % d.weekday()))
    return rows


def cond_skip():
    """AC3：无需转交 → 第③步 skipped；需转交 → pending；尚未回复 → 仍 pending（不提前跳过）。"""
    rows = []
    i = E.on_event(E.make_event())
    ok, code, _ = E.complete_step(i, "S02", dict(REPLY, **{"是否需转交": "无需转交"}))
    s = E.step_of(i, "S03")
    rows.append(("P07 选「无需转交」时第③步 skipped", ok and s["status"] == "skipped",
                 "code=%s status=%s" % (code, s["status"])))
    rows.append(("P08 跳过原因逐字等于模板声明",
                 s.get("skip_reason") == "第②步未选择「需转交」，转交步骤自动跳过",
                 "原因=%r" % s.get("skip_reason")))
    i2 = E.on_event(E.make_event())
    E.complete_step(i2, "S02", dict(REPLY, **{"是否需转交": "需转交"}))
    rows.append(("P09 反证：选「需转交」时第③步仍 pending",
                 E.step_of(i2, "S03")["status"] == "pending",
                 "status=%s" % E.step_of(i2, "S03")["status"]))
    i3 = E.on_event(E.make_event())
    rows.append(("P10 边界：尚未回复时第③步保持 pending（不提前跳过）",
                 E.step_of(i3, "S03")["status"] == "pending",
                 "status=%s" % E.step_of(i3, "S03")["status"]))
    ok3, code3, _ = E.complete_step(i3, "S02", dict(REPLY))
    rows.append(("P11 边界：不填「是否需转交」被门禁拦（不默认成无需转交）",
                 (not ok3) and code3 == "missing_required_fields", "code=%s" % code3))
    return rows


def mock_call():
    """AC4：选「是」调用一次知识缺口接口；选「否」一次都不调；不填被拦。"""
    rows = []
    E.reset_mock()
    i = E.on_event(E.make_event())
    E.complete_step(i, "S02", dict(REPLY, **{"是否需转交": "无需转交"}))
    ok, code, _ = E.complete_step(i, "S04", {"checklist_all_confirmed": True,
                                             "是否需要补充 FAQ 或知识条目": "是"})
    calls = E.mock_calls("kb.gap_create")
    rows.append(("P12 选「是」时知识缺口接口恰好被调用 1 次", ok and len(calls) == 1,
                 "code=%s kb.gap_create=%d 次" % (code, len(calls))))
    rows.append(("P13 调用载荷带本单工单号", bool(calls) and calls[0]["payload"].get("ticket_id") == "HT-2026-0001",
                 "ticket_id=%r" % (calls[0]["payload"].get("ticket_id") if calls else None)))
    rows.append(("P14 当日总调用数为 1（无多余调用）", len(E.mock_calls()) == 1,
                 "总调用=%d" % len(E.mock_calls())))
    E.reset_mock()
    i2 = E.on_event(E.make_event())
    E.complete_step(i2, "S02", dict(REPLY, **{"是否需转交": "无需转交"}))
    ok2, code2, _ = E.complete_step(i2, "S04", {"checklist_all_confirmed": True,
                                                "是否需要补充 FAQ 或知识条目": "否"})
    n2 = len(E.mock_calls("kb.gap_create"))
    rows.append(("P15 反证：选「否」时一次都没调", ok2 and n2 == 0,
                 "code=%s kb.gap_create=%d 次" % (code2, n2)))
    i3 = E.on_event(E.make_event())
    E.complete_step(i3, "S02", dict(REPLY, **{"是否需转交": "无需转交"}))
    ok3, code3, _ = E.complete_step(i3, "S04", {"checklist_all_confirmed": True})
    rows.append(("P16 边界：不填该字段被门禁拦（不默认成否）",
                 (not ok3) and code3 == "missing_required_fields", "code=%s" % code3))
    return rows


PROBES = {"due": due, "cond_skip": cond_skip, "mock_call": mock_call}
