"""AI connection settings formatting."""

from domain.entities import UserSettings
from domain.services.ai_profiles import get_profile, list_configured_providers
from domain.value_objects.ai_provider import AIProviderKind, get_provider_spec, list_user_providers


def mask_api_key(api_key: str | None) -> str:
    if not api_key:
        return "не задан"
    if len(api_key) <= 4:
        return "••••"
    return f"••••{api_key[-4:]}"


class AISettingsPresenter:
    @staticmethod
    def provider_menu_summary(settings: UserSettings) -> str:
        current = AISettingsPresenter.connection_line(settings)
        configured = list_configured_providers(settings)
        if configured:
            configured_lines = []
            for provider_id in configured:
                spec = get_provider_spec(provider_id)
                if spec is None:
                    continue
                marker = "✅" if settings.ai_provider == provider_id else "▫️"
                configured_lines.append(f"{marker} {spec.label}")
            saved_block = "Сохранённые подключения:\n" + "\n".join(configured_lines)
        else:
            saved_block = "Сохранённых подключений пока нет."

        return (
            "🤖 Подключения AI\n\n"
            f"Активный: {current}\n\n"
            f"{saved_block}\n\n"
            "Нажмите на сохранённое подключение — чтобы выбрать.\n"
            "«⚙️ …» — добавить или изменить ключ и модель."
        )

    @staticmethod
    def connection_line(settings: UserSettings) -> str:
        if not settings.ai_provider or settings.ai_provider == AIProviderKind.DEFAULT:
            return "не подключён"
        spec = get_provider_spec(settings.ai_provider)
        label = spec.label if spec else settings.ai_provider
        profile = get_profile(settings, settings.ai_provider)
        if profile.api_key or (spec and not spec.api_key_required):
            return label
        return f"{label} (не настроен)"

    @staticmethod
    def provider_detail(settings: UserSettings, provider_id: str) -> str:
        spec = get_provider_spec(provider_id)
        if spec is None:
            return "Провайдер не выбран."

        profile = get_profile(settings, provider_id)
        model = profile.model or spec.default_model
        base_url = profile.base_url or spec.default_base_url or "—"
        key_line = mask_api_key(profile.api_key)
        if not spec.api_key_required:
            key_line = "не требуется (локально)"

        active_note = ""
        if settings.ai_provider == provider_id:
            active_note = "\n\n✅ Сейчас используется это подключение."

        lines = [
            f"⚙️ Настройка · {spec.label}",
            "",
            f"API-ключ: {key_line}",
            f"Модель: {model}",
        ]
        if spec.base_url_editable or spec.default_base_url:
            lines.append(f"Base URL: {base_url}")
        lines.extend(
            [
                active_note,
                "",
                "Настройте параметры кнопками ниже.",
                "/cancel — отмена ввода",
            ],
        )
        return "\n".join(line for line in lines if line is not None)

    @staticmethod
    def provider_selected(provider_label: str) -> str:
        return f"Выбран: {provider_label}"

    @staticmethod
    def provider_not_configured(provider_label: str) -> str:
        return f"{provider_label} ещё не настроен. Укажите API-ключ и модель."

    @staticmethod
    def api_key_saved() -> str:
        return "API-ключ сохранён."

    @staticmethod
    def base_url_saved() -> str:
        return "Base URL сохранён."

    @staticmethod
    def model_saved() -> str:
        return "Модель сохранена."

    @staticmethod
    def profile_deleted() -> str:
        return "Подключение удалено."

    @staticmethod
    def prompt_api_key(provider_label: str) -> str:
        return (
            f"🔑 API-ключ для {provider_label}\n\n"
            "Отправьте ключ одним сообщением.\n"
            "Сообщение будет удалено из чата.\n\n"
            "/cancel — отмена"
        )

    @staticmethod
    def prompt_base_url(default_url: str | None) -> str:
        hint = default_url or "https://..."
        return (
            "🔗 Base URL API\n\n"
            f"Пример: {hint}\n\n"
            "/cancel — отмена"
        )

    @staticmethod
    def prompt_model(default_model: str) -> str:
        return (
            "🧠 Модель\n\n"
            f"Пример: {default_model}\n\n"
            "/cancel — отмена"
        )
