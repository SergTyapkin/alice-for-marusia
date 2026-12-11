import asyncio
import sys
import types
import unittest
from unittest.mock import AsyncMock, patch

from alice_for_marusia.audio import synthesize


class SpeechRecoveryTests(unittest.TestCase):
    def run_synthesis(self, failures, mode):
        class NoAudioReceived(Exception):
            pass

        class ClientError(Exception):
            pass

        save = AsyncMock(
            side_effect=[NoAudioReceived() if fail else None for fail in failures]
        )
        routes = []

        def communicate(text, voice, proxy):
            routes.append(proxy)
            return types.SimpleNamespace(save=save)

        modules = {
            "edge_tts": types.SimpleNamespace(
                Communicate=communicate,
                exceptions=types.SimpleNamespace(NoAudioReceived=NoAudioReceived),
            ),
            "aiohttp": types.SimpleNamespace(ClientError=ClientError),
        }
        with (
            patch.dict(sys.modules, modules),
            patch(
                "alice_for_marusia.settings.settings", return_value={"vpn_mode": mode}
            ),
            patch("alice_for_marusia.diagnostics.event"),
            patch("alice_for_marusia.audio.os.unlink"),
            patch("alice_for_marusia.audio.asyncio.sleep", new_callable=AsyncMock),
        ):
            try:
                asyncio.run(synthesize("Проверка.", "/tmp/test-speech.mp3"))
            except NoAudioReceived:
                return routes, False
        return routes, True

    def test_empty_vpn_response_retries_speech_directly(self):
        routes, success = self.run_synthesis([True, False], "xray")
        self.assertTrue(success)
        self.assertEqual(routes, ["http://127.0.0.1:18780", None])

    def test_success_does_not_repeat_request(self):
        routes, success = self.run_synthesis([False], "xray")
        self.assertTrue(success)
        self.assertEqual(len(routes), 1)

    def test_persistent_failure_is_bounded(self):
        routes, success = self.run_synthesis([True, True], "direct")
        self.assertFalse(success)
        self.assertEqual(routes, [None, None])
