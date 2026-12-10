import asyncio
from logging import getLogger

from app.adapters import adapter

logger = getLogger(__name__)


class UDPProtocol(asyncio.DatagramProtocol):
    def __init__(self, stop_event: asyncio.Event):
        self.stop_event = stop_event
        self.transport = None
        self._tasks: set[asyncio.Task] = set()

    def connection_made(self, transport):
        self.transport = transport
        logger.info(f"UDP server started on {transport.get_extra_info('sockname')}")

    def datagram_received(self, data: bytes, addr):
        task = asyncio.create_task(self._process(data, addr))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _process(self, data: bytes, addr):
        logger.info(f"Processing request from UDP client {addr}")

        try:
            response_bytes = await adapter.process_packet(data)

            if response_bytes:
                self.transport.sendto(response_bytes, addr)
                logger.info(f"Sent {len(response_bytes)} bytes response to {addr}")
            else:
                logger.debug(f"No response required for packet from {addr}")

        except Exception as e:
            logger.exception(f"Error processing UDP packet from {addr}: {e}")

    def error_received(self, exc):
        logger.error(f"UDP error: {exc}")

    def connection_lost(self, exc):
        logger.info("UDP server closed")


async def run_udp_server(host: str, port: int, stop_event: asyncio.Event):
    logger.info(f"Starting udp server on host={host}, port={port}")
    loop = asyncio.get_running_loop()
    transport, protocol = await loop.create_datagram_endpoint(
        lambda: UDPProtocol(stop_event),
        local_addr=(host, port),
    )
    try:
        await stop_event.wait()
    finally:
        transport.close()
        logger.info("UDP server stopped")
