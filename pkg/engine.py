# -*- coding: utf-8 -*-
"""S3-SOP-034 客服转人工 · 模板引擎。

本单的时限口径与前三个不同：**按工作时间计算**。
  接单 15 个工作分钟（work_hour 0.25）、回复 30 个工作分钟（work_hour 0.5）。
  工作时段 09:00–18:00，只在工作日内消耗，跨夜/跨周末自动顺延；
  非工作时间的自动回复由小程序侧负责，本模板从下一个工作时段开始计时。
  例：周五 17:55 发起 → 17:55→18:00 用掉 5 分钟，余 10 分钟顺延到周一 09:00，
      故接单截止 = 周一 09:10（这就是 AC2 的判据点）。
"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sopkernel as K  # noqa: E402

ROLE_FD = "前台"
ROLE_MGR = "会员经理"
ROLE_ADV = "招商顾问"

SPEC = {
    "pid": 2603,
    "code": "S3-SOP-034",
    "template_id": "sop.templates.handoff",
    "version": "1.0.0",
    "trigger_event": "faq.handoff_requested",
    "bind_object": "handoff_ticket",
    "owner_role": ROLE_FD,
    "owner_field": "front_desk",
    "cancel_on": "handoff.withdrawn",
    "roles": [ROLE_FD, ROLE_MGR, ROLE_ADV],
    "work": [9, 18],
    "holidays": [],
    "min_steps": 5,
    "base": datetime(2026, 12, 11, 17, 55),   # 虚构：周五 17:55 发起转人工
    "smoke_owner": "虚拟前台甲",
    "metric": "首次响应时长 = 发起到第②步回复完成的工时；转人工解决率 = 已关闭工单中无需二次转交的占比",
    "steps": [
        {"id": "S01", "name": "接单", "role": ROLE_FD, "support": [],
         "tmode": "workmin", "basis": "trigger", "sla": 0.25,
         "sla_desc": "15 个工作分钟内（work_hour 0.25）",
         "outputs": ["会员身份确认记录", "历史会话记录", "命中的知识条目"],
         "checklist": ["已查看会员身份", "已查看会话记录", "已查看命中的知识条目"]},
        {"id": "S02", "name": "回复会员", "role": ROLE_FD, "support": [],
         "tmode": "workmin", "basis": "prev_end", "after": "S01", "sla": 0.5,
         "sla_desc": "接单后 30 个工作分钟内（work_hour 0.5）",
         "outputs": ["回复方式", "回复摘要", "是否需转交"],
         "checklist": ["回复方式是否在允许集合内",
                       "涉及价格谈判/合同承诺/他人信息时是否选择需转交"],
         "gate": ["回复方式", "是否需转交"]},
        {"id": "S03", "name": "转交处理", "role": ROLE_MGR, "support": [ROLE_ADV],
         "tmode": "workday_after", "basis": "prev_end", "after": "S02", "sla": 1,
         "sla_desc": "第②步选择需转交时，1 个工作日内完成（条件步骤）",
         "outputs": ["处理结果", "处理人"],
         "checklist": ["处理人是否已确定", "处理结果是否已记录"],
         "cond": {"key": "need_handoff", "expect": True},
         "skip_reason": "第②步未选择「需转交」，转交步骤自动跳过"},
        {"id": "S04", "name": "知识补充判断", "role": ROLE_FD, "support": [],
         "tmode": "workday_after", "basis": "prev_end", "after": "S02", "sla": 1,
         "sla_desc": "回复完成后 1 个工作日内完成",
         "outputs": ["是否需要补充 FAQ 或知识条目", "知识缺口编号（选择是时）"],
         "checklist": ["判断结果是否已记录", "选择是时是否已调用知识缺口接口"],
         "gate": ["是否需要补充 FAQ 或知识条目"]},
        {"id": "S05", "name": "关闭工单", "role": ROLE_FD, "support": [],
         "tmode": "none", "basis": "trigger", "sla": None,
         "sla_desc": "无固定时限：由关闭动作触发",
         "outputs": ["关闭说明", "会员满意度（由小程序评价回填，可为空）"],
         "checklist": ["关闭说明是否已填", "已确认满意度可留空"]},
    ],
    "gates": {"S02": ["回复方式", "是否需转交"],
              "S04": ["是否需要补充 FAQ 或知识条目"]},
    "scripts": [
        {"id": "T01", "scene": "首次回复", "channel": "小程序客服", "version": "正式版",
         "vars": ["企业名称", "联系人"],
         "body": "{联系人}您好，收到您给{企业名称}的咨询，我先帮您看一下前面的记录，"
                 "马上给您答复。"},
        {"id": "T02", "scene": "转人工告知", "channel": "小程序客服", "version": "正式版",
         "vars": ["企业名称", "联系人"],
         "body": "{联系人}您好，这个问题涉及具体条款，我请{企业名称}的会员经理直接跟您确认，"
                 "稍后会有同事联系您。"},
        {"id": "T03", "scene": "关闭确认", "channel": "小程序客服", "version": "正式版",
         "vars": ["企业名称", "联系人"],
         "body": "{联系人}您好，{企业名称}这边的问题已经处理完，我先把这个工单关掉，"
                 "如果还有问题随时找我。"},
    ],
}

REPLY_CHANNELS = ["文字", "图片", "语音", "转人工"]
HANDOFF_CHOICES = ["需转交", "无需转交"]

G = K.build(SPEC)
globals().update(G)

STEPS = G["STEPS"]; ROLES = G["ROLES"]; SCRIPTS = G["SCRIPTS"]; GATES = G["GATES"]
WORK = G["WORK"]; HOLIDAYS = G["HOLIDAYS"]; TRIGGER_EVENT = G["TRIGGER"]
BIND_OBJECT = G["BIND"]; OWNER_ROLE = G["OWNER_ROLE"]; CANCEL_ON = G["CANCEL_ON"]
TEMPLATE_ID = G["TPL_ID"]; TEMPLATE_VERSION = SPEC["version"]; CODE = G["CODE"]
METRIC = G["METRIC"]; BASE = SPEC["base"]; KX = K
OWNER_FIELD = SPEC["owner_field"]

_raw_complete = G["complete_step"]
cancel_instance = G["cancel_instance"]; refresh_due = G["refresh_due"]
step_of = G["step_of"]; rows = G["rows"]; fmt = K.fmt
evaluate_conditions = G["evaluate_conditions"]; skip_step = K.skip_step
call_mock = G["call_mock"]; mock_calls = G["mock_calls"]; reset_mock = G["reset_mock"]
pending_count = G["pending_count"]; template = G["template"]
lint_template = G["lint_template"]; publish = G["publish"]
on_event = G["on_event"]


def due_of(step, ctx):
    return K.due_of(step, ctx, WORK, HOLIDAYS)


def ctx_default():
    return {"trigger_at": BASE, "start_at": None, "end_at": None, "step_done": {}}


def ctx_after_take(taken=None):
    """示例推算：第①步在接单截止时刻（周一 09:10）完成后的上下文。"""
    return {"trigger_at": BASE, "start_at": None, "end_at": None,
            "step_done": {"S01": taken or datetime(2026, 12, 14, 9, 10)}}


def due_table():
    return rows(ctx_default())


def ctx_full_chain():
    """示例：第①步 周一 09:10 完成、第②步 周一 09:40 完成，看第③④步落在哪天。"""
    return {"trigger_at": BASE, "start_at": None, "end_at": None,
            "step_done": {"S01": datetime(2026, 12, 14, 9, 10),
                          "S02": datetime(2026, 12, 14, 9, 40)}}


def chain_example():
    """链式推算示例：前序完成后，后续步骤的截止才有值。"""
    return rows(ctx_full_chain())


def complete_step(inst, sid, payload=None):
    """在通用实现外挂：S02 记录「是否需转交」并重估条件步骤；S04 选择「是」时真调桩接口。"""
    ok, code, detail = _raw_complete(inst, sid, payload)
    if not ok:
        return ok, code, detail
    p = payload or {}
    if sid == "S02":
        inst["ctx"]["need_handoff"] = (p.get("是否需转交") == "需转交")
        evaluate_conditions(inst)
    if sid == "S04" and p.get("是否需要补充 FAQ 或知识条目") == "是":
        call_mock("kb.gap_create", {"ticket_id": inst["bind_id"],
                                    "hit_entries": inst["ctx"].get("hit_entries") or []})
        inst["ctx"]["gap_id"] = "KBG-2026-0001"
    return ok, code, detail


def make_event(owner=None, at=None, obj_id="HT-2026-0001", **extra):
    """构造虚构触发事件（周五 17:55 发起，非工作时段边界）。"""
    obj = {"id": obj_id, "member": "虚构会员企业甲",
           "front_desk": SPEC["smoke_owner"] if owner is None else owner}
    obj.update(extra)
    return {"type": TRIGGER_EVENT, "at": at or BASE, BIND_OBJECT: obj}


def first_response_minutes(inst):
    """度量口径：首次响应时长（工作分钟）。两侧时刻都来自真实完成时刻，未完成返回 None。"""
    t0 = inst["ctx"].get("trigger_at")
    t1 = inst["ctx"].get("step_done", {}).get("S02")
    if not t0 or not t1:
        return None
    return round((t1 - t0).total_seconds() / 60.0, 1)


# 单专属断言探针
try:
    from ac_extra import PROBES  # noqa: E402,F401
except Exception:
    PROBES = {}
