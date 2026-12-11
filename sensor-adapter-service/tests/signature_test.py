import struct
import unittest

from app.adapters.signature import SIGNATURE_LEN, sign_packet, verify_packet

DEVICE_KEY = bytes(range(32))
OTHER_DEVICE_KEY = bytes(range(32, 64))


def action_request() -> bytes:
    """Запрос действия (0x10) без подписи: заголовок и нагрузка по messages.md."""
    # fw_version, config_version, config_flags, rejected_version, safe_mode
    payload = struct.pack("<IIBIB", 3, 5, 0, 0, 0)
    # version, type, flags, device_id, session_key, msg_number, payload_len
    header = struct.pack(
        "<BBB4sHHH", 1, 0x10, 0, bytes.fromhex("0a0b0c0d"), 0x1234, 1, len(payload)
    )
    return header + payload


class TestSignatureFormat(unittest.TestCase):
    def test_signature_is_first_bytes_of_hmac_sha256(self):
        # RFC 4231, тест 2: HMAC-SHA256 = 5bdcc146bf60754e...
        packet = sign_packet(b"Jefe", b"what do ya want for nothing?")

        self.assertEqual(packet[-SIGNATURE_LEN:], bytes.fromhex("5bdcc146"))

    def test_reference_packet_for_firmware(self):
        # Тот же пакет должна собрать реализация подписи на трекере
        packet = sign_packet(DEVICE_KEY, action_request())

        self.assertEqual(
            packet.hex(),
            "0110000a0b0c0d341201000e000300000005000000000000000000" + "b9fe6d09",
        )


class TestVerifyPacket(unittest.TestCase):
    def test_accepts_packet_signed_with_device_key(self):
        packet = sign_packet(DEVICE_KEY, action_request())

        self.assertTrue(verify_packet(DEVICE_KEY, packet))

    def test_rejects_packet_from_another_device_with_our_device_id(self):
        packet = sign_packet(OTHER_DEVICE_KEY, action_request())

        self.assertFalse(verify_packet(DEVICE_KEY, packet))

    def test_any_changed_byte_breaks_signature(self):
        # Подпись должна покрывать весь заголовок, включая session_key и msg_number
        packet = sign_packet(DEVICE_KEY, action_request())

        for index in range(len(packet)):
            with self.subTest(index=index):
                tampered = bytearray(packet)
                tampered[index] ^= 0x01
                self.assertFalse(verify_packet(DEVICE_KEY, bytes(tampered)))

    def test_rejects_truncated_and_extended_packet(self):
        packet = sign_packet(DEVICE_KEY, action_request())

        self.assertFalse(verify_packet(DEVICE_KEY, packet[:-1]))
        self.assertFalse(verify_packet(DEVICE_KEY, packet + b"\x00"))

    def test_rejects_packet_shorter_than_signature(self):
        for length in range(SIGNATURE_LEN):
            with self.subTest(length=length):
                self.assertFalse(verify_packet(DEVICE_KEY, bytes(length)))

    def test_empty_key_is_an_error(self):
        # С пустым ключом подпись мог бы посчитать кто угодно
        with self.assertRaises(ValueError):
            sign_packet(b"", action_request())
        with self.assertRaises(ValueError):
            verify_packet(b"", sign_packet(DEVICE_KEY, action_request()))
