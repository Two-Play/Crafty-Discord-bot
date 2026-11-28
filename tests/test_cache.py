import unittest
from unittest.mock import AsyncMock, patch

from core.cache import TimedCache


class TestTimedCache(unittest.IsolatedAsyncioTestCase):

    async def test_keeps_the_value_until_it_expires(self):
        cache = TimedCache(ttl=10)
        load = AsyncMock(side_effect=['first', 'second'])
        with patch('core.cache.time.monotonic', side_effect=[100, 105, 111]):
            self.assertEqual(await cache.get('key', load), 'first')
            self.assertEqual(await cache.get('key', load), 'first')
            self.assertEqual(await cache.get('key', load), 'second')
        self.assertEqual(load.await_count, 2)

    async def test_keys_are_separate(self):
        cache = TimedCache(ttl=10)
        self.assertEqual(await cache.get('a', AsyncMock(return_value=1)), 1)
        self.assertEqual(await cache.get('b', AsyncMock(return_value=2)), 2)

    async def test_clear(self):
        cache = TimedCache(ttl=10)
        load = AsyncMock(return_value='value')
        await cache.get('key', load)
        cache.clear()
        await cache.get('key', load)
        self.assertEqual(load.await_count, 2)

    async def test_failed_load_is_not_cached(self):
        cache = TimedCache(ttl=10)
        load = AsyncMock(side_effect=[RuntimeError('down'), 'value'])
        with self.assertRaises(RuntimeError):
            await cache.get('key', load)
        self.assertEqual(await cache.get('key', load), 'value')


if __name__ == '__main__':
    unittest.main()
