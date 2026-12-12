# -*- coding: utf-8 -*-
"""AC2 / AC3 / AC4 集成测试。虚构会员与虚构工单，不含真实个人信息。"""
import copy
import json
import os
import sys
from datetime import datetime

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import engine as E  # noqa: E402

SHIPPED = os.path.join(ROOT, "sop", "templates", "handoff.json")
OWNER = E.SPEC["smoke_owner"]
FRI_1755 = datetime(2026, 12, 11, 17, 55)   # 虚构：周五 17:55，非临近下班边界


def inst(**kw):
    return E.on_event(E.make_event(**kw))


# ---------------- AC2：冻结时间测试 ----------------
def test_ac2_friday_1755_due_is_next_workday_0910():
    """工单 AC2 的判据点：工作日 17:55 发起，接单截止落在下一工作日 09:10。"""
    i = inst()
    assert E.step_of(i, "S01")["due_at"] == "2026-12-14T09:10"


def test_ac2_crosses_weekend_not_next_calendar_day():
    """反向对照：周五 17:55 的下一「自然日」是周六——若按自然小时算会得 09:10 在周六。
    这里断言星期几，确保跨的是周末而不是日历日。"""
    i = inst()
    d = datetime.strptime(E.step_of(i, "S01")["due_at"], "%Y-%m-%dT%H:%M")
    assert d.weekday() == 0, d.weekday()          # 0 = 周一
    assert d.strftime("%Y-%m-%dT%H:%M") == "2026-12-14T09:10"


def test_ac2_exactly_hits_1800():
    """边界：17:45 + 15 分钟恰好 18:00，应停在当日 18:00，不溢出到次工作日。"""
    i = inst(at=datetime(2026, 12, 11, 17, 45))
    assert E.step_of(i, "S01")["due_at"] == "2026-12-11T18:00"


def test_ac2_one_minute_over_1800_spills_to_next_workday():
    """边界：17:46 + 15 分钟 = 18:01，超 1 分钟必须顺延到下一工作日 09:01。"""
    i = inst(at=datetime(2026, 12, 11, 17, 46))
    assert E.step_of(i, "S01")["due_at"] == "2026-12-14T09:01"


def test_ac2_request_on_saturday_starts_monday_0900():
    """边界：周六发起，计时从周一 09:00 开始 → 09:15。"""
    i = inst(at=datetime(2026, 12, 12, 10, 0))
    assert E.step_of(i, "S01")["due_at"] == "2026-12-14T09:15"


def test_ac2_within_work_hours_is_linear():
    """边界：工作日 10:00 发起 → 10:15（不跨任何边界）。"""
    i = inst(at=datetime(2026, 12, 11, 10, 0))
    assert E.step_of(i, "S01")["due_at"] == "2026-12-11T10:15"


def test_ac2_s02_is_30_work_minutes_after_take():
    """第②步以第①步真实完成时刻为基准：09:10 → 09:40。"""
    i = inst()
    i["ctx"]["step_done"]["S01"] = datetime(2026, 12, 14, 9, 10)
    E.refresh_due(i)
    assert E.step_of(i, "S02")["due_at"] == "2026-12-14T09:40"


def test_ac2_chained_workday_after_excludes_start_day():
    """边界：第②步 09:40 完成后「1 个工作日内」→ 次工作日 09:40，而不是当日 09:40。"""
    rows = E.chain_example()
    got = {r["step_id"]: r["expected_due"] for r in rows}
    assert got["S03"] == "2026-12-15T09:40"
    assert got["S04"] == "2026-12-15T09:40"


def test_ac2_s05_has_no_fake_deadline():
    """S05 无固定时限，必须如实写「—」，不能编一个截止时刻。"""
    assert E.step_of(inst(), "S05")["due_at"] == "—"


def test_ac2_shipped_json_and_csv():
    import csv
    t = json.load(open(SHIPPED, encoding="utf-8"))
    assert len(t["steps"]) == 5
    assert t["trigger"]["event"] == "faq.handoff_requested"
    assert t["cancel_on"] == "handoff.withdrawn"
    rows = list(csv.DictReader(open(os.path.join(ROOT, "docs", "steps.csv"), encoding="utf-8")))
    assert {r["step_id"]: r["expected_due"] for r in rows}["S01"] == "2026-12-14T09:10"


def test_ac2_first_step_assigned_to_front_desk():
    i = inst()
    assert i["steps"][0]["step_id"] == "S01"
    assert i["steps"][0]["assignee"] == OWNER
    assert i["owner_role"] == "前台"


# ---------------- AC3：第②步未选需转交时第③步自动跳过 ----------------
def _reply(i, handoff):
    ok, code, d = E.complete_step(i, "S02", {"checklist_all_confirmed": True,
                                             "回复方式": "文字",
                                             "是否需转交": handoff})
    assert ok, (code, d)
    return i


def test_ac3_no_handoff_skips_s03():
    i = _reply(inst(), "无需转交")
    s = E.step_of(i, "S03")
    assert s["status"] == "skipped"
    assert s["skip_reason"] == "第②步未选择「需转交」，转交步骤自动跳过"
    assert "S03" in i["skipped"]


def test_ac3_handoff_keeps_s03_pending():
    """反向对照：选「需转交」时必须生成，否则「未选即跳过」不可区分。"""
    i = _reply(inst(), "需转交")
    assert E.step_of(i, "S03")["status"] == "pending"


def test_ac3_before_reply_s03_is_pending():
    """边界：还没回复时条件未定，S03 应保持 pending，不能提前跳过。"""
    assert E.step_of(inst(), "S03")["status"] == "pending"


def test_ac3_handoff_field_is_required():
    """边界：不填「是否需转交」必须被门禁拦下，不能默认成无需转交。"""
    i = inst()
    ok, code, _ = E.complete_step(i, "S02", {"checklist_all_confirmed": True,
                                             "回复方式": "文字"})
    assert not ok and code == "missing_required_fields"


def test_ac3_shipped_json_marks_s03_conditional():
    t = json.load(open(SHIPPED, encoding="utf-8"))
    s03 = [s for s in t["steps"] if s["id"] == "S03"][0]
    assert s03["conditional"] == {"key": "need_handoff", "expect": True}
    assert s03["skip_reason"]


# ---------------- AC4：第④步选择需要补充时调用一次知识缺口接口 ----------------
def test_ac4_yes_calls_gap_api_exactly_once():
    E.reset_mock()
    i = _reply(inst(), "无需转交")
    ok, code, d = E.complete_step(i, "S04", {"checklist_all_confirmed": True,
                                             "是否需要补充 FAQ 或知识条目": "是"})
    assert ok, (code, d)
    calls = E.mock_calls("kb.gap_create")
    assert len(calls) == 1, calls
    assert calls[0]["payload"]["ticket_id"] == "HT-2026-0001"
    assert len(E.mock_calls()) == 1


def test_ac4_no_never_calls_gap_api():
    """反向对照：选「否」时一次都不能调——否则「选择是才调用」没有被测到。"""
    E.reset_mock()
    i = _reply(inst(), "无需转交")
    ok, code, _ = E.complete_step(i, "S04", {"checklist_all_confirmed": True,
                                             "是否需要补充 FAQ 或知识条目": "否"})
    assert ok, code
    assert E.mock_calls("kb.gap_create") == []


def test_ac4_s04_choice_field_is_required():
    i = _reply(inst(), "无需转交")
    ok, code, _ = E.complete_step(i, "S04", {"checklist_all_confirmed": True})
    assert not ok and code == "missing_required_fields"


# ---------------- 取消 ----------------
def test_withdrawn_cancels_pending_only():
    i = inst()
    assert E.on_cancel_event({"type": "handoff.withdrawn"}) is True
    E.cancel_instance(i, "会员撤回")
    assert i["status"] == "cancelled"
    assert E.pending_count(i) == 0
    assert E.step_of(i, "S01")["status"] == "cancelled"


def test_ac2_front_desk_comes_from_event():
    """反向对照：换一个前台，第①步必须跟着换。写死常量时这条会红。"""
    i = inst(owner="虚拟前台乙")
    assert i["steps"][0]["assignee"] == "虚拟前台乙"


def test_ac2_missing_front_desk_raises():
    with pytest.raises(ValueError, match="front_desk_missing"):
        E.on_event(E.make_event(owner=""))


def test_ac2_gate_rejects_empty_string():
    """边界：S02 回复方式传空串必须被拒。"""
    i = inst()
    ok, code, _ = E.complete_step(i, "S02", {"checklist_all_confirmed": True,
                                             "回复方式": "", "是否需转交": "需转交"})
    assert not ok and code == "missing_required_fields", code
