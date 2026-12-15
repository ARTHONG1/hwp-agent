"""Small stdio MCP diagnostic client; uses only Python's standard library."""
from __future__ import annotations

import json
import os
from pathlib import Path
import queue
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parent.parent
PYTHON = ROOT / '.hwp-tools/python/python.exe'
COMMANDS = {
    'kordoc': [str(ROOT/'.hwp-tools/node/node.exe'), str(ROOT / '.hwp-tools/kordoc/node_modules/kordoc/dist/cli.js'), 'mcp'],
    'rhwp': [str(ROOT / '.hwp-tools/rhwp-0.9.0/rhwp/rhwp.exe'), 'mcp-serve'],
}


class McpClient:
    def __init__(self, server: str):
        self.queue = queue.Queue()
        self.errors = []
        self.sequence = 0
        self.process = subprocess.Popen(COMMANDS[server], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, cwd=ROOT, env={**os.environ, 'PYTHONUTF8': '1'},
            text=True, encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW)
        def read_stdout():
            for line in self.process.stdout:
                try:
                    self.queue.put(json.loads(line))
                except json.JSONDecodeError:
                    self.errors.append(line.rstrip())
            self.queue.put({'eof': True})
        def read_stderr():
            for line in self.process.stderr:
                self.errors.append(line.rstrip())
        threading.Thread(target=read_stdout, daemon=True).start()
        threading.Thread(target=read_stderr, daemon=True).start()
        try:
            self.info = self.request('initialize', {'protocolVersion': '2025-06-18',
                'capabilities': {}, 'clientInfo': {'name': 'hwp-workspace-check', 'version': '1.0'}})
            self.send({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
        except BaseException:
            self.close()
            raise

    def send(self, message):
        self.process.stdin.write(json.dumps(message, ensure_ascii=False) + '\n')
        self.process.stdin.flush()

    def request(self, method, params=None, timeout=90):
        self.sequence += 1
        request_id = self.sequence
        self.send({'jsonrpc': '2.0', 'id': request_id, 'method': method, 'params': params or {}})
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            response = self.queue.get(timeout=max(.01, deadline - time.monotonic()))
            if response.get('eof'):
                raise RuntimeError(f'MCP exited: {self.errors[-10:]}')
            if response.get('id') == request_id:
                if 'error' in response:
                    raise RuntimeError(response['error'])
                return response.get('result')
        raise TimeoutError(method)

    def call(self, name, arguments):
        result = self.request('tools/call', {'name': name, 'arguments': arguments})
        if result.get('isError'):
            raise RuntimeError(result)
        return result

    def close(self):
        if self.process.poll() is None:
            try:
                self.process.stdin.close()
            except (BrokenPipeError, OSError):
                pass
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                self.process.wait(timeout=5)


