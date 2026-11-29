"""Ordinary Classic file/DirectShow regression; no progressive endpoint is used."""
import argparse
import ctypes
from ctypes import wintypes as w
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import traceback
import uuid

from progressive_family_test import registration_snapshot


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


class Slave:
    def __init__(self):
        self.user = ctypes.WinDLL('user32', use_last_error=True)
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.owner = None
        self.process = None
        self.latest = {}
        self.events = []
        self.callback_error = None
        self.allow_render_warning = False
        self.acknowledged_warnings = []
        callback = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

        class Copy(ctypes.Structure):
            _fields_ = [('dwData', ctypes.c_size_t), ('cbData', w.DWORD), ('lpData', ctypes.c_void_p)]

        class Class(ctypes.Structure):
            _fields_ = [('style', w.UINT), ('proc', callback), ('extra', ctypes.c_int),
                        ('windowExtra', ctypes.c_int), ('instance', w.HINSTANCE), ('icon', w.HICON),
                        ('cursor', w.HANDLE), ('brush', w.HBRUSH), ('menu', w.LPCWSTR), ('name', w.LPCWSTR)]

        self.Copy = Copy
        self.user.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        self.user.DefWindowProcW.restype = ctypes.c_ssize_t
        self.user.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
        self.user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        self.user.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM,
                                                w.UINT, w.UINT, ctypes.POINTER(ctypes.c_size_t)]
        self.user.SendMessageTimeoutW.restype = ctypes.c_ssize_t
        self.user.PeekMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT, w.UINT]
        self.user.DispatchMessageW.argtypes = [ctypes.POINTER(w.MSG)]

        @callback
        def receiver(hwnd, message, wp, lp):
            if message == 0x4a and self.process is not None:
                pid = w.DWORD()
                self.user.GetWindowThreadProcessId(w.HWND(wp), ctypes.byref(pid))
                if pid.value != self.process.pid:
                    return 0
                try:
                    data = ctypes.cast(lp, ctypes.POINTER(Copy)).contents
                    assert data.cbData <= 1024 * 1024 and data.cbData % 2 == 0
                    value = ctypes.wstring_at(data.lpData, data.cbData // 2).rstrip('\0')
                    self.owner = wp
                    self.latest[data.dwData] = value
                    if data.dwData != 0x50000007:
                        self.events.append(dict(code=hex(data.dwData), value=value,
                                                at=time.monotonic()))
                except BaseException:
                    self.callback_error = traceback.format_exc()
                return 1
            return self.user.DefWindowProcW(hwnd, message, wp, lp)

        self.receiver = receiver
        self.kernel.GetModuleHandleW.argtypes = [w.LPCWSTR]
        self.kernel.GetModuleHandleW.restype = w.HMODULE
        self.instance = self.kernel.GetModuleHandleW(None)
        self.name = 'FoxicMPCompletedFilesPrivate' + uuid.uuid4().hex
        self.cls = Class(0, receiver, 0, 0, self.instance, None, None, None, None, self.name)
        self.user.RegisterClassW.argtypes = [ctypes.POINTER(Class)]
        assert self.user.RegisterClassW(ctypes.byref(self.cls))
        self.user.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD,
                                            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                            w.HWND, w.HMENU, w.HINSTANCE, ctypes.c_void_p]
        self.user.CreateWindowExW.restype = w.HWND
        self.window = self.user.CreateWindowExW(0, self.name, self.name, 0, 0, 0, 0, 0,
                                               None, None, self.instance, None)
        assert self.window

    def pump(self):
        msg = w.MSG()
        while self.user.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            self.user.DispatchMessageW(ctypes.byref(msg))
        assert not self.callback_error, self.callback_error

    def command(self, code, value=''):
        assert self.owner
        text = ctypes.create_unicode_buffer(value)
        data = self.Copy(code, ctypes.sizeof(text), ctypes.cast(text, ctypes.c_void_p))
        result = ctypes.c_size_t()
        assert self.user.SendMessageTimeoutW(self.owner, 0x4a, self.window,
                                            ctypes.addressof(data), 2, 2000, ctypes.byref(result))

    def wait(self, predicate, description, seconds=15):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self.pump()
            assert self.process.poll() is None, ('player exit', self.process.returncode)
            if self.allow_render_warning:
                for window in self.windows():
                    children = window['children']
                    warning = next((c for c in children if c['controlId'] == 10201 and
                                    'could not render some of the pins' in c['title']), None)
                    close = next((c for c in children if c['controlId'] == 1 and
                                  c['windowClass'] == 'Button' and c['title'] == 'Close'), None)
                    if window['windowClass'] == '#32770' and warning and close:
                        pid = w.DWORD()
                        self.user.GetWindowThreadProcessId(window['hwnd'], ctypes.byref(pid))
                        assert pid.value == self.process.pid
                        self.acknowledged_warnings.append(warning['title'])
                        assert self.user.PostMessageW(window['hwnd'], 0x111, 1, close['hwnd'])
                        self.allow_render_warning = False
            if self.owner:
                self.command(0xa0003004)
                self.pump()
            if predicate():
                return
            time.sleep(.025)
        raise AssertionError((description, self.latest, self.events[-10:]))

    def position(self):
        return float(self.latest.get(0x50000007, '-1').replace(',', '.'))

    def windows(self):
        """Read only this test child's dialogs; never inspect other applications."""
        rows = []
        callback = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        self.user.EnumWindows.argtypes = [callback, w.LPARAM]
        self.user.EnumChildWindows.argtypes = [w.HWND, callback, w.LPARAM]
        self.user.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
        self.user.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
        self.user.GetDlgCtrlID.argtypes = [w.HWND]

        def item(hwnd):
            title, name = ctypes.create_unicode_buffer(4096), ctypes.create_unicode_buffer(256)
            self.user.GetWindowTextW(hwnd, title, 4096)
            self.user.GetClassNameW(hwnd, name, 256)
            return dict(hwnd=int(hwnd), title=title.value, windowClass=name.value,
                        controlId=self.user.GetDlgCtrlID(hwnd))

        @callback
        def visit(hwnd, _):
            pid = w.DWORD()
            self.user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == self.process.pid:
                row = item(hwnd)
                row['children'] = []
                @callback
                def child(control, _):
                    row['children'].append(item(control))
                    return True
                self.user.EnumChildWindows(hwnd, child, 0)
                rows.append(row)
            return True
        self.user.EnumWindows(visit, 0)
        return rows

    def close(self):
        code = None
        if self.process is not None:
            if self.process.poll() is None and self.owner:
                self.user.PostMessageW(self.owner, 0x10, 0, 0)
            deadline = time.monotonic() + 10
            while self.process.poll() is None and time.monotonic() < deadline:
                self.pump()
                time.sleep(.025)
            if self.process.poll() is None:
                self.process.kill()
                self.process.wait()
            code = self.process.returncode
        self.user.DestroyWindow.argtypes = [w.HWND]
        self.user.DestroyWindow(self.window)
        self.user.UnregisterClassW.argtypes = [w.LPCWSTR, w.HINSTANCE]
        self.user.UnregisterClassW(self.name, self.instance)
        return code


def exercise(player, corpus, case, snapshot=None, symbols=None):
    slave = Slave()
    row = dict(file=case['file'], expected=case['expected'], sourceSha256=case['sha256'],
               normalFile=True, progressiveApiUsed=False)
    try:
        slave.process = subprocess.Popen([str(player), '/new', '/nofocus', '/minimized',
                                          '/slave', str(slave.window), '/open', str(corpus/case['file'])],
                                         cwd=player.parent)
        slave.wait(lambda: bool(slave.owner), 'slave connection')
        if case['expected'] == 'reject':
            slave.allow_render_warning = True
            slave.wait(lambda: any(e['code'] == '0x50000001' and e['value'] == '1'
                                   for e in slave.events) and slave.latest.get(0x50000001) == '0',
                       'invalid input rejected')
            assert 0x50000003 not in slave.latest, slave.latest
            slave.allow_render_warning = False
            row['rejected'] = True
            row['acknowledgedPrivateRenderWarnings'] = slave.acknowledged_warnings
            slave.command(0xa0000000, str(corpus/'Русский H264.mp4'))
        slave.wait(lambda: slave.latest.get(0x50000001) == '2', 'normal file loaded')
        slave.command(0xa0003002)
        slave.wait(lambda: 0x50000003 in slave.latest, 'file identity/duration')
        info = slave.latest[0x50000003].split('|')
        expected = corpus/('Русский H264.mp4' if case['expected'] == 'reject' else case['file'])
        # NOWPLAYING's label can be the basename. The playlist supplies the path.
        assert info[-2] in (expected.name, str(expected)), info
        slave.command(0xa0003003)
        slave.wait(lambda: 0x50000006 in slave.latest, 'playlist file identity')
        assert slave.latest[0x50000006].split('|')[0] == str(expected), slave.latest
        row['openedPath'] = str(expected)
        duration = float(info[-1])
        assert 2 <= duration <= 4, info
        row['durationSecondsRounded'] = duration
        slave.command(0xa0000004)
        slave.wait(lambda: slave.position() > .2, 'playback clock advances')
        row['startedAt'] = slave.position()
        slave.command(0xa0000005)
        slave.wait(lambda: slave.latest.get(0x50000002) == '1', 'pause')
        # Observe the graph clock, not just the command acknowledgment.
        began = time.monotonic()
        slave.wait(lambda: time.monotonic() - began > .15, 'pause settling')
        paused = slave.position()
        began = time.monotonic()
        slave.wait(lambda: time.monotonic() - began > .2, 'stable pause')
        assert abs(slave.position() - paused) < .06, (paused, slave.position())
        row['pauseStable'] = True
        slave.command(0xa0002000, '1.25')
        slave.wait(lambda: abs(slave.position() - 1.25) < .18, 'absolute seek')
        row['seekActual'] = slave.position()
        slave.command(0xa0000001)
        slave.wait(lambda: slave.position() < .1 and slave.latest.get(0x50000002) == '2', 'stop/reset')
        slave.command(0xa0000004)
        slave.wait(lambda: slave.position() > .2, 'play after stop')
        row['stopPlay'] = True
        slave.wait(lambda: 0x50000009 in slave.latest, 'natural end of stream', 15)
        row['naturalEnd'] = True
        if case['expected'] == 'reject':
            row['recovered'] = True
        row['passed'] = True
    except BaseException:
        row.update(passed=False, error=traceback.format_exc())
        row['ownedWindowsAtFailure'] = slave.windows()
        if snapshot and slave.process is not None and slave.process.poll() is None:
            try:
                captured = subprocess.run([str(snapshot), str(slave.process.pid), str(player),
                                           str(symbols or player.parent)], capture_output=True, timeout=90)
                row['threadSnapshotExitCode'] = captured.returncode
                row['threadSnapshot'] = json.loads(captured.stdout) if captured.returncode == 0 else captured.stderr.decode(errors='replace')
            except BaseException:
                row['threadSnapshotError'] = traceback.format_exc()
    finally:
        row['events'] = slave.events
        row['playerExitCode'] = slave.close()
        if row['playerExitCode'] != 0:
            row['passed'] = False
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--player', type=Path, required=True)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--case', action='append', default=[])
    parser.add_argument('--thread-snapshot', type=Path)
    parser.add_argument('--symbols', type=Path)
    args = parser.parse_args()
    player, corpus, report = args.player.resolve(), args.corpus.resolve(), args.report.resolve()
    report.parent.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((corpus/'manifest.json').read_text(encoding='utf-8'))
    cases = [c for c in manifest['cases'] if not args.case or c['file'] in args.case]
    assert cases
    before = registration_snapshot()
    hashes = {str(corpus/c['file']): sha(corpus/c['file']) for c in manifest['cases']}
    assert all(hashes[str(corpus/c['file'])] == c['sha256'] for c in manifest['cases'])
    result = dict(schema=1, edition='Windows Classic', playerSha256=sha(player),
                  corpusManifestSha256=sha(corpus/'manifest.json'), results=[],
                  renderers='Null Video Renderer (Uncompressed); Null Audio Renderer (Uncompressed)',
                  physicalOutputTested=False)
    try:
        with tempfile.TemporaryDirectory(prefix='foxicmp-classic-runtime-completed-') as directory:
            clone = Path(directory)
            private = clone/player.name
            shutil.copy2(player, private)
            for path in player.parent.glob('*.dll'):
                shutil.copy2(path, clone/path.name)
            private.with_suffix('.ini').write_text(
                '[Settings]\nContextMenuPrompted=1\nContextMenuEnabled=0\nMultipleInstances=1\n'
                'KeepHistory=0\nRememberFilePos=0\nRememberWindowPos=0\n'
                '[Audio]\nVolume=0\nAudioRenderer=Null Audio Renderer (Uncompressed)\n'
                '[Video]\nVideoRenderer=11\n', encoding='utf-16')
            for case in cases:
                row = exercise(private, corpus, case, args.thread_snapshot, args.symbols)
                result['results'].append(row)
                dump(report, result)
                print(case['file'], 'PASS' if row['passed'] else 'FAIL', flush=True)
    finally:
        result['registrationUnchanged'] = registration_snapshot() == before
        result['sourcesUnchanged'] = all(sha(Path(p)) == value for p, value in hashes.items())
        result['result'] = 'PASS' if (len(result['results']) == len(cases) and
            all(r['passed'] for r in result['results']) and result['registrationUnchanged'] and
            result['sourcesUnchanged']) else 'FAIL'
        dump(report, result)
    return int(result['result'] != 'PASS')


if __name__ == '__main__':
    raise SystemExit(main())
