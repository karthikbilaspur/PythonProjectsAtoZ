"""
186_grpc_bidirectional.py - gRPC Bidirectional Streaming + Backpressure

Proto defined inline and compiled at runtime via grpcio-tools.
Server: echoes client messages but slows down if client sends too fast.
Backpressure: server uses asyncio.Queue(maxsize=5) to block sends.
Run: pip install grpcio grpcio-tools protobuf
     python 186_grpc_bidirectional.py server # terminal 1
     python 186_grpc_bidirectional.py client # terminal 2
"""
import sys
import time
import asyncio
import grpc
from concurrent import futures

# --- Define proto in-memory and compile it ---
PROTO = """
syntax = "proto3";
service Chat {
  rpc Stream (stream Msg) returns (stream Msg);
}
message Msg {
  string user = 1;
  string text = 2;
  int64 ts = 3;
}
"""

# Compile proto at runtime to avoid separate.proto file
import tempfile, os, importlib.util
from grpc_tools import protoc

def compile_proto():
    with tempfile.TemporaryDirectory() as tmp:
        proto_path = os.path.join(tmp, "chat.proto")
        with open(proto_path, "w") as f: f.write(PROTO)
        protoc.main(["", f"-I{tmp}", f"--python_out={tmp}", f"--grpc_python_out={tmp}", proto_path])
        spec = importlib.util.spec_from_file_location("chat_pb2", os.path.join(tmp, "chat_pb2.py"))
        chat_pb2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(chat_pb2)
        spec = importlib.util.spec_from_file_location("chat_pb2_grpc", os.path.join(tmp, "chat_pb2_grpc.py"))
        chat_pb2_grpc = importlib.util.module_from_spec(spec); spec.loader.exec_module(chat_pb2_grpc)
        return chat_pb2, chat_pb2_grpc

chat_pb2, chat_pb2_grpc = compile_proto()

# --- Server: echo with backpressure ---
class ChatServicer(chat_pb2_grpc.ChatServicer):
    async def Stream(self, request_iterator, context):
        """
        Bidirectional stream. For each client msg, send 2 replies.
        Backpressure: outgoing queue maxsize=5. If full, await put() blocks,
        which blocks reading from client due to gRPC flow control.
        """
        send_q = asyncio.Queue(maxsize=5) # backpressure: limit inflight sends

        async def read_client():
            # Read client stream and enqueue responses
            async for msg in request_iterator:
                print(f"[Server] Got: {msg.user}: {msg.text}")
                # Simulate slow processing -> backpressure builds
                await asyncio.sleep(0.2) # server is slow
                resp1 = chat_pb2.Msg(user="server", text=f"ack {msg.text}", ts=time.time_ns())
                resp2 = chat_pb2.Msg(user="server", text=f"echo {msg.text}", ts=time.time_ns())
                await send_q.put(resp1) # blocks if queue full = backpressure to client
                await send_q.put(resp2)
            await send_q.put(None) # sentinel

        async def write_client():
            # Drain send queue to client
            while True:
                item = await send_q.get()
                if item is None: break
                yield item
                # Simulate network write latency
                await asyncio.sleep(0.05)

        # Run reader/writer concurrently
        read_task = asyncio.create_task(read_client())
        async for resp in write_client():
            yield resp
        await read_task

async def serve():
    server = grpc.aio.server(futures.ThreadPoolExecutor(max_workers=10))
    chat_pb2_grpc.add_ChatServicer_to_server(ChatServicer(), server)
    server.add_insecure_port("[::]:50051")
    await server.start()
    print("Server started on :50051")
    await server.wait_for_termination()

# --- Client: send fast, receive responses ---
async def run_client():
    async with grpc.aio.insecure_channel("localhost:50051") as channel:
        stub = chat_pb2_grpc.ChatStub(channel)

        async def request_gen():
            # Client sends 10 msgs as fast as possible
            for i in range(10):
                msg = chat_pb2.Msg(user="alice", text=f"msg{i}", ts=time.time_ns())
                print(f"[Client] Send: {msg.text}")
                yield msg
                await asyncio.sleep(0.01) # client is fast, causes backpressure
            print("[Client] Done sending")

        # call.stream_stream gives bidirectional stream
        call = stub.Stream(request_gen())
        # Read responses. gRPC applies flow control: if server is slow,
        # this read will block, and server will stop reading from us.
        async for resp in call:
            print(f"[Client] Recv: {resp.user}: {resp.text}")

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "server"
    if mode == "server":
        asyncio.run(serve())
    else:
        asyncio.run(run_client())