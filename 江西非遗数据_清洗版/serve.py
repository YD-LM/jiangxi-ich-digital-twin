# 本地静态服务启动脚本（带 no-cache，避免浏览器缓存旧文件）
# 用法: python serve.py  ->  http://localhost:8080
import http.server
import os

ROOT = os.path.dirname(os.path.abspath(__file__))


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    os.chdir(ROOT)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    with http.server.ThreadingHTTPServer(("0.0.0.0", 8080), NoCacheHandler) as httpd:
        print("Serving (no-cache) on http://localhost:8080")
        httpd.serve_forever()
