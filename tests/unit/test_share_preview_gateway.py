# Old share-preview gateway (historical).
import json

import httpx
from fastapi.testclient import TestClient

from scripts.share_preview_gateway import create_app

TOKEN = "test-only-preview-token-" + "x" * 40
AUTH = {"X-Antagonist-Preview-Token": TOKEN}


def test_no_token_cannot_reach_upstream():
    def fail(request):
        raise AssertionError("Unauthorized request reached upstream")
    client = TestClient(create_app(TOKEN, transport=httpx.MockTransport(fail)))
    assert client.get('/api/v1/ready').status_code == 401
    assert client.get('/api/v1/ready', headers={"X-Antagonist-Preview-Token": "wrong"}).status_code == 401


def test_only_application_routes_are_shared():
    def fail(request):
        raise AssertionError("Unshared route reached upstream")
    client = TestClient(create_app(TOKEN, transport=httpx.MockTransport(fail)))
    for path in ('/docs', '/.env', '/api/v1/ready?url=http://elsewhere'):
        assert client.get(path, headers=AUTH).status_code == 404
    assert client.delete('/api/v1/analyze', headers=AUTH).status_code == 404


def test_readiness_is_cached_and_private_headers_are_not_forwarded():
    seen = []
    def upstream(request):
        seen.append(request)
        assert TOKEN not in str(request.headers)
        assert 'cookie' not in request.headers
        assert str(request.url) == 'http://127.0.0.1:5175/api/v1/ready'
        return httpx.Response(200, json={'ready': True, 'mode': 'live'})
    client = TestClient(create_app(TOKEN, transport=httpx.MockTransport(upstream)))
    for _ in range(2):
        result = client.get('/api/v1/ready', headers={**AUTH, 'Cookie': 'private=identity'})
        assert result.json()['ready']
        assert result.headers['cache-control'] == 'no-store'
    assert len(seen) == 1


def test_hourly_analysis_bound_and_real_response_preservation():
    seen = []
    def upstream(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={'analysis_id': 'actual-upstream-result'})
    client = TestClient(create_app(TOKEN, transport=httpx.MockTransport(upstream), hourly_limit=1))
    result = client.post('/api/v1/analyze', headers=AUTH, json={'text': 'one actual claim'})
    assert result.json() == {'analysis_id': 'actual-upstream-result'}
    assert client.post('/api/v1/analyze', headers=AUTH, json={'text': 'second'}).status_code == 429
    assert seen == [{'text': 'one actual claim'}]


def test_malformed_or_large_input_never_reaches_upstream():
    def fail(request):
        raise AssertionError('Invalid request reached upstream')
    client = TestClient(create_app(TOKEN, transport=httpx.MockTransport(fail)))
    assert client.post('/api/v1/analyze', headers=AUTH, content=b'not-json').status_code == 422
    assert client.post('/api/v1/analyze', headers=AUTH, json={'text': 'x' * 8001}).status_code == 422
    assert client.post('/api/v1/analyze', headers=AUTH, content=b'x' * 65537).status_code == 413


def test_failure_is_explicit_and_sanitized():
    def upstream(request):
        raise httpx.ConnectError('private-token-' + TOKEN, request=request)
    client = TestClient(create_app(TOKEN, transport=httpx.MockTransport(upstream)))
    result = client.get('/api/v1/ready', headers=AUTH)
    assert result.status_code == 503
    assert result.json()['error']['code'] == 'PREVIEW_OFFLINE'
    assert TOKEN not in result.text


def test_unexpected_redirect_is_not_followed():
    seen = []
    def upstream(request):
        seen.append(str(request.url))
        return httpx.Response(302, headers={'Location': 'https://unrelated.invalid'})
    client = TestClient(create_app(TOKEN, transport=httpx.MockTransport(upstream)))
    assert client.get('/api/v1/ready', headers=AUTH).status_code == 503
    assert len(seen) == 1


def test_concurrent_shared_analysis_is_bounded():
    import asyncio

    async def scenario():
        release = asyncio.Event()
        entered = asyncio.Event()
        count = 0
        async def upstream(request):
            nonlocal count
            count += 1
            if count == 2:
                entered.set()
            await release.wait()
            return httpx.Response(200, json={'ok': True})
        app = create_app(TOKEN, transport=httpx.MockTransport(upstream))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://preview') as client:
            tasks = [asyncio.create_task(client.post('/api/v1/analyze', headers=AUTH, json={'text': 'claim'})) for _ in range(2)]
            await asyncio.wait_for(entered.wait(), 2)
            rejected = await client.post('/api/v1/analyze', headers=AUTH, json={'text': 'third'})
            assert rejected.status_code == 429
            release.set()
            assert all(r.status_code == 200 for r in await asyncio.gather(*tasks))
    asyncio.run(scenario())


def test_cancelled_request_cancels_upstream_and_releases_slot():
    import asyncio
    from contextlib import suppress

    async def scenario():
        entered, cancelled = asyncio.Event(), asyncio.Event()
        count = 0
        async def upstream(request):
            nonlocal count
            count += 1
            if count > 1:
                return httpx.Response(200, json={'ok': True})
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()
        app = create_app(TOKEN, transport=httpx.MockTransport(upstream))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://preview') as client:
            task = asyncio.create_task(client.post('/api/v1/analyze', headers=AUTH, json={'text': 'claim'}))
            await asyncio.wait_for(entered.wait(), 2)
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            await asyncio.wait_for(cancelled.wait(), 2)
            assert (await client.post('/api/v1/analyze', headers=AUTH, json={'text': 'next'})).status_code == 200
    asyncio.run(scenario())
