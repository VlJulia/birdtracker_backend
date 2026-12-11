import asyncio
import io
import struct
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import AsyncMock, patch

from app.adapters.signature import sign_packet, verify_packet
from app.core.device_keys import get_device_key
from app.provision import main
from tests.sqlite_db import create_device_keys_table, use_sqlite_device_keys


def run_command(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


def parse_output(out: str) -> dict[str, str]:
    return dict(line.split(": ", 1) for line in out.splitlines())


def stored_key(device_id: str) -> bytes | None:
    return asyncio.run(get_device_key(device_id))


class TestProvisionCommand(unittest.TestCase):
    def setUp(self):
        engine = use_sqlite_device_keys(self)
        asyncio.run(create_device_keys_table(engine))

        self.enterContext(patch("app.provision.start_database", AsyncMock()))
        self.enterContext(patch("app.provision.engine", engine))

    def test_tracker_with_printed_key_is_accepted_by_server(self):
        code, out, _ = run_command()
        self.assertEqual(code, 0)
        printed = parse_output(out)

        device_id = bytes.fromhex(printed["device_id"])
        header = struct.pack("<BBB4sHHH", 1, 0x10, 0, device_id, 7, 1, 0)
        packet = sign_packet(bytes.fromhex(printed["key"]), header)

        # Сервер берёт device_id из заголовка: байты 3–6
        self.assertTrue(verify_packet(stored_key(packet[3:7].hex()), packet))

    def test_taken_device_id_fails_and_keeps_old_key(self):
        _, out, _ = run_command("--device-id", "0a0b0c0d")
        old_key = parse_output(out)["key"]

        code, out, err = run_command("--device-id", "0A0B0C0D")

        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("0a0b0c0d уже выдан", err)
        self.assertEqual(stored_key("0a0b0c0d").hex(), old_key)

    def test_reserved_device_id_fails_with_message(self):
        code, out, err = run_command("--device-id", "ffffffff")

        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("зарезервирован", err)
        self.assertIsNone(stored_key("ffffffff"))
