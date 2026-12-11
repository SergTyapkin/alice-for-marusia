import unittest

from alice_for_marusia.address import address_parts, address_text, NUMBER_PROMPTS


class AddressSpeechTests(unittest.TestCase):
    def test_whole_octets_and_port(self):
        self.assertEqual(
            address_text("192.168.0.186:100"),
            "сто девяносто два точка сто шестьдесят восемь точка ноль точка сто восемьдесят шесть двоеточие сто",
        )

    def test_offline_vocabulary_covers_every_octet(self):
        prompts = {**NUMBER_PROMPTS, "digit-dot": "точка", "digit-colon": "двоеточие"}
        for octet in range(256):
            for key, word in address_parts(f"0.10.100.{octet}:100"):
                self.assertEqual(prompts[key], word)

    def test_old_digit_fallback_is_not_used(self):
        keys = [key for key, _ in address_parts("192.168.0.1:100")]
        self.assertIn("number-100", keys)
        self.assertIn("number-90", keys)
        self.assertNotIn("digit-9", keys)
