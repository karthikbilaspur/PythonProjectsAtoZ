"""
Custom WSGI Middleware for Logging and Basic Auth
Run: python 174_wsgi_middleware.py
Test: curl -u admin:secret http://localhost:8000/
"""
import time
import base64
from wsgiref.simple_server import make_server
from datetime import datetime

class LoggingAuthMiddleware:
    def __init__(self, app, username="admin", password="secret"):
        """
        app: असली WSGI app जिसे wrap करना है
        username/password: valid credentials
        """
        self.app = app
        self.username = username
        self.password = password

    def __call__(self, environ, start_response):
        """
        यही WSGI का main function है. हर request यहाँ आएगी
        """
        # 1. LOGGING: Request आने का time note करो
        start_time = time.time()
        method = environ.get('REQUEST_METHOD')
        path = environ.get('PATH_INFO')
        ip = environ.get('REMOTE_ADDR', 'unknown')

        # 2. AUTH CHECK: Header में credentials देखो
        auth_header = environ.get('HTTP_AUTHORIZATION')

        if not self._is_authenticated(auth_header):
            # Auth fail → 401 भेजो, असली app तक जाने ही मत दो
            return self._send_401(start_response, start_time, method, path, ip)

        # 3. AUTH PASS: असली app को call करो
        # लेकिन start_response को wrap करना पड़ेगा ताकि हम status code log कर सकें
        def custom_start_response(status, headers, exc_info=None):
            # Response जाने से पहले log करो
            duration = (time.time() - start_time) * 1000 # ms में
            print(f"[{datetime.now()}] {ip} {method} {path} → {status} {duration:.2f}ms")
            return start_response(status, headers, exc_info)

        # असली app को call करो
        return self.app(environ, custom_start_response)

    def _is_authenticated(self, auth_header):
        """Basic Auth check करे: 'Basic base64(user:pass)'"""
        if not auth_header or not auth_header.startswith('Basic '):
            return False

        try:
            encoded = auth_header.split(' ')[1]
            decoded = base64.b64decode(encoded).decode('utf-8')
            user, pwd = decoded.split(':', 1)
            return user == self.username and pwd == self.password
        except Exception:
            return False

    def _send_401(self, start_response, start_time, method, path, ip):
        """Unauthorized response भेजो"""
        duration = (time.time() - start_time) * 1000
        body = b'401 Unauthorized: Please provide valid credentials'
        headers = [
            ('Content-Type', 'text/plain'),
            ('WWW-Authenticate', 'Basic realm="Login Required"'),
            ('Content-Length', str(len(body)))
        ]
        print(f"[{datetime.now()}] {ip} {method} {path} → 401 Unauthorized {duration:.2f}ms")
        start_response('401 Unauthorized', headers)
        return [body]

# एक simple WSGI app जो middleware के अंदर wrap होगी
def simple_app(environ, start_response):
    """ये हमारा असली app है"""
    path = environ.get('PATH_INFO')
    body = f'Hello! You accessed {path} successfully.'.encode('utf-8')
    headers = [
        ('Content-Type', 'text/plain'),
        ('Content-Length', str(len(body)))
    ]
    start_response('200 OK', headers)
    return [body]

if __name__ == '__main__':
    # Middleware को app के ऊपर wrap करो
    app_with_middleware = LoggingAuthMiddleware(simple_app, username="admin", password="secret")

    # Server start करो
    port = 8000
    with make_server('', port, app_with_middleware) as httpd:
        print(f"Server running on http://localhost:{port}")
        print("Try: curl -u admin:secret http://localhost:8000/dashboard")
        print("Or: curl http://localhost:8000/ # this will fail auth")
        httpd.serve_forever()
        