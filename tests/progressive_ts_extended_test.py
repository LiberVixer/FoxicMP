"""Growing MPEG-TS profiles through the real player and its virtual fMP4."""
import argparse
import copy
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

from progressive_growing_ts_fixture import publish
from progressive_indexed_mov_test import controls, ordinary, probe
from progressive_mux_ts_conformance import Rpc

PROFILES = {
    'hevc-video': ('hevc', None), 'hevc-aac-lc': ('hevc', 'aac-lc'),
    'hevc-aac-lc-main10': ('hevc', 'aac-lc'),
    'hevc-ac3': ('hevc', 'ac3'), 'hevc-eac3': ('hevc', 'eac3'),
    'h264-he-aac': ('h264', 'he-aac'), 'h264-ac3': ('h264', 'ac3'),
    'h264-eac3': ('h264', 'eac3'), 'mpeg2-video': ('mpeg2', None),
    'mpeg2-aac-lc': ('mpeg2', 'aac-lc'),
}


def ffmpeg(*args):
    result = subprocess.run(['ffmpeg','-nostdin','-v','error','-y',*map(str,args)],capture_output=True)
    assert result.returncode==0,result.stderr.decode(errors='replace')


def prepare(target, he_aac):
    target.mkdir(parents=True,exist_ok=True)
    for name,(video,audio) in PROFILES.items():
        folder=target/name
        folder.mkdir(exist_ok=True)
        path=folder/'source.ts'
        main10=name.endswith('main10')
        rate='30000/1001' if main10 else '25'
        configuration=['-f','lavfi','-i', f'testsrc2=size=160x96:rate={rate}:duration=16']
        if audio=='he-aac':
            configuration+=['-i',str(he_aac)]
        elif audio:
            configuration+=['-f','lavfi','-i','sine=frequency=637:sample_rate=48000:duration=16']
        configuration+=['-map','0:v']+(['-map','1:a'] if audio else [])
        configuration+=['-pix_fmt','yuv420p10le' if main10 else 'yuv420p','-threads','2','-g','25','-bf','2']
        if video=='h264':
            configuration+=['-c:v','libx264','-preset','veryfast','-profile:v','main','-x264-params',
                'force-cfr=1:repeat-headers=1:keyint=25:min-keyint=25:scenecut=0:open-gop=0:bframes=2']
        elif video=='hevc':
            configuration+=['-c:v','libx265','-preset','ultrafast','-x265-params',
                'pools=1:frame-threads=1:open-gop=0:repeat-headers=1:keyint=25:scenecut=0:log-level=error']
        else:
            configuration+=['-c:v','mpeg2video','-flags','+cgop','-sc_threshold','1000000000']
        if audio=='he-aac':
            configuration+=['-c:a','copy']
        elif audio:
            configuration+=['-c:a',{'aac-lc':'aac','ac3':'ac3','eac3':'eac3'}[audio],'-ac','2','-b:a','128k']
        if name in ('hevc-ac3','h264-eac3'):
            configuration+=['-mpegts_flags','+system_b']
        ffmpeg(*configuration,'-muxdelay','0.3','-f','mpegts',path)
        reference=probe(path)
        groups=[[p for p in reference['packets'] if p['codec_type']==k] for k in ('video','audio')][:2 if audio else 1]
        assert all(groups)
        if audio=='he-aac':
            assert next(s for s in reference['streams'] if s['codec_type']=='audio')['profile']=='HE-AAC'
        origin=min(int(p['pts']) for g in groups for p in g)
        end=max(int(p['pts'])+int(p['duration']) for g in groups for p in g)
        ticks=lambda value:value*10000000//90000
        model=dict(schemaVersion=2,sessionId=uuid.uuid4().hex,generation='1',revision='1',
            writer=dict(instanceId=uuid.uuid4().hex,state='downloading'),
            timeline=dict(timebase=dict(numerator=1,denominator=10000000),live=False,
                duration=str(ticks(end)-ticks(origin)),timestampOffset=str(ticks(origin))),
            resources=[dict(id='ts',name='source.part',length=str(path.stat().st_size),ranges=[],state='downloading')],
            tracks=[dict(id=kind,kind=kind,required=True,codecHint=hint,containerHint='mpegts-growing',
                state='downloading',initializationReady=True,source=dict(resourceId='ts'))
                for kind,hint in [('video',video),('audio',audio)][:2 if audio else 1]])
        (folder/'model.json').write_text(json.dumps(model))
        (folder/'reference.json').write_text(json.dumps({'groups':groups}))


def corpus(root,cases):
    for name in sorted(PROFILES):
        if cases and name not in cases:
            continue
        folder=root/name
        source=folder/'source.ts'
        model=json.loads((folder/'model.json').read_text())
        groups=json.loads((folder/'reference.json').read_text())['groups']
        origin=int(model['timeline']['timestampOffset'])*90000//10000000
        for packets in groups:
            position=0
            for packet in packets:
                position=int(packet.get('pos',position))
                packet['pos']=position
                packet['sourcePts']=packet['pts']
                packet['pts']=str(int(packet['pts'])-origin)
        yield name,source,source.read_bytes(),model,groups,[Fraction(1,90000)]*len(groups),publish


def media_packets(path, track):
    output=subprocess.check_output(['ffprobe','-v','error','-select_streams',track,
        '-show_packets','-show_data','-of','json',str(path)])
    return [bytes.fromhex(''.join(line.split(': ',1)[1].split('  ',1)[0].replace(' ','')
            for line in p['data'].splitlines() if ':' in line)) for p in json.loads(output)['packets']]


def annexb(data):
    return [part.rstrip(b'\x00') for part in re.split(br'\x00\x00(?:\x00)?\x01',data)[1:]]


def to_decoder(payload,kind,codec):
    if kind:
        return payload[7:] if codec in ('aac-lc','he-aac') else payload
    if codec=='mpeg2':
        return payload
    return b''.join(len(nal).to_bytes(4,'big')+nal for nal in annexb(payload))


def decoded(path,kind,main10):
    options=['-vn','-c:a','pcm_s16le'] if kind else ['-an','-pix_fmt','yuv420p10le' if main10 else 'yuv420p',
        '-fps_mode','passthrough','-c:v','rawvideo','-threads','1']
    return subprocess.check_output(['ffmpeg','-v','error','-i',str(path),*options,'-f','hash','-hash','sha256','-'])


def native(args):
    reports=[]
    for name,source,raw,model,groups,_,_ in corpus(args.corpus,args.case):
        with tempfile.TemporaryDirectory(prefix='foxicmp-ts-codecs-') as tmp:
            root=Path(tmp)
            rpc=Rpc([args.runner,'--registry',str(root/'readers')])
            readers=lambda:rpc('readers',version=1,sessionId=model['sessionId'],generation='1')['readers']
            try:
                # Deliberately end inside a 188-byte TS packet and inside a
                # video PES. The next time slice must extend the same view.
                cut=int(next(p['pos'] for p in groups[0] if int(p['pts'])>=5*90000))+97
                assert cut%188==97
                value=publish(model,raw,root,cut)
                answer=rpc('open',directory=str(root),session=value)
                assert answer['ok'],(name,answer)
                assert len(readers())==1
                def dump(k):
                    size=int(rpc('layout')['tracks'][k]['available'])
                    return b''.join(bytes.fromhex(rpc('read',track=k,decoder=True,offset=str(at),
                        length=str(min(65536,size-at)))['hex']) for at in range(0,size,65536))
                initial=[dump(k) for k in range(len(groups))]
                for k,part in enumerate(initial):
                    assert rpc('read',track=k,decoder=True,offset=str(len(part)),length='1')['bytesRead']==-1
                value=publish(model,raw,root,len(raw),previous=value)
                response=rpc('publish',session=value)
                assert response['ok'],(name,response)
                assert all(rpc('read',track=k,decoder=True,offset=track['available'],length='1')['bytesRead']==-1
                           for k,track in enumerate(rpc('layout')['tracks']))
                value=publish(model,raw,root,len(raw),previous=value,complete=True)
                response=rpc('publish',session=value)
                assert response['ok'],(name,response)
                clocks=[]
                index=rpc('index')['tracks']
                for k,group in enumerate(groups):
                    output=root/f'decoder-{k}.mp4'
                    contents=dump(k)
                    assert contents.startswith(initial[k])
                    output.write_bytes(contents)
                    expected_codec=PROFILES[name][k]
                    assert index[k]['samples']==len(group),(name,k,index[k],len(group))
                    expected=media_packets(source,'a:0' if k else 'v:0')
                    found=media_packets(output,'0')
                    assert len(expected)==len(found)==len(group)
                    for i,(a,b) in enumerate(zip(expected,found,strict=True)):
                        assert to_decoder(a,k,expected_codec)==b,(name,k,i,len(a),len(b))
                    reference=probe(output)
                    scale=Fraction(reference['streams'][0]['time_base'])
                    offset=int(model['timeline']['timestampOffset'])
                    delta=0
                    for a,b in zip(reference['packets'],group,strict=True):
                        for field in ('pts','dts'):
                            n=int(b['sourcePts'] if field=='pts' else b['dts'])
                            error=abs(int(int(a[field])*scale*10000000)-(n*10000000//90000-offset))
                            delta=max(delta,error)
                            assert error<=224,(name,k,field,a,b,error)
                    clocks.append(delta)
                    main10=name.endswith('main10')
                    assert decoded(source,k,main10)==decoded(output,k,main10),(name,k,'decoded reference mismatch')
                    assert rpc('read',track=k,decoder=True,offset=str(len(contents)),length='1')['bytesRead']==0
                rpc('release')
                assert not readers() and (root/'source.part').read_bytes()==raw
                reports.append(dict(case=name,samples=[len(g) for g in groups],
                    maxDelta100ns=clocks,decodedEqual=True,payloadEqual=True,partialTsPacket=True))
            finally:
                rpc.close()
    return reports


def reject(args):
    _,_,raw,model,_,_,_=next(corpus(args.corpus,['hevc-aac-lc']))
    faults=[
        ('wrong-video-hint',raw,lambda m:m['tracks'][0].update(codecHint='h264')),
        ('wrong-audio-hint',raw,lambda m:m['tracks'][1].update(codecHint='ac3')),
        ('unsupported-pair',raw,lambda m:m['tracks'][1].update(codecHint='vorbis')),
        ('omitted-required-audio',raw,lambda m:m['tracks'].pop()),
        ('partial-final-packet',raw[:-57],None),
        ('invalid-sync-byte',b'\x00'+raw[1:],None),
    ]
    checked=[]
    for case,data,edit in faults:
        with tempfile.TemporaryDirectory(prefix='foxicmp-ts-codecs-reject-') as tmp:
            root=Path(tmp)
            candidate=copy.deepcopy(model)
            candidate['resources'][0]['length']=str(len(data))
            value=publish(candidate,data,root,len(data),complete=True)
            if edit:
                edit(value)
            rpc=Rpc([args.runner,'--registry',str(root/'readers')])
            try:
                response=rpc('open',directory=str(root),session=value)
                assert not response['ok'] and response['code'] in ('unsupported_media','unsupported-ts','ts-truncated'),(case,response)
                assert not rpc('readers',version=1,sessionId=model['sessionId'],generation='1')['readers']
                checked.append(dict(case=case,code=response['code']))
            finally:
                rpc.close()
    return checked


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--corpus',required=True,type=Path)
    p.add_argument('--prepare',type=Path,help='Local HE-AAC M4A fixture')
    p.add_argument('--runner')
    p.add_argument('--player')
    p.add_argument('--reader-runner')
    p.add_argument('--controls')
    p.add_argument('--edition',choices=('qt','classic'))
    p.add_argument('--case',action='append')
    p.add_argument('--report',type=Path)
    args=p.parse_args()
    if args.prepare:
        prepare(args.corpus,args.prepare)
        return
    args.report.parent.mkdir(parents=True,exist_ok=True)
    rejected=[]
    if args.player:
        rows=ordinary(args,corpus,'MPEG-TS')
    elif args.controls:
        rows=controls(args,corpus)
    else:
        rows=native(args)
        if not args.case:
            rejected=reject(args)
    assert rows
    args.report.write_text(json.dumps(dict(result='PASS',rows=rows,rejected=rejected),indent=2)+'\n')


if __name__=='__main__':
    main()
