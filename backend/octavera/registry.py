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
    "groq": {"trains": "unconfirmed",
             "note_en": "Not confirmed. Groq's data page was not read in full.",
             "note_ar": "غير مؤكد. ما قرأت صفحة بيانات Groq كاملة.",
             "source": "https://console.groq.com/docs/your-data"},
    "nvidia": {"trains": "unconfirmed",
               "note_en": "Not confirmed. NVIDIA's terms were not checked.",
               "note_ar": "غير مؤكد. ما فحصت شروط NVIDIA.",
               "source": ""},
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
