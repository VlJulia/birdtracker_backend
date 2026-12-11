"""Подпись сообщений протокола: первые 4 байта HMAC-SHA256 в конце пакета.

Формат — docs/protocol/messages.md, раздел 2, в репозитории прошивки.
"""

import hashlib
import hmac

SIGNATURE_LEN = 4


def sign_packet(key: bytes, body: bytes) -> bytes:
    """body — заголовок и нагрузка, подпись покрывает их целиком."""
    return body + _signature(key, body)


def verify_packet(key: bytes | None, packet: bytes) -> bool:
    """Проверяет подпись в конце пакета; key=None (трекер не подготовлен) — False."""
    if key is None:
        return False
    body, signature = packet[:-SIGNATURE_LEN], packet[-SIGNATURE_LEN:]
    return hmac.compare_digest(_signature(key, body), signature)


def _signature(key: bytes, body: bytes) -> bytes:
    if not key:
        raise ValueError("Пустой ключ подписи")
    return hmac.new(key, body, hashlib.sha256).digest()[:SIGNATURE_LEN]
