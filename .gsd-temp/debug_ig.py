import asyncio, sys
from types import SimpleNamespace
from app.services.social.instagram import InstagramPublisher
from app.services.social.types import SocialPostPayload, PublishFailureCategory
from app.services.social import instagram as ig_mod

class FakeResponse:
    def __init__(self, status_code=200, body=None):
        self.status_code = status_code
        self._body = body
    def json(self):
        return self._body

class FakeAsyncClient:
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    async def post(self, url, data=None, **kwargs):
        self.calls.append(("POST", url))
        item = self._responses.pop(0)
        if isinstance(item, Exception): raise item
        return item
    async def get(self, url, params=None, **kwargs):
        self.calls.append(("GET", url))
        item = self._responses.pop(0)
        if isinstance(item, Exception): raise item
        return item

responses = [
    FakeResponse(200, {"id": "container-1"}),
    FakeResponse(200, {"id": "container-1", "status_code": "IN_PROGRESS"}),
    FakeResponse(200, {"id": "container-1", "status_code": "FINISHED"}),
    FakeResponse(200, {"id": "media-1"}),
    FakeResponse(200, {"id": "media-1", "permalink": "https://instagram.com/p/xyz"}),
]
fake = FakeAsyncClient(responses)
ig_mod.httpx.AsyncClient = lambda timeout=None: fake
orig_sleep = ig_mod.asyncio.sleep
ig_mod.asyncio.sleep = lambda *_a, **_k: orig_sleep(0)
ig_mod.get_settings = lambda: SimpleNamespace(META_GRAPH_VERSION='v21.0', IG_PUBLISH_HTTP_TIMEOUT_SECONDS=20.0, IG_STATUS_POLL_MAX_ATTEMPTS=5, IG_STATUS_POLL_DELAY_SECONDS=0.0, IG_PUBLISH_MAX_ATTEMPT_SECONDS=45.0)

payload = SocialPostPayload(job_id='job-1', provider='instagram', message='Legenda', image_url='https://media.example.com/ig.jpg', ig_user_id='1789', page_access_token='plain-token')
result = asyncio.run(InstagramPublisher().publish(payload))
print(result)
print(fake.calls)
