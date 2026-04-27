import asyncio
import ssl
import time
from typing import Optional, Dict, Tuple

from aioquic.asyncio import QuicConnectionProtocol, serve
from aioquic.quic.configuration import QuicConfiguration
from aioquic.quic.events import QuicEvent, StreamDataReceived, ConnectionTerminated
from aioquic.quic.logger import QuicFileLogger
from aioquic.tls import SessionTicket

class QuicEchoProtocol(QuicConnectionProtocol):
    """
    Simple QUIC server protocol that echoes back any data received on streams.
    For HTTP/3, you'd use aioquic.h3 instead.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._stream_data: Dict[int, bytes] = {}

    def quic_event_received(self, event: QuicEvent) -> None:
        if isinstance(event, StreamDataReceived):
            # Handle data received on a stream
            data = event.data
            stream_id = event.stream_id
            
            print(f"[Stream {stream_id}] Received {len(data)} bytes: {data[:50]}...")
            
            # Echo the data back to client
            self._quic.send_stream_data(stream_id, data, end_stream=event.end_stream)
            
            # Track partial messages if needed
            if not event.end_stream:
                self._stream_data[stream_id] = self._stream_data.get(stream_id, b"") + data
            else:
                # Stream ended, clear buffer
                self._stream_data.pop(stream_id, None)
                
        elif isinstance(event, ConnectionTerminated):
            print(f"Connection terminated: {event.error_code}, {event.reason_phrase}")

def session_ticket_handler(ticket: SessionTicket) -> None:
    """Called when a new session ticket is issued. Save it to enable 0-RTT."""
    print(f"New session ticket issued")

async def main():
    host = "::"  # listen on all IPv6 + IPv4
    port = 4433
    
    # QUIC configuration
    configuration = QuicConfiguration(
        is_client=False,
        alpn_protocols=["echo", "h3", "hq-interop"],  # "echo" = custom proto, "h3" = HTTP/3
        max_datagram_frame_size=65536,
    )
    
    # Load certificate and private key
    # Generate with: openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes
    configuration.load_cert_chain(certfile="cert.pem", keyfile="key.pem")
    
    # Optional: enable session resumption for 0-RTT
    configuration.session_ticket_handler = session_ticket_handler
    
    # Optional: enable qlog for debugging
    # configuration.quic_logger = QuicFileLogger("server.qlog")
    
    print(f"Starting QUIC server on {host}:{port}")
    print(f"ALPN protocols: {configuration.alpn_protocols}")
    print("Generate test certs with:")
    print("openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes -subj '/CN=localhost'")
    
    await serve(
        host,
        port,
        configuration=configuration,
        create_protocol=QuicEchoProtocol,
        session_ticket_fetcher=None,
        session_ticket_handler=session_ticket_handler,
        retry=False,  # Set True to enable Retry packets for anti-amplification
    )
    
    # Keep server running forever
    await asyncio.Future()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Server stopped")