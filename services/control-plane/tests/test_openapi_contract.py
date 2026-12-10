"""Generate bounded API contract cases against isolated in-process fixtures."""

from __future__ import annotations

import pytest
import schemathesis
from hypothesis import settings
from schemathesis.python.asgi import ASGIClient

from app.api import routes
from app.main import create_app
from app.runtime.event_publisher import InMemoryEventPublisher

api = create_app()


@pytest.fixture(scope="module")
def api_schema():
    config = schemathesis.Config.from_dict(
        {"generation": {"max-examples": 20, "mode": "all", "deterministic": True}}
    )
    schema = schemathesis.openapi.from_dict(api.openapi(), config=config)
    schema.app = api
    return schema


schema = schemathesis.pytest.from_fixture("api_schema")


@schema.parametrize()
@settings(max_examples=20, derandomize=True, deadline=None)
def test_openapi_contract(case):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(routes, "store", routes.InMemoryControlPlaneStore())
        patch.setattr(routes, "publisher", InMemoryEventPublisher())
        with ASGIClient(api) as client:
            case.call_and_validate(session=client)
