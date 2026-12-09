"""权限点单一事实源（single source of truth）。

命名规范 <域>.<对象>.<动作>，域内对象可再分段；允许 <域>.<动作> 的域级权限点
（需求原文中 event.read / content.publish 等即此类）。正则见 PERMISSION_CODE_RE。

模块内同时给出：
  1. DOMAIN_VOCABULARY / ACTION_VOCABULARY：命名白名单；
  2. PermissionCode：枚举（代码侧声明）；
  3. PERMISSIONS / PERMISSION_BY_CODE：运行期查询用的不可变注册表。
三者由 assert_registry_valid() 在 import 时自检，测试另有断言防漂移。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

#: 权限点命名正则：2~4 段点分小写；首段字母开头，段内允许数字与下划线。
PERMISSION_CODE_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*){1,3}$")

#: 需求原文限定的 13 个域。
DOMAIN_VOCABULARY = frozenset({
    "front",
    "space",
    "event",
    "content",
    "crm",
    "opp",
    "lead",
    "kb",
    "ai",
    "dash",
    "iam",
    "sys",
    "audit",
})

#: 需求原文限定的 10 个动作。
ACTION_VOCABULARY = frozenset({
    "read",
    "read_basic",
    "read_sensitive",
    "write",
    "manage",
    "publish",
    "assign",
    "export",
    "approve",
    "use",
})


class PermissionCode(str, Enum):
    """36 个权限点的代码侧枚举；成员名 = code 大写点换下划线。"""

    FRONT_VISITOR_READ = "front.visitor.read"
    FRONT_VISITOR_WRITE = "front.visitor.write"
    FRONT_CHECKIN_WRITE = "front.checkin.write"
    SPACE_BOOKING_READ = "space.booking.read"
    SPACE_BOOKING_WRITE = "space.booking.write"
    SPACE_RESOURCE_MANAGE = "space.resource.manage"
    EVENT_READ = "event.read"
    EVENT_MANAGE = "event.manage"
    CONTENT_PUBLISH = "content.publish"
    CRM_MEMBER_READ_BASIC = "crm.member.read_basic"
    CRM_MEMBER_READ = "crm.member.read"
    CRM_MEMBER_WRITE = "crm.member.write"
    CRM_CONTACT_READ_SENSITIVE = "crm.contact.read_sensitive"
    CRM_FOLLOWUP_WRITE = "crm.followup.write"
    CRM_EXPORT = "crm.export"
    OPP_DEMAND_READ = "opp.demand.read"
    OPP_DEMAND_WRITE = "opp.demand.write"
    OPP_MATCH_WRITE = "opp.match.write"
    OPP_ASSIGN = "opp.assign"
    LEAD_PROSPECT_READ = "lead.prospect.read"
    LEAD_PROSPECT_WRITE = "lead.prospect.write"
    LEAD_VISIT_WRITE = "lead.visit.write"
    LEAD_ASSIGN = "lead.assign"
    KB_ARTICLE_READ = "kb.article.read"
    KB_ARTICLE_WRITE = "kb.article.write"
    KB_ARTICLE_PUBLISH = "kb.article.publish"
    KB_SOP_MANAGE = "kb.sop.manage"
    AI_ASSISTANT_USE = "ai.assistant.use"
    AI_REVIEW_APPROVE = "ai.review.approve"
    DASH_SITE_READ = "dash.site.read"
    DASH_EXEC_READ = "dash.exec.read"
    IAM_USER_READ = "iam.user.read"
    IAM_USER_MANAGE = "iam.user.manage"
    IAM_ROLE_ASSIGN = "iam.role.assign"
    SYS_CONFIG_MANAGE = "sys.config.manage"
    AUDIT_LOG_READ = "audit.log.read"


@dataclass(frozen=True, slots=True)
class PermissionDef:
    """一个权限点的声明。"""

    code: str
    name: str
    sensitive: bool
    description: str = ""

    @property
    def domain(self) -> str:
        return self.code.split(".", 1)[0]

    @property
    def action(self) -> str:
        return self.code.rsplit(".", 1)[-1]

    @property
    def obj(self) -> str:
        """去掉域与动作后的对象段（域级权限点为空串）。"""
        parts = self.code.split(".")
        return ".".join(parts[1:-1])

    def validate(self) -> None:
        """单条声明的自检；失败即抛 ValueError，import 阶段就炸。"""
        matched = PERMISSION_CODE_RE.match(self.code)
        if matched is None:
            raise ValueError(f"permission code violates naming rule: {self.code!r}")
        domain = self.domain
        if domain not in DOMAIN_VOCABULARY:
            raise ValueError(f"unknown permission domain: {domain!r} ({self.code})")
        action = self.action
        if action not in ACTION_VOCABULARY:
            raise ValueError(f"unknown permission action: {action!r} ({self.code})")
        if not self.name.strip():
            raise ValueError(f"permission name is empty: {self.code}")


#: 36 条权限点：code / 中文名 / 是否敏感 / 说明。
_SPEC: tuple[tuple[str, str, bool, str], ...] = (
    ("front.visitor.read", "访客记录读取", False, "读取访客登记与到访记录"),
    ("front.visitor.write", "访客登记写入", False, "新建或修改访客登记"),
    ("front.checkin.write", "签到登记写入", False, "访客/会员现场签到"),
    ("space.booking.read", "场地预约读取", False, "读取场地与预约占用"),
    ("space.booking.write", "场地预约写入", False, "创建或变更场地预约"),
    ("space.resource.manage", "场地资源管理", False, "维护场地、工位等资源档案"),
    ("event.read", "活动读取", False, "读取活动排期与报名"),
    ("event.manage", "活动管理", False, "创建、变更、下线活动"),
    ("content.publish", "内容发布", False, "发布官网与小程序内容"),
    ("crm.member.read_basic", "会员基础信息读取", False, "读取会员名称、等级等基础字段"),
    ("crm.member.read", "会员档案读取", False, "读取会员完整档案"),
    ("crm.member.write", "会员档案写入", False, "新建或修改会员档案"),
    ("crm.contact.read_sensitive", "会员联系人敏感信息读取", True, "读取联系人手机号等敏感字段"),
    ("crm.followup.write", "跟进记录写入", False, "记录会员跟进与拜访纪要"),
    ("crm.export", "会员数据导出", True, "批量导出会员与联系数据"),
    ("opp.demand.read", "商机需求读取", False, "读取商机与需求单"),
    ("opp.demand.write", "商机需求写入", False, "登记或修改商机需求"),
    ("opp.match.write", "商机匹配写入", False, "维护资源与需求的匹配结果"),
    ("opp.assign", "商机分配", False, "把商机分配给业务员"),
    ("lead.prospect.read", "线索读取", False, "读取线索池与线索详情"),
    ("lead.prospect.write", "线索写入", False, "登记或修改线索"),
    ("lead.visit.write", "拜访记录写入", False, "记录招商拜访过程"),
    ("lead.assign", "线索分配", False, "把线索分配给业务员"),
    ("kb.article.read", "知识库文章读取", False, "读取知识库与 SOP 文章"),
    ("kb.article.write", "知识库文章写入", False, "起草或修改知识库文章"),
    ("kb.article.publish", "知识库文章发布", False, "发布知识库文章到可见范围"),
    ("kb.sop.manage", "SOP 管理", False, "维护 SOP 目录与流程模板"),
    ("ai.assistant.use", "AI 助手使用", False, "调用 AI 辅助工具"),
    ("ai.review.approve", "AI 结果审核通过", False, "审核并采纳 AI 产出"),
    ("dash.site.read", "站点看板读取", False, "读取单站点经营看板"),
    ("dash.exec.read", "经营驾驶舱读取", False, "读取跨站点经营驾驶舱"),
    ("iam.user.read", "用户读取", False, "读取平台用户与角色"),
    ("iam.user.manage", "用户管理", False, "创建、停用、重置用户"),
    ("iam.role.assign", "角色分配", True, "给用户分配或回收角色"),
    ("sys.config.manage", "系统配置管理", True, "修改平台级系统配置"),
    ("audit.log.read", "审计日志读取", False, "读取操作审计日志"),
)

PERMISSIONS: tuple[PermissionDef, ...] = tuple(
    PermissionDef(code=code, name=name, sensitive=sensitive, description=description)
    for code, name, sensitive, description in _SPEC
)

PERMISSION_BY_CODE: dict[str, PermissionDef] = {p.code: p for p in PERMISSIONS}
PERMISSION_CODES: tuple[str, ...] = tuple(p.code for p in PERMISSIONS)
SENSITIVE_CODES: tuple[str, ...] = tuple(p.code for p in PERMISSIONS if p.sensitive)
REQUIRED_PERMISSION_COUNT = 36


def validate_permission_code(code: str) -> str:
    """供外部（测试/CLI/导入口）复用的命名校验；返回原值或抛 ValueError。"""
    if not isinstance(code, str) or PERMISSION_CODE_RE.match(code) is None:
        raise ValueError(f"permission code violates naming rule: {code!r}")
    return code


def is_registered(code: str) -> bool:
    return code in PERMISSION_BY_CODE


def assert_registry_valid() -> None:
    """注册表整体自检：条数、唯一性、命名、枚举对齐、敏感标记。"""
    if len(PERMISSIONS) != REQUIRED_PERMISSION_COUNT:
        raise ValueError(
            f"expected {REQUIRED_PERMISSION_COUNT} permission points, got {len(PERMISSIONS)}"
        )
    seen: set[str] = set();
    for perm in PERMISSIONS:
        perm.validate()
        if perm.code in seen:
            raise ValueError(f"duplicate permission code: {perm.code}")
        seen.add(perm.code)
    enum_codes = {member.value for member in PermissionCode}
    if enum_codes != seen:
        only_enum = sorted(enum_codes - seen)
        only_spec = sorted(seen - enum_codes)
        raise ValueError(
            f"PermissionCode enum drifts from _SPEC: enum_only={only_enum} spec_only={only_spec}"
        )
    if not SENSITIVE_CODES:
        raise ValueError("registry must mark at least one sensitive permission point")


assert_registry_valid()
