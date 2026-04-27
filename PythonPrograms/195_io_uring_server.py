"""
195_io_uring_server.py - Async TCP server using io_uring via cffi

io_uring: Linux kernel API for async IO. One syscall for submit+complete.
This server accepts connections, reads, and echoes using a single ring.
Run: sudo apt install liburing-dev
     pip install cffi
     sudo python 195_io_uring_server.py # needs root for low port or use 8080
"""
import socket
import os
import cffi
import errno
import sys

# --- 1. CFFI: bind liburing + syscalls ---
ffi = cffi.FFI()
ffi.cdef("""
    struct io_uring {};
    struct io_uring_sqe {};
    struct io_uring_cqe {};

    int io_uring_queue_init(unsigned, struct io_uring *, unsigned);
    void io_uring_queue_exit(struct io_uring *);
    struct io_uring_sqe *io_uring_get_sqe(struct io_uring *);
    int io_uring_submit(struct io_uring *);
    int io_uring_wait_cqe(struct io_uring *, struct io_uring_cqe **);
    void io_uring_cqe_seen(struct io_uring *, struct io_uring_cqe *);

    void io_uring_prep_accept(struct io_uring_sqe *, int, struct sockaddr *, socklen_t *, int);
    void io_uring_prep_recv(struct io_uring_sqe *, int, void *, unsigned, int);
    void io_uring_prep_send(struct io_uring_sqe *, int, const void *, unsigned, int);
    void io_uring_sqe_set_data(struct io_uring_sqe *, void *);

    int close(int);
""")
liburing = ffi.dlopen("liburing.so.2") # Ubuntu: liburing2

# --- 2. Ring + opcodes for our state machine ---
IORING_SETUP_SQPOLL = 1 << 1 # kernel polls SQ, optional
QUEUE_DEPTH = 256
PORT = 8080
BUFSIZE = 4096

OP_ACCEPT = 0
OP_READ = 1
OP_WRITE = 2

class Conn:
    """Per-connection state stored in cqe.user_data"""
    def __init__(self, fd, op, buf=None):
        self.fd = fd
        self.op = op
        self.buf = buf or ffi.new("char[]", BUFSIZE)
        self.handle = ffi.new_handle(self) # keep alive for user_data

# --- 3. Submit helpers ---
def submit_accept(ring, srv_fd):
    sqe = liburing.io_uring_get_sqe(ring)
    if sqe == ffi.NULL: raise RuntimeError("SQ full")
    liburing.io_uring_prep_accept(sqe, srv_fd, ffi.NULL, 0)
    conn = Conn(srv_fd, OP_ACCEPT)
    liburing.io_uring_sqe_set_data(sqe, conn.handle)

def submit_recv(ring, client_fd):
    sqe = liburing.io_uring_get_sqe(ring)
    if sqe == ffi.NULL: return False
    conn = Conn(client_fd, OP_READ)
    liburing.io_uring_prep_recv(sqe, client_fd, conn.buf, BUFSIZE, 0)
    liburing.io_uring_sqe_set_data(sqe, conn.handle)
    return True

def submit_send(ring, client_fd, buf, nbytes):
    sqe = liburing.io_uring_get_sqe(ring)
    if sqe == ffi.NULL: return False
    conn = Conn(client_fd, OP_WRITE, buf)
    liburing.io_uring_prep_send(sqe, client_fd, conn.buf, nbytes, 0)
    liburing.io_uring_sqe_set_data(sqe, conn.handle)
    return True

# --- 4. Main event loop ---
def main():
    # Setup listening socket
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", PORT))
    srv.listen(128)
    srv_fd = srv.fileno()
    os.set_blocking(srv_fd, False)
    print(f"Listening on 0.0.0.0:{PORT} with io_uring")

    # Init io_uring
    ring = ffi.new("struct io_uring *")
    ret = liburing.io_uring_queue_init(QUEUE_DEPTH, ring, 0)
    if ret < 0: raise OSError(-ret, "io_uring_queue_init failed")

    # Prime accept
    submit_accept(ring, srv_fd)
    liburing.io_uring_submit(ring)

    cqe_ptr = ffi.new("struct io_uring_cqe **")
    try:
        while True:
            # Wait for at least one completion
            ret = liburing.io_uring_wait_cqe(ring, cqe_ptr)
            if ret < 0: raise OSError(-ret, "io_uring_wait_cqe")
            cqe = cqe_ptr[0]

            conn = ffi.from_handle(cqe.user_data)
            res = cqe.res
            liburing.io_uring_cqe_seen(ring, cqe)

            if res < 0: # error or EOF
                if conn.op!= OP_ACCEPT:
                    liburing.close(conn.fd)
                continue

            if conn.op == OP_ACCEPT:
                client_fd = res
                print(f"Accept fd={client_fd}")
                os.set_blocking(client_fd, False)
                submit_recv(ring, client_fd) # start read
                submit_accept(ring, srv_fd) # keep accepting
                liburing.io_uring_submit(ring)

            elif conn.op == OP_READ:
                if res == 0: # EOF
                    liburing.close(conn.fd)
                else:
                    print(f"Read {res} bytes fd={conn.fd}")
                    submit_send(ring, conn.fd, conn.buf, res) # echo
                    liburing.io_uring_submit(ring)

            elif conn.op == OP_WRITE:
                submit_recv(ring, conn.fd) # read again
                liburing.io_uring_submit(ring)

    except KeyboardInterrupt:
        print("\nShutting down")
    finally:
        liburing.io_uring_queue_exit(ring)
        srv.close()

if __name__ == "__main__":
    if sys.platform!= "linux":
        print("io_uring requires Linux 5.1+"); sys.exit(1)
    main()