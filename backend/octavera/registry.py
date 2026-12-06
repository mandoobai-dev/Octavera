"""Provider and model registry (Batch 1). One place that says, per provider,
which models we know, their context, whether they are free, the privacy
position of the free tier and when each fact was last checked.

Privacy rule: a provider's line says "unconfirmed" until its own terms page was
read. Nothing here is a guess dressed as a fact. Model lists are what the code
defaults to or what the owner named; they are not a live availability check."""
from __future__ import annotations

from .providers.openai_compat import CHAIN_SPECS

CHECKED = "2026-12-06"

PRIVACY: dict[str, dict] = {
    "gemini": {"trains": "yes",
               "note_en": "Unpaid Gemini API use: Google uses submitted content to improve its products. No opt-out on this tier.",
               "note_ar": "الطبقة المجانية من Gemini: جوجل بتستخدم المحتوى لتحسين منتجاتها، وما في خيار رفض.",
               "source": "https://ai.google.dev/gemini-api/terms/"},
    "openrouter": {"trains": "depends",
                   "note_en": "Depends on the model's own provider; some free endpoints may train on prompts.",
                   "note_ar": "بتعتمد على مزوّد كل نموذج، وبعض النماذج المجانية ممكن تتدرّب على المحتوى.",
                   "source": "https://openrouter.ai/docs/guides/privacy/provider-logging"},
    "cloudflare": {"trains": "no",
                   "note_en": "Workers AI inputs and outputs are customer content and not used to train generative AI by default.",
                   "note_ar": "مدخلات ومخرجات Workers AI محتوى العميل وما بتُستخدم للتدريب افتراضيًا.",
                   "source": "https://developers.cloudflare.com/workers-ai/platform/data-usage/"},
    "groq": {"trains": "not_stated",
             "note_en": "Groq says it does not keep inference data by default. It may log inputs and outputs for up to 30 days to fix errors or check abuse; this can be turned off in Data Controls. Its page does not mention training on prompts.",
             "note_ar": "Groq بتقول إنها ما بتحتفظ ببيانات الطلبات افتراضيًا. ممكن تسجّل المدخلات والمخرجات لحد 30 يوم لإصلاح الأخطاء أو كشف الإساءة، وبتقدر توقف هالشي من إعدادات البيانات. الصفحة ما بتذكر التدريب على المحتوى.",
             "source": "https://console.groq.com/docs/your-data"},
    "nvidia": {"trains": "yes",
               "note_en": "NVIDIA trial terms (section 3.3) let NVIDIA use prompts and outputs, without naming users, to improve its products including AI models. Trial use only, not for production. Octavera sends generic idea text only, but do not put anything private in an idea.",
               "note_ar": "شروط NVIDIA التجريبية (البند 3.3) بتسمح لها تستخدم المدخلات والمخرجات، بدون تحديد المستخدم، لتحسين منتجاتها ومنها نماذج الذكاء الاصطناعي. للتجربة فقط وليس للإنتاج. Octavera بتبعت نص فكرة عام فقط، بس لا تكتب شي خاص بالفكرة.",
               "source": "https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf"},
}

# model id -> (display name, context tokens or None when unknown, free-tier note)
MODELS: dict[str, list[dict]] = {
    "gemini": [
        {"id": "gemini-2.5-pro", "name": "Gemini 2.5 Pro", "context": 1048576, "free": "limited, not verified"},
    ],
    "groq": [
        {"id": "openai/gpt-oss-120b", "name": "GPT-OSS 120B", "context": 131072, "free": "free tier, blocked from Render"},
        {"id": "openai/gpt-oss-20b", "name": "GPT-OSS 20B", "context": 131072, "free": "free tier, blocked from Render"},
    ],
    "openrouter": [
        {"id": "openrouter/free", "name": "OpenRouter Free (auto-routed)", "context": 32768, "free": "free, 20/min and 50/day"},
    ],
}


def build_registry(env: dict[str, str]) -> dict:
    """Providers with configured status (key present) and the model each uses now.
    Never includes a key, only whether one is set."""
    out = []
    names = ["gemini"] + [s["name"] for s in CHAIN_SPECS]
    for name in names:
        if name == "gemini":
            configured = bool(env.get("GEMINI_API_KEY") and env.get("GEMINI_MODEL"))
            active = [env["GEMINI_MODEL"]] if configured else []
        else:
            spec = next(s for s in CHAIN_SPECS if s["name"] == name)
            configured = bool(env.get(spec["key_env"])) and (name != "cloudflare" or bool(env.get("CF_ACCOUNT_ID")))
            main = env.get(spec["model_env"]) or spec["default_model"]
            extra = [m.strip() for m in (env.get(spec["model_env"] + "S") or "").split(",") if m.strip()]
            active = [main] + [m for m in extra if m != main] if configured else []
        out.append({"provider": name, "configured": configured, "active_models": active,
                    "known_models": MODELS.get(name, []), "privacy": PRIVACY.get(name, {"trains": "unconfirmed"}),
                    "checked": CHECKED})
    return {"providers": out, "checked": CHECKED}
