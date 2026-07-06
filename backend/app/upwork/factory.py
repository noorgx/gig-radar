from app.config import settings
from app.upwork.api import UpworkApiProvider
from app.upwork.mock import MockUpworkProvider
from app.upwork.provider import UpworkProvider


def get_provider() -> UpworkProvider:
    if settings.upwork_mock:
        return MockUpworkProvider(settings.fixtures_dir)
    return UpworkApiProvider()
