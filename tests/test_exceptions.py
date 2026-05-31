from rognarok_scanner.core.exceptions import HostUnavailableError
from rognarok_scanner.localization import LocalizationManager


def test_exception_uses_localized_message() -> None:
    exc = HostUnavailableError()

    assert exc.localized(LocalizationManager("ru")) == "Узел недоступен"

