#!/usr/bin/env python3
"""Static APK server with HTTP Range support and request logging.

The stock `python -m http.server` ignores Range requests and answers them with
a full 200 response. Download managers then append/overwrite at offsets and the
resulting APK has the right size but corrupt bytes, which Android reports as
"problem while parsing the package".

Usage: python scripts/serve-http.py <directory> <port>
"""

from __future__ import annotations

import http.server
import os
import re
import socketserver
import sys
import urllib.parse

RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)$")


class Handler(http.server.SimpleHTTPRequestHandler):
    def send_head(self):  # noqa: N802 (stdlib naming)
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            return super().send_head()
        if not os.path.isfile(path):
            self.send_error(404, "File not found")
            return None

        size = os.path.getsize(path)
        start, end = 0, size - 1
        status = 200
        header = self.headers.get("Range")
        if header:
            match = RANGE_RE.match(header.strip())
            if match:
                first, last = match.groups()
                if first:
                    start = int(first)
                    if last:
                        end = min(int(last), size - 1)
                elif last:
                    start = max(size - int(last), 0)
                if start > end or start >= size:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return None
                status = 206
            else:
                self.send_error(400, "Bad Range header")
                return None

        ctype = self.guess_type(path)
        if path.endswith(".apk"):
            ctype = "application/vnd.android.package-archive"
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(end - start + 1))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header(
            "Content-Disposition",
            f'attachment; filename="{os.path.basename(path)}"',
        )
        self.end_headers()

        handle = open(path, "rb")
        handle.seek(start)
        self._remaining = end - start + 1
        return handle

    def copyfile(self, source, outputfile):  # noqa: N802
        remaining = getattr(self, "_remaining", None)
        if remaining is None:
            return super().copyfile(source, outputfile)
        while remaining > 0:
            chunk = source.read(min(1024 * 1024, remaining))
            if not chunk:
                break
            try:
                outputfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                break
            remaining -= len(chunk)

    def log_message(self, fmt, *args):
        sys.stdout.write(
            "%s %s %s\n" % (self.address_string(), self.log_date_time_string(), fmt % args)
        )
        sys.stdout.flush()


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main() -> None:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        raise SystemExit(2)
    directory = os.path.abspath(sys.argv[1])
    port = int(sys.argv[2])
    os.chdir(directory)
    server = Server(("0.0.0.0", port), Handler)
    print(f"serving {directory} on 0.0.0.0:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
