"""Synthetic Matroska/AVC and HEVC conformance against the real player and decoders."""
import argparse
import copy
import json
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

from progressive_backend_demux_conformance import snapshot
from progressive_growing_ts_fixture import publish
from progressive_indexed_mov_test import controls, native, ordinary, probe
from progressive_mux_ts_conformance import Rpc
from progressive_webm_fixtures import element, width
from progressive_webm_remux_preflight import scan, unknown_clusters

ENCODERS = {
    'aac-lc': 'aac', 'opus': 'libopus', 'vorbis': 'libvorbis', 'mp3': 'libmp3lame',
    'flac': 'flac', 'pcm-s16le': 'pcm_s16le', 'ac3': 'ac3', 'eac3': 'eac3',
}
PAIRS = {
    'h264': ('video','aac-lc','he-aac','opus','vorbis','mp3','pcm-s16le','ac3'),
    'hevc': ('video','aac-lc','he-aac','opus','vorbis','flac','eac3'),
}


def run(*cmd):
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y',*map(str,cmd)],check=True,capture_output=True)


def prepare(root, he_aac):
    root.mkdir(parents=True, exist_ok=True)
    for video, audios in PAIRS.items():
        encoded = root/(video+'.mp4')
        codec = 'libx264' if video=='h264' else 'libx265'
        extra = ['-preset','veryfast','-x264-params','open-gop=0'] if video=='h264' else [
            '-preset','ultrafast','-x265-params','pools=1:frame-threads=1:open-gop=0:log-level=error']
        run('-f','lavfi','-i','testsrc2=size=160x96:rate=25:duration=16','-an','-c:v',codec,
            '-pix_fmt','yuv420p','-threads','2','-g','25','-bf','2',*extra,encoded)
        for audio in audios:
            for layout in ('finite','unknown') if audio in ('video','aac-lc','he-aac') else ('finite',):
                folder = root/f'{video}-{audio}-{layout}'
                folder.mkdir(exist_ok=True)
                path = folder/'source.mkv'
                inputs = ['-i',encoded,'-map','0:v','-c:v','copy']
                if audio=='he-aac':
                    inputs = ['-i',encoded,'-i',he_aac,'-map','0:v','-map','1:a','-c','copy']
                elif audio!='video':
                    channels = '1' if audio in ('vorbis','flac','ac3') else '2'
                    inputs = ['-i',encoded,'-f','lavfi','-i','sine=frequency=641:sample_rate=48000:duration=16',
                              '-map','0:v','-c:v','copy','-map','1:a','-c:a',ENCODERS[audio],'-ac',channels]
                live = ['-live','1'] if layout=='unknown' else []
                run(*inputs,'-cluster_time_limit','650',*live,path)
                if live:
                    raw=path.read_bytes()
                    path.write_bytes(unknown_clusters(raw,scan(raw)))
                reference=probe(path)
                duration=max(Fraction(int(p['pts'])+int(p.get('duration',0)),1000) for p in reference['packets'])
                if audio=='he-aac':
                    assert reference['streams'][1]['profile']=='HE-AAC'
                model=snapshot(folder/'manifest.tmp',path.read_bytes(),complete=False,prefix=0)
                (folder/'manifest.tmp').unlink()
                model['resources'][0].update(id='mkv',name='source.part')
                model['timeline']['duration']=str(int(duration*10000000))
                model['tracks']=[]
                for kind,hint in [('video',video),('audio',audio)][:1 if audio=='video' else 2]:
                    model['tracks'].append(dict(id=kind,kind=kind,required=True,codecHint=hint,containerHint='matroska',
                        state='downloading',source=dict(resourceId='mkv'),initializationReady=True))
                (folder/'model.json').write_text(json.dumps(model))
                (folder/'reference.json').write_text(json.dumps(reference))


def corpus(root, cases):
    for folder in sorted(root.iterdir()):
        if not (folder/'model.json').is_file() or cases and folder.name not in cases:
            continue
        path = folder/'source.mkv'
        model = json.loads((folder/'model.json').read_text())
        reference = json.loads((folder/'reference.json').read_text())
        groups = [[p for p in reference['packets'] if p['codec_type']==t['kind']] for t in model['tracks']]
        scales = [Fraction(s['time_base']) for s in reference['streams']]
        yield folder.name,path,path.read_bytes(),model,groups,scales,publish


def rejection_cases(args):
    _,_,raw,model,_,_,_ = next(corpus(args.corpus,['h264-aac-lc-finite']))
    checked=[]
    for label,data,edit in (
        ('wrong-doctype',raw.replace(b'matroska',b'wrongdoc',1),None),
        ('wrong-aac-header',raw.replace(b'A_AAC',b'A_BAD',1),None),
        ('truncated-cluster',raw[:scan(raw)['clusters'][-1]['end']-9],None),
        ('wrong-video-hint',raw,lambda m:m['tracks'][0].update(codecHint='hevc')),
        ('wrong-audio-hint',raw,lambda m:m['tracks'][1].update(codecHint='he-aac')),
        ('unsupported-pair',raw,lambda m:m['tracks'][1].update(codecHint='flac')),
        ('oversized-resource',raw,lambda m:m['resources'][0].update(length=str(256*1024*1024+1))),
    ):
        with tempfile.TemporaryDirectory(prefix='foxicmp-matroska-reject-') as tmp:
            root=Path(tmp)
            value=copy.deepcopy(model)
            value['resources'][0]['length']=str(len(data))
            value=publish(value,data,root,len(data),complete=label!='oversized-resource')
            if edit:edit(value)
            rpc=Rpc([args.runner,'--registry',str(root/'readers')])
            try:
                answer=rpc('open',directory=str(root),session=value)
                assert answer.get('code')=='unsupported_media',(label,answer)
                assert not rpc('readers',version=1,sessionId=model['sessionId'],generation='1')['readers']
                checked.append(label)
            finally:
                rpc.close()
    return checked


def unknown_boundary(args):
    _,_,raw,model,_,_,_ = next(corpus(args.corpus,['hevc-aac-lc-unknown']))
    clusters=scan(raw)['clusters']
    with tempfile.TemporaryDirectory(prefix='foxicmp-matroska-boundary-') as tmp:
        root=Path(tmp)
        rpc=Rpc([args.runner,'--registry',str(root/'readers')])
        try:
            # A physically complete cluster must remain hidden until the
            # header of the following cluster belongs to the verified prefix.
            boundary=clusters[9]['offset']
            value=publish(model,raw,root,boundary)
            assert rpc('open',directory=str(root),session=value)['ok']
            before=rpc('layout')['tracks']
            next_value=publish(model,raw,root,clusters[10]['offset'],previous=value)
            assert rpc('layout')['tracks']==before
            for track,row in enumerate(before):
                assert rpc('read',decoder=True,track=track,offset=row['available'],length='1')['bytesRead']==-1
            assert rpc('publish',session=next_value)['ok']
            after=rpc('layout')['tracks']
            assert all(int(b['available'])>int(a['available']) for a,b in zip(before,after))
            assert rpc('release')['ok']
        finally:
            rpc.close()
    return 'physically-present-unconfirmed-cluster'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus',type=Path,required=True)
    parser.add_argument('--prepare',action='store_true')
    parser.add_argument('--he-aac',type=Path)
    parser.add_argument('--case',action='append')
    parser.add_argument('--runner')
    parser.add_argument('--controls')
    parser.add_argument('--edition',choices=('qt','classic'))
    parser.add_argument('--player')
    parser.add_argument('--reader-runner')
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    if args.prepare:
        prepare(args.corpus,args.he_aac)
        return
    args.report.parent.mkdir(parents=True,exist_ok=True)
    rejected=[]
    boundaries=[]
    if args.player:
        rows=ordinary(args,corpus,'Matroska')
    elif args.controls:
        rows=controls(args,corpus)
    else:
        rows=native(args,corpus)
        if not args.case:
            rejected=rejection_cases(args)
            boundaries.append(unknown_boundary(args))
    args.report.write_text(json.dumps(dict(result='PASS',rows=rows,rejected=rejected,boundaries=boundaries),indent=2)+'\n')


if __name__=='__main__':
    main()
