"""Cancellable HTTP with one absolute deadline and no inference retries.

Cancellation always closes/awaits the active async stream. Synchronous callers
must be outside an event loop (the API already runs blocking pipelines in a
thread). No abandoned background I/O threads are used.
"""
import asyncio
from dataclasses import dataclass
from time import monotonic

import httpx


class HTTPInterrupted(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class HTTPStatusFailure(httpx.HTTPError):
    """A safe status; optional bounded error bytes stay out of exception text."""

    def __init__(self, status, data=b""):
        super().__init__(f"HTTP status {status}")
        self.status = status
        self.data = data


@dataclass(frozen=True)
class HTTPResult:
    status: int
    data: bytes
    headers: dict


async def exchange_async(method, url, *, deadline, max_bytes, cancel_event=None,
                         transport=None, client=None, connect_timeout=5,
                         error_body_limit=0, **kwargs):
    def check():
        if cancel_event is not None and cancel_event.is_set():
            raise HTTPInterrupted("cancelled")
        if monotonic() >= deadline:
            raise HTTPInterrupted("deadline")

    check()

    async def read(active):
        check()
        remaining = max(0.001, deadline - monotonic())
        async with active.stream(method, url, timeout=httpx.Timeout(remaining, connect=min(connect_timeout, remaining)), **kwargs) as response:
            failed = not 200 <= response.status_code < 300
            if failed and not error_body_limit:
                raise HTTPStatusFailure(response.status_code)
            content = bytearray()
            async for chunk in response.aiter_bytes():
                check()
                if failed:
                    content.extend(chunk[:max(0, error_body_limit - len(content))])
                    if len(content) >= error_body_limit:
                        break
                    continue
                if len(content) + len(chunk) > max_bytes:
                    raise HTTPInterrupted("response_size")
                content.extend(chunk)
            check()
            if failed:
                raise HTTPStatusFailure(response.status_code, bytes(content))
            return HTTPResult(response.status_code, bytes(content), dict(response.headers))

    async def operate():
        if client is not None:
            return await read(client)
        async with httpx.AsyncClient(transport=transport, follow_redirects=False, trust_env=False) as active:
            return await read(active)

    async def watch():
        while not cancel_event.is_set():
            await asyncio.sleep(0.05)
        raise HTTPInterrupted("cancelled")

    operation = watcher = None
    try:
        async with asyncio.timeout(max(0, deadline - monotonic())):
            operation = asyncio.create_task(operate())
            if cancel_event is None:
                result = await operation
            else:
                watcher = asyncio.create_task(watch())
                done, _ = await asyncio.wait({operation, watcher}, return_when=asyncio.FIRST_COMPLETED)
                if watcher in done:
                    await watcher
                result = await operation
            check()
            return result
    except TimeoutError:
        raise HTTPInterrupted("deadline") from None
    finally:
        tasks = [task for task in (operation, watcher) if task is not None]
        for task in tasks:
            if not task.done():
                task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


def exchange(method, url, **kwargs):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(exchange_async(method, url, **kwargs))
    raise RuntimeError("Synchronous provider calls must run outside an event loop")
