"""The eight AI manager roles (docs/MASTER_SPEC_EN.md sec. 3).

Milestone 1 defines roles and responsibilities only. System prompts, tools and
decision history arrive in Milestone 2 together with the orchestrator.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ManagerRole:
    key: str
    name_en: str
    name_ar: str
    responsibility_en: str
    responsibility_ar: str
    rates: bool  # gives criterion ratings in the scoring step


MANAGERS: tuple[ManagerRole, ...] = (
    ManagerRole("innovation", "Chief Innovation Officer", "مدير الابتكار",
                "Generates original ideas and avoids duplicates.", "يولّد أفكاراً أصلية ويتجنب التكرار.", True),
    ManagerRole("market_research", "Market Research Director", "مدير أبحاث السوق",
                "Collects evidence, URLs and retrieval dates. Never invents statistics.",
                "يجمع الأدلة والروابط وتواريخ الاسترجاع ولا يخترع إحصاءات.", True),
    ManagerRole("business", "Business Director", "المدير التجاري",
                "Monetization, audience, costs. Separates assumptions from facts.",
                "الربح والجمهور والتكاليف، ويفرّق بين الافتراض والحقيقة.", True),
    ManagerRole("cto", "CTO / Technical Architect", "المدير التقني",
                "Stack, complexity, structure. Prefers offline-first, low-dependency designs.",
                "التقنية والتعقيد والهيكل، ويفضل العمل دون إنترنت وبأقل اعتماديات.", True),
    ManagerRole("creative", "Creative Director", "مدير التصميم",
                "Design specification: colors, type, layouts, navigation.",
                "مواصفات التصميم: الألوان والخطوط والتخطيط والتنقل.", True),
    ManagerRole("development", "Development Director", "مدير البرمجة",
                "Writes real, complete source files. No placeholder screens.",
                "يكتب ملفات مصدر حقيقية وكاملة دون شاشات وهمية.", True),
    ManagerRole("qa_security", "QA and Security Director", "مدير الجودة والأمان",
                "Reviews code, runs tests, rejects critical security problems.",
                "يراجع الكود ويشغل الاختبارات ويرفض المشكلات الأمنية الحرجة.", True),
    ManagerRole("ceo", "CEO / Executive Director", "المدير التنفيذي",
                "Coordinates, resolves disagreements, approves or rejects, approves final delivery.",
                "ينسّق ويحسم الخلافات ويعتمد أو يرفض ويوافق على التسليم النهائي.", False),
)
assert len(MANAGERS) == 8
