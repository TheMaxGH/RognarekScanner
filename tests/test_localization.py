from rognarok_scanner.localization import LocalizationManager


def test_localization_loads_ru_message() -> None:
    i18n = LocalizationManager("ru")

    assert i18n.t("error.host_unavailable") == "Узел недоступен"


def test_localization_falls_back_to_en_for_unknown_language() -> None:
    i18n = LocalizationManager("de")

    assert i18n.lang == "en"
    assert i18n.t("error.host_unavailable") == "Host is unavailable"


def test_localization_formats_values() -> None:
    i18n = LocalizationManager("en")

    assert i18n.t("cli.ping.start", count=3) == "Starting ping for 3 host(s)..."

