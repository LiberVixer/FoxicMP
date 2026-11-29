"""Run ordinary players on private copies of current and legacy profiles."""
import argparse
import configparser
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def classic_ini(path):
    raw = path.read_bytes()
    text = raw.decode('utf-16') if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else raw.decode('utf-8-sig')
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.optionxform = str
    settings.read_string(text)
    return settings


def classic_snapshot(path):
    settings = classic_ini(path)
    return {section.casefold()+'/'+key.casefold(): value
            for section in settings.sections() for key, value in settings.items(section)}


def snapshot(helper, path):
    result = subprocess.run([str(helper), '--settings-snapshot', str(path)],
                            capture_output=True, timeout=15)
    assert result.returncode == 0, (result.returncode, result.stderr)
    return json.loads(result.stdout)


def classic_guard(path):
    settings = classic_ini(path)
    fields = {'Settings': {'ContextMenuPrompted': '1', 'ContextMenuEnabled': '0',
               'MultipleInstances': '1', 'CheckForUpdates': '0'},
              'Audio': {'AudioRenderer': 'Null Audio Renderer (Uncompressed)', 'DualAudioOtput': '0'},
              'Video': {'VideoRenderer': '11'}, 'WebServer': {'EnableWebServer': '0'},
              'ProfileRetentionProbe': {'Opaque': 'retain-this-value', 'Unicode': 'Профиль 日本語'}}
    for section, entries in fields.items():
        if not settings.has_section(section):
            settings.add_section(section)
        for key, value in entries.items():
            settings.set(section, key, value)
    stream = io.StringIO()
    settings.write(stream, space_around_delimiters=False)
    path.write_text(stream.getvalue(), encoding='utf-16')
    return [s.casefold()+'/'+k.casefold() for s, fields in fields.items() for k in fields]


QT_RUNTIME = {'window/geometry', 'playlist/dockState', 'playlist/dockGeometry',
              'playlist/tabsV1', 'files/playlist', 'files/currentIndex', 'files/lastDirectory', 'history/files'}
CLASSIC_RUNTIME = {'settings/lastwindowsize', 'settings/lastwindowpos', 'settings/lastwindowtype',
                   'settings/lastopendir', 'settings/lastsaveplaylistdir', 'settings/lastplaylist',
                   'settings/lastfullscreen', 'settings/lastopenedfile', 'settings/panscanzoom',
                   'settings/lastfile', 'settings/lastfilepos'}


def allowed(key, classic, media_position_key):
    return key in CLASSIC_RUNTIME or key.startswith(('recentfiles/', 'fileposition/')) if classic else (
        key in QT_RUNTIME or key == media_position_key)


def launch_classic(player, media):
    sys.path.insert(0, str(Path(__file__).resolve().parent/'windows'))
    from completed_files_regression import Slave
    slave = Slave()
    result = {}
    try:
        slave.process = subprocess.Popen([str(player), '/new', '/nofocus', '/minimized', '/slave',
                                          str(slave.window), '/play', str(media)], cwd=player.parent)
        slave.wait(lambda: slave.owner is not None and slave.position() > .2, 'copied profile playback')
        result['observedPosition'] = slave.position()
        slave.command(0xa0000005)
        slave.wait(lambda: slave.latest.get(0x50000002) == '1', 'copied profile pause')
    finally:
        result['exitCode'] = slave.close()
    assert result['exitCode'] == 0, result
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['player', 'profile', 'media', 'report']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--edition', choices=['qt', 'classic'], required=True)
    parser.add_argument('--settings-helper', type=Path)
    args = parser.parse_args()
    player, profile, media, report = [getattr(args, k).resolve() for k in ['player', 'profile', 'media', 'report']]
    report.parent.mkdir(parents=True, exist_ok=True)
    classic = args.edition == 'classic'
    original = sha(profile)
    media_position_key = 'positions/' + hashlib.sha256(media.as_posix().encode('utf-8')).hexdigest()
    if classic:
        sys.path.insert(0, str(Path(__file__).resolve().parent/'windows'))
        from progressive_family_test import registration_snapshot
        registration = registration_snapshot()
    results = []
    cases = ['current-copy', 'legacy-custom'] + ([] if classic else ['version1-custom'])
    try:
        with tempfile.TemporaryDirectory(prefix='foxicmp-profiles-') as temporary:
            root = Path(temporary)
            neighbor = root/'Соседняя установка'
            neighbor.mkdir()
            (neighbor/'player.ini').write_bytes(b'[unrelated]\nvolume=99\n')
            (neighbor/'favorite.mpcpl').write_bytes(b'untouched neighbor playlist')
            neighbor_before = {str(p): sha(p) for p in neighbor.iterdir()}
            for case in cases:
                row = dict(case=case, cycles=[])
                try:
                    directory = root/('Профиль '+case)
                    directory.mkdir()
                    executable = player
                    if classic:
                        executable = directory/player.name
                        shutil.copy2(player, executable)
                        for path in player.parent.glob('*.dll'):
                            shutil.copy2(path, directory/path.name)
                        if (profile.parent/'Lang').is_dir():
                            shutil.copytree(profile.parent/'Lang', directory/'Lang')
                    ini = executable.with_suffix('.ini') if classic else directory/'FoxicMPQt.ini'
                    if case == 'current-copy':
                        shutil.copy2(profile, ini)
                    elif classic:
                        ini.write_text('[Settings]\nRememberWindowPos=0\nLimitWindowProportions=1\n'
                            'ChapterMarker=1\nThemeBrightness=23\n[Audio]\nVolume=37\nMute=1\n'
                            '[OSD]\nShowOSD=1\n', encoding='utf-16')
                    if classic:
                        guards = classic_guard(ini)
                        before = classic_snapshot(ini)
                    else:
                        command = [str(args.settings_helper.resolve()),
                            '--settings-prepare' if case == 'current-copy' else '--settings-seed',
                            str(ini), 'legacy' if case == 'legacy-custom' else 'version1']
                        prepared = subprocess.run(command, capture_output=True, timeout=15)
                        assert prepared.returncode == 0, (prepared.returncode, prepared.stderr)
                        guards = ['integration/prompted', 'integration/enabled', 'integration/checkOnStartup',
                            'input/mpris', 'web/enabled', 'desktop/closeToTray', 'playback/hardwareDecoding',
                            'video/output', 'audio/mute', 'audio/device', 'audio/dualOutput',
                            'playlist/determineDuration', 'probe/opaque']
                        before = snapshot(args.settings_helper.resolve(), ini)
                    asset = directory/'UserAssets/personal.bin'
                    asset.parent.mkdir()
                    asset.write_bytes(b'personal\0do not replace\xff')
                    asset_hash = sha(asset)
                    row.update(initialKeyCount=len(before), isolatedGuardKeys=guards,
                               inputProfileSha256=original if case == 'current-copy' else None)
                    previous = before
                    for cycle in range(2):
                        began = time.monotonic()
                        if classic:
                            receipt = launch_classic(executable, media)
                            after = classic_snapshot(ini)
                        else:
                            command = [str(player), '--profile', str(directory), '--new-instance',
                                       '--no-activate', '--after', 'exit', str(media)]
                            with (report.parent/('%s-%s-%d.log' % (args.edition, case, cycle))).open('wb') as log:
                                child = subprocess.Popen(command, cwd=player.parent, stdin=subprocess.DEVNULL,
                                                         stdout=log, stderr=subprocess.STDOUT)
                                try:
                                    code = child.wait(timeout=35)
                                except subprocess.TimeoutExpired:
                                    child.kill(); child.wait(); raise
                            receipt = dict(exitCode=code)
                            assert code == 0, receipt
                            after = snapshot(args.settings_helper.resolve(), ini)
                        changed = [k for k in previous if after.get(k) != previous[k]]
                        unexpected = [k for k in changed if not allowed(k, classic, media_position_key)]
                        receipt.update(cycle=cycle, elapsedSeconds=time.monotonic()-began,
                            comparedExistingKeys=len(previous), changedKeys=changed,
                            unexpectedChanges=unexpected, addedKeys=sorted(set(after)-set(previous)),
                            personalAssetUnchanged=sha(asset) == asset_hash,
                            neighborUnchanged={str(p): sha(p) for p in neighbor.iterdir()} == neighbor_before,
                            orphanIniLock=(Path(str(ini)+'.lock').exists()))
                        row['cycles'].append(receipt)
                        assert not unexpected, ('Unexpected profile changes', unexpected)
                        assert receipt['personalAssetUnchanged'] and receipt['neighborUnchanged'] and not receipt['orphanIniLock']
                        previous = after
                    row['passed'] = True
                except BaseException:
                    row.update(passed=False, error=traceback.format_exc())
                results.append(row)
                dump(report, dict(result='RUNNING', results=results))
                print(case, 'PASS' if row['passed'] else 'FAIL', flush=True)
    finally:
        result = dict(schema=1, edition=args.edition, platform=sys.platform, playerSha256=sha(player),
            profileSourceSha256=original, sourceProfileUnchanged=sha(profile) == original,
            registrationUnchanged=registration_snapshot() == registration if classic else None,
            results=results, harvesterChanged=False)
        result['result'] = 'PASS' if len(results) == len(cases) and all(r['passed'] for r in results) and result['sourceProfileUnchanged'] and (not classic or result['registrationUnchanged']) else 'FAIL'
        dump(report, result)
    return int(result['result'] != 'PASS')


if __name__ == '__main__':
    raise SystemExit(main())
