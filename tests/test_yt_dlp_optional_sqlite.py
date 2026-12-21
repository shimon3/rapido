"""The beta does not need browser-cookie databases to download direct media."""
from pathlib import Path
import subprocess
import sys
import textwrap
import unittest


# Exercise the exact installed yt-dlp in a fresh interpreter where importing
# sqlite3 is impossible. The only network request is to a local fixture with
# synthetic payload and cookies; no personal browser data is opened.
PROBE = r'''
import hashlib
import http.server
import importlib.abc
from pathlib import Path
import sys
import tempfile
import threading

class NoSQLite(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.partition('.')[0] in {'sqlite3', '_sqlite3'}:
            raise ModuleNotFoundError('SQLite deliberately unavailable', name=fullname)
        return None

assert not any(name.partition('.')[0] in {'sqlite3', '_sqlite3'} for name in sys.modules)
sys.meta_path.insert(0, NoSQLite())
import yt_dlp
from yt_dlp import dependencies
assert dependencies.sqlite3 is None
PAYLOAD = b'rapido synthetic media fixture\n' * 64

class Media(http.server.BaseHTTPRequestHandler):
    def send_media(self, body):
        if self.path not in ('/public.mp4', '/cookie.mp4'):
            self.send_error(404)
            return
        if self.path == '/cookie.mp4' and 'rapido_fixture=local' not in self.headers.get('Cookie', ''):
            self.send_error(403)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'video/mp4')
        self.send_header('Content-Length', str(len(PAYLOAD)))
        self.end_headers()
        if body:
            self.wfile.write(PAYLOAD)
    def do_HEAD(self):
        self.send_media(False)
    def do_GET(self):
        self.send_media(True)
    def log_message(self, *args):
        pass

server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Media)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
try:
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        cookie_file = root / 'cookies.txt'
        cookie_file.write_text('# Netscape HTTP Cookie File\n127.0.0.1\tFALSE\t/\tFALSE\t0\trapido_fixture\tlocal\n',
                               encoding='ascii')
        for name, cookie in (('public', None), ('cookie', str(cookie_file))):
            output = root / (name + '.mp4')
            opts = {'quiet': True, 'no_warnings': True, 'noplaylist': True,
                    'proxy': '', 'outtmpl': str(output), 'format': 'best',
                    'cookiesfrombrowser': None, 'cookiefile': cookie,
                    'socket_timeout': 5, 'retries': 0}
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.extract_info(f'http://127.0.0.1:{server.server_port}/{name}.mp4', download=True)
            assert output.read_bytes() == PAYLOAD
            print(name + ': expected synthetic payload retrieved')
finally:
    server.shutdown()
    server.server_close()
    thread.join(5)
'''


class OptionalSQLiteTests(unittest.TestCase):
    def test_direct_download_and_text_cookie_file_without_sqlite(self):
        completed = subprocess.run([sys.executable, '-c', textwrap.dedent(PROBE)],
                                   cwd=Path(__file__).resolve().parents[1],
                                   capture_output=True, text=True, timeout=45)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn('public: expected synthetic payload retrieved', completed.stdout)
        self.assertIn('cookie: expected synthetic payload retrieved', completed.stdout)


if __name__ == '__main__':
    unittest.main()
