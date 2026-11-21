"""Validate finite WebM/Opus edges with independent reference decoding."""
import argparse
from pathlib import Path
import json
import subprocess
import tempfile
from types import SimpleNamespace
import uuid

from progressive_growing_ts_fixture import publish
from progressive_indexed_mov_test import controls, ordinary, probe
from progressive_mux_ts_conformance import Rpc
from progressive_webm_fixtures import element
from progressive_webm_opus_remux_preflight import children
from progressive_webm_vfr_preflight import ebml, unsigned
from fractions import Fraction


def rewrite(raw, skip, samples, origin, one_frame):
    _, _, _, segment = next(children(raw, 0, len(raw)))
    video, audio = 1, 2
    one_audio = samples is not None

    def track_fields(start, end):
        result = bytearray()
        for tag, at, body, stop in children(raw, start, end):
            value = raw[body:stop]
            if tag == 0x63a2 and value.startswith(b'OpusHead'):
                value = value[:10] + skip.to_bytes(2, 'little') + value[12:]
            if tag == 0x56aa:
                result += unsigned(tag, (skip*1000000000+24000)//48000)
            elif tag == 0x23e383 and one_frame:
                continue
            else:
                result += ebml(tag, value)
        return result

    def cluster(start, end):
        output = bytearray()
        for tag, at, body, stop in children(raw, start, end):
            value = raw[body:stop]
            if tag == 0xe7:
                output += unsigned(tag, int.from_bytes(value, 'big')+origin)
            elif tag in (0xa3, 0xa0):
                if tag == 0xa0:
                    value = next(raw[b:z] for t, _, b, z in children(raw, body, stop) if t==0xa1)
                track = value[0] & 0x7f
                if track == audio and one_audio:
                    pad = (960-skip-samples)*1000000000//48000
                    output += ebml(0xa0, ebml(0xa1, value[:3]+b'\0'+value[4:]) +
                                   ebml(0x75a2, pad.to_bytes(4, 'big', signed=True)))
                elif track == video and one_frame:
                    output += ebml(0xa0, ebml(0xa1, value[:3]+b'\0'+value[4:]) + unsigned(0x9b, 40))
                else:
                    output += raw[at:stop]
        return output

    tag, start, _ = element(raw, segment)
    assert tag == 0x18538067
    result = bytearray()
    for tag, at, body, stop in children(raw, start, len(raw)):
        if tag == 0x1654ae6b:
            result += ebml(tag, b''.join(ebml(t, track_fields(b,e))
                                         for t, _, b, e in children(raw, body, stop) if t==0xae))
            tracks = [int.from_bytes(raw[b:e], 'big')
                      for t, _, p, q in children(raw, body, stop) if t==0xae
                      for f, _, b, e in children(raw, p, q) if f==0x83]
            if tracks == [2]:
                audio = 1
        elif tag == 0x1f43b675:
            result += ebml(tag, cluster(body, stop))
        elif tag == 0x1549a966:
            result += ebml(tag, b''.join(raw[a:e] for t, a, _, e in children(raw, body, stop)
                                         if t not in (0x4489, 0xbf)))
    return raw[:segment] + ebml(0x18538067, result + ebml(0xec, b'\0'*64))


def prepare(root, selected):
    for name, video, audio, skip, samples, origin in [
        ('audio-one-sample', 0, 1, 313, 1, 0),
        ('audio-origin', 0, 16, 312, None, 2000),
        ('vp9-one-audio-sample', 16, 1, 313, 1, 2000),
        ('vp9-one-frame', 0.04, 16, 312, None, 2000),
    ]:
        if selected and name not in selected:
            continue
        folder = root/name
        folder.mkdir(parents=True, exist_ok=True)
        path = folder/'source.webm'
        command = ['ffmpeg', '-v', 'error', '-y']
        if video:
            command += ['-f', 'lavfi', '-i', f'testsrc2=size=160x96:rate=25:duration={video}']
        channels = '1' if samples is not None else '2'
        command += ['-f', 'lavfi', '-i', f'aevalsrc=0.2*cos(2*PI*697*t):s=48000:d={audio}',
                    '-c:a', 'libopus', '-ac', channels, '-frame_duration', '20']
        if video:
            command += ['-c:v', 'libvpx-vp9', '-threads', '2', '-g', '25', '-lag-in-frames', '0']
        if samples is not None:
            # Leave a nonzero waveform at the sample selected by DiscardPadding.
            command += ['-af', 'atrim=end_sample=320']
        subprocess.run([*command, '-cluster_time_limit', '500', str(path)], check=True, capture_output=True)
        path.write_bytes(rewrite(path.read_bytes(), skip, samples, origin, video==0.04))
        reference = probe(path)
        duration = max(video, audio if samples is None else samples/48000)
        model = dict(schemaVersion=2, sessionId=uuid.uuid4().hex, generation='1', revision='1',
                     writer=dict(instanceId=uuid.uuid4().hex, state='downloading'),
                     timeline=dict(timebase=dict(numerator=1, denominator=10000000), live=False,
                                   duration=str(round(duration*10000000)+int(video==16)*70000),
                                   timestampOffset=str(origin*10000)),
                     resources=[dict(id='webm', name='source.part', length=str(path.stat().st_size),
                                     state='downloading', ranges=[])],
                     tracks=[dict(id=kind, kind=kind, required=True, codecHint=codec,
                                  containerHint='webm-muxed' if video else 'webm', state='downloading',
                                  source=dict(resourceId='webm'), initializationReady=True)
                             for kind, codec in ([('video','vp9')] if video else [])+[('audio','opus')]])
        (folder/'model.json').write_text(json.dumps(model))
        (folder/'reference.json').write_text(json.dumps(reference))
        (folder/'pcm.json').write_text(json.dumps(dict(skip=skip, samples=samples)))


def corpus(root, cases, *, for_ui=False):
    for folder in sorted(root.iterdir()):
        if not (folder/'model.json').is_file() or (cases and folder.name not in cases):
            continue
        path = folder/'source.webm'
        raw = path.read_bytes()
        model = json.loads((folder/'model.json').read_text())
        ref = json.loads((folder/'reference.json').read_text())
        groups = [[p for p in ref['packets'] if p['codec_type']==t['kind']] for t in model['tracks']]
        scales = [Fraction(s['time_base']) for s in ref['streams']]

        def publisher(value, data, directory, prefix, **kwargs):
            # An exact end of a Cluster is required for publication. The
            # one-frame case needs the full media envelope to prove video EOF.
            _, _, start = element(data, 0)
            _, body, end = element(data, start)
            cutoff = next((e for tag, _, _, e in children(data, body, end)
                           if tag==0x1f43b675 and e>=prefix), len(data))
            if not for_ui or folder.name=='vp9-one-frame' or kwargs.get('complete'):
                cutoff = len(data)
            return publish(value, data, directory, cutoff, **kwargs)
        yield folder.name, path, raw, model, groups, scales, publisher


def native(args):
    rows = []
    for name, path, raw, model, groups, scales, publisher in corpus(args.corpus, args.case):
        with tempfile.TemporaryDirectory(prefix='foxicmp-webm-edges-') as temp:
            root = Path(temp)
            directory = root/'media'
            directory.mkdir()
            rpc = Rpc([args.runner, '--registry', str(root/'readers')])
            try:
                downloaded = publisher(model, raw, directory, len(raw))
                answer = rpc('open', directory=str(directory), session=downloaded)
                assert answer['ok'], (name, answer)
                index = rpc('index', sampleTimes=True)
                tracks = index['tracks']
                assert [x['samples'] for x in tracks]==[len(g) for g in groups], (name,index)
                geometry = json.loads((path.parent/'pcm.json').read_text())
                if geometry['samples']==1:
                    last = tracks[-1]['lastSample']
                    assert abs(int(last['end'])-208)<=1, (name,last)
                value = publisher(model, raw, directory, len(raw), previous=downloaded, complete=True)
                assert rpc('publish', session=value)['ok']
                for k, view in enumerate(rpc('layout')['tracks']):
                    projection = root/f'{k}.webm'
                    size = int(view['available'])
                    with projection.open('wb') as output:
                        for at in range(0,size,65536):
                            reply = rpc('read', decoder=True, track=k, offset=str(at),
                                        length=str(min(65536,size-at)))
                            assert reply['bytesRead']>0, (name,reply)
                            output.write(bytes.fromhex(reply['hex']))
                    projected_probe = probe(projection)
                    actual = projected_probe['packets']
                    assert [p['data_hash'] for p in actual]==[p['data_hash'] for p in groups[k]], name
                    clock = Fraction(projected_probe['streams'][0]['time_base'])
                    assert [int(p['pts'])*clock for p in actual]==[int(p['pts'])*scales[k] for p in groups[k]], name
                    if model['tracks'][k]['kind']=='audio':
                        def pcm(file):
                            return subprocess.check_output([
                                'ffmpeg','-v','error','-flags2','+skip_manual','-i',str(file),
                                '-map','0:a:0','-c:a','pcm_s16le','-f','s16le','-'])
                        projected, reference = pcm(projection), pcm(path)
                        assert projected == reference, (name, 'decoded Opus payload differs')
                        if geometry['samples']==1:
                            at = 2*geometry['skip']
                            assert projected[at:at+2] not in (b'', b'\0\0'), (name, 'silent or missing one-sample reference')
                    else:
                        def frames(file):
                            return subprocess.check_output([
                                'ffmpeg','-v','error','-i',str(file),'-map','0:v:0',
                                '-fps_mode','passthrough','-c:v','rawvideo','-threads','1',
                                '-f','hash','-hash','sha256','-'])
                        assert frames(projection)==frames(path), (name,'decoded VP9 differs')
                rpc('release')
                assert not rpc('readers',version=1,sessionId=model['sessionId'],generation='1')['readers']
                rows.append(dict(case=name, packets=[len(g) for g in groups], exactIndex=True))
            finally:
                rpc.close()
    assert rows
    return rows


def rejections(args):
    folder = args.corpus/'vp9-one-audio-sample'
    model = json.loads((folder/'model.json').read_text())
    raw = (folder/'source.webm').read_bytes()
    delay = (313*1000000000+24000)//48000
    header = unsigned(0x56aa,delay)
    assert raw.count(header)==1
    oversized = ebml(0x1f43b675,b'\0'*(16*1024*1024+1))
    cases = [('wrong-opus-delay',raw.replace(header,unsigned(0x56aa,delay+1000)),len(raw)),
             ('initial-prefix-over-budget',oversized,len(oversized))]
    for name, data, length in cases:
        with tempfile.TemporaryDirectory(prefix='foxicmp-webm-edge-negative-') as temp:
            root = Path(temp)
            directory = root/'data'
            directory.mkdir()
            model['resources'][0]['length']=str(length)
            value = publish(model,data,directory,length)
            rpc = Rpc([args.runner,'--registry',str(root/'readers')])
            try:
                reply = rpc('open',directory=str(directory),session=value)
                assert reply.get('code')=='unsupported_media', (name,reply)
                assert not rpc('readers',version=1,sessionId=model['sessionId'],generation='1')['readers']
            finally:
                rpc.close()
    return [name for name, _, _ in cases]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare',action='store_true')
    parser.add_argument('--corpus',type=Path,required=True)
    parser.add_argument('--runner')
    parser.add_argument('--controls')
    parser.add_argument('--case',action='append')
    parser.add_argument('--edition', choices=('qt','classic'))
    parser.add_argument('--player')
    parser.add_argument('--reader-runner')
    parser.add_argument('--report',type=Path)
    args = parser.parse_args()
    if args.prepare:
        prepare(args.corpus,args.case)
    else:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        if args.player:
            cases = args.case or ['audio-one-sample','audio-origin','vp9-one-audio-sample','vp9-one-frame']
            player_args = SimpleNamespace(**{**vars(args),'case':cases})
            rows = ordinary(player_args,lambda root, selected:corpus(root,selected,for_ui=True),
                            'WebM Opus', short_cases=('audio-one-sample',))
        elif args.controls:
            cases = args.case or ['audio-origin','vp9-one-audio-sample']
            control_args = SimpleNamespace(**{**vars(args),'case':cases})
            rows = controls(control_args,lambda root, selected:corpus(root,selected,for_ui=True))
        else:
            rows = native(args)
        negatives = rejections(args) if args.runner else []
        args.report.write_text(json.dumps(dict(result='PASS',rows=rows,rejected=negatives),indent=2)+'\n')
