"""Separate verified A/V resources through the three ordinary players."""
import argparse
import copy
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import tempfile
import uuid

from progressive_growing_ts_fixture import protect_snapshot
from progressive_client import ApiError
from progressive_indexed_mov_test import probe
from progressive_player_crash_recovery import Peer, wait
from progressive_v2 import V2PreviewSession
from progressive_mux_ts_conformance import Rpc
from progressive_ts_extended_test import ffmpeg, media_packets, to_decoder, decoded

PROFILES = {
    'fmp4-h264-aac': ('fmp4','h264','aac-lc','progressive'),
    'fmp4-hevc-aac': ('fmp4','hevc','aac-lc','progressive-hevc8'),
    'webm-vp9-opus': ('webm','vp9','opus','progressive-webm-vp9-8'),
    'webm-av1-opus': ('webm','av1','opus','progressive-webm-av1-8'),
    'ts-h264-aac': ('mpegts-growing','h264','aac-lc',None),
}
PREMATURE_EOF='ts-h264-aac-short-audio'
PROFILES[PREMATURE_EOF]=PROFILES['ts-h264-aac']


def prepare(root, media, ts):
    for case,(hint,video,audio,base) in PROFILES.items():
        folder=root/case
        folder.mkdir(parents=True,exist_ok=True)
        inputs=[folder/f'track-{i}.part' for i in range(2)]
        if base:
            extension=('.mp4','.m4a') if hint=='fmp4' else ('.webm','.webm')
            for i,kind in enumerate(('video','audio')):
                inputs[i].write_bytes((media/base/(kind+extension[i])).read_bytes())
        else:
            for i,kind in enumerate(('v','a')):
                limit=['-t','15'] if case==PREMATURE_EOF and kind=='a' else []
                ffmpeg('-copyts','-i',ts,'-map',f'0:{kind}:0','-c','copy','-mpegts_copyts','1',
                       *limit,'-muxdelay','0.3','-f','mpegts',inputs[i])
        packets=[probe(p) for p in inputs]
        origin=0
        if not base:
            origin=min(int(x['pts']) for p in packets for x in p['packets'])*10000000//90000
        def endpoint(p):
            scale=Fraction(p['streams'][0]['time_base'])
            return max(Fraction(int(x['pts'])+int(x.get('duration',0)))*scale for x in p['packets'])
        # Round up for the encoded AAC final frame and container tick.
        duration=int(max(endpoint(p) for p in packets)*10000000)-origin+112
        if hint=='webm':
            duration=max(duration,200000000)
        model=dict(schemaVersion=2,sessionId=uuid.uuid4().hex,generation='1',revision='1',
            writer=dict(instanceId=uuid.uuid4().hex,state='downloading'),
            timeline=dict(timebase=dict(numerator=1,denominator=10000000),live=False,
                          duration=str(duration),timestampOffset=str(origin)),
            resources=[dict(id=f'input-{i}',name=p.name,length=str(p.stat().st_size),ranges=[],state='downloading')
                       for i,p in enumerate(inputs)],
            tracks=[dict(id=kind,kind=kind,required=True,codecHint=codec,containerHint=hint,
                         state='downloading',initializationReady=True,source=dict(resourceId=f'input-{i}'))
                    for i,(kind,codec) in enumerate(zip(('video','audio'),(video,audio)))])
        (folder/'model.json').write_text(json.dumps(model))
        (folder/'packets.json').write_text(json.dumps(packets))


def fixtures(root,cases):
    for case in sorted(PROFILES):
        if cases and case not in cases:
            continue
        folder=root/case
        files=[folder/f'track-{i}.part' for i in range(2)]
        data=[p.read_bytes() for p in files]
        packets=json.loads((folder/'packets.json').read_text())
        model=json.loads((folder/'model.json').read_text())
        yield case,files,data,packets,model


def cutoff(packets,seconds,origin):
    scale=Fraction(packets['streams'][0]['time_base'])
    first=0
    for packet in packets['packets']:
        first=int(packet.get('pos',first))
        if int(packet['pts'])*scale-Fraction(origin,10000000)>=seconds:
            return first
    raise AssertionError('fixture shorter than expected')


def snapshots(model,data,directory):
    previous=None
    def publish(prefixes,complete=(False,False),failed=None):
        nonlocal previous
        value=copy.deepcopy(model)
        if previous:
            value['revision']=str(int(previous['revision'])+1)
        for i,(r,prefix) in enumerate(zip(value['resources'],prefixes,strict=True)):
            path=directory/r['name']
            old=previous and previous['resources'][i]['ranges']
            old=int(old[0]['length']) if old else 0
            assert old<=prefix<=len(data[i])
            with path.open('ab') as f:
                assert f.tell()==old
                f.write(data[i][old:prefix])
            r['ranges']=[dict(offset='0',length=str(prefix))] if prefix else []
            state='failed' if failed==i else 'complete' if complete[i] else 'downloading'
            r['state']=value['tracks'][i]['state']=state
        if all(complete):
            value['writer']['state']='complete'
        value=protect_snapshot(value,directory,previous=previous)
        previous=value
        return value
    return publish


def native(args):
    rows=[]
    for case,files,data,packets,model in fixtures(args.corpus,args.case):
        with tempfile.TemporaryDirectory(prefix='foxicmp-separate-index-') as tmp:
            root=Path(tmp)
            add=snapshots(model,data,root)
            origin=int(model['timeline']['timestampOffset'])
            sizes=tuple(map(len,data))
            prefix=[cutoff(p,t,origin) for p,t in zip(packets,(8,5))]
            initial=add(prefix)
            rpc=Rpc([args.runner,'--registry',str(root/'readers')])
            try:
                assert rpc('open',directory=str(root),session=initial)['ok'],case
                def read(track,offset,n):
                    return rpc('read',track=track,decoder=True,offset=str(offset),length=str(n))
                virtual=[int(t['available']) for t in rpc('layout')['tracks']]
                assert all(read(k,virtual[k],1)['bytesRead']==-1 for k in range(2))
                partial=add((sizes[0],prefix[1]),(True,False))
                assert rpc('publish',session=partial)['ok'],case
                virtual=[int(t['available']) for t in rpc('layout')['tracks']]
                assert read(0,virtual[0],1)['bytesRead']==0 and read(1,virtual[1],1)['bytesRead']==-1,case
                final=add(sizes,(True,True))
                assert rpc('publish',session=final)['ok'],case
                if case.startswith('ts-'):
                    status=rpc('status')
                    assert status['physicalResources']==2 and status['muxed'] is False,status
                for k in range(2):
                    n=int(rpc('layout')['tracks'][k]['available'])
                    payload=b''.join(bytes.fromhex(read(k,at,min(n-at,65536))['hex']) for at in range(0,n,65536))
                    if case.startswith('ts-'):
                        p=root/f'decoder-{k}.mp4'
                        p.write_bytes(payload)
                        expected=media_packets(files[k],'0')
                        actual=media_packets(p,'0')
                        codec=model['tracks'][k]['codecHint']
                        assert actual==[to_decoder(x,k,codec) for x in expected],case
                        assert decoded(p,k,False)==decoded(files[k],k,False),case
                        reference=probe(p)
                        scale=Fraction(reference['streams'][0]['time_base'])
                        for a,b in zip(reference['packets'],packets[k]['packets'],strict=True):
                            for field in ('pts','dts'):
                                diff=abs(int(Fraction(int(a[field]))*scale*10000000)-(int(b[field])*10000000//90000-origin))
                                assert diff<=224,(k,field,diff)
                    else:
                        assert payload==data[k],case
                    assert read(k,n,1)['bytesRead']==0,case
                rpc('release')
                assert not rpc('readers',version=1,sessionId=model['sessionId'],generation='1')['readers']
                rows.append(dict(case=case,independentEof=True,confirmedPrefix=True,payloadEqual=True))
            finally:
                rpc.close()
    return rows


def reject(args):
    _,_,data,_,model=next(fixtures(args.corpus,['ts-h264-aac']))
    checked=[]
    for fault in ('resource-alias','unrelated-clock','multiprogram-or-wrong-track','oversized-resource'):
        with tempfile.TemporaryDirectory(prefix='foxicmp-separate-reject-') as tmp:
            root=Path(tmp)
            current=copy.deepcopy(model)
            actual=data
            if fault=='resource-alias':
                current['tracks'][1]['source']=copy.deepcopy(current['tracks'][0]['source'])
            elif fault=='unrelated-clock':
                current['timeline']['timestampOffset']=str(int(current['timeline']['timestampOffset'])-5000000)
            elif fault=='multiprogram-or-wrong-track':
                actual=(data[0],data[0])
                current['resources'][1]['length']=str(len(actual[1]))
            else:
                current['resources'][1]['length']=str(256*1024*1024+1)
            value=snapshots(current,actual,root)(tuple(map(len,actual)))
            rpc=Rpc([args.runner,'--registry',str(root/'readers')])
            try:
                answer=rpc('open',directory=str(root),session=value)
                expected='unsupported-ts' if fault=='multiprogram-or-wrong-track' else 'unsupported_media'
                assert not answer['ok'] and answer['code']==expected,(fault,answer)
                assert not rpc('readers',version=1,sessionId=model['sessionId'],generation='1')['readers']
                checked.append(dict(case=fault,error=answer['error']))
            finally:
                rpc.close()
    return checked


def ordinary(args):
    rows=[]
    registration=None
    if args.edition=='classic':
        from windows.progressive_family_test import post_command, registration_snapshot
        registration=registration_snapshot()
    with tempfile.TemporaryDirectory(prefix='foxicmp-separate-player-') as tmp:
        root=Path(tmp)
        peer=Peer(args.edition,args.player,Path(args.player).parent if args.edition=='classic' else root/'profile',
                  root,args.reader_runner)
        try:
            peer.launch()
            for case,_,data,packets,model in fixtures(args.corpus,args.case):
                folder=root/case
                folder.mkdir()
                add=snapshots(model,data,folder)
                origin=int(model['timeline']['timestampOffset'])
                sizes=tuple(map(len,data))
                first=(cutoff(packets[0],13,origin),cutoff(packets[1],5,origin))
                second=(sizes[0],cutoff(packets[1],12,origin))
                preview=V2PreviewSession(peer.client,str(folder),title=f'Private separate-input playback {case}')
                def status():
                    value=preview.heartbeat()
                    (args.report.parent/'last-status.json').write_text(json.dumps(value,indent=2))
                    return value
                try:
                    preview.publish(add(first))
                    stalled=wait(lambda:(s if (s:=status())['state']=='buffering' else None),case+' unequal inputs')
                    assert 0<stalled['availableSeconds']<8 and not stalled['complete'],stalled
                    early_audio=case==PREMATURE_EOF
                    if early_audio:
                        second=(cutoff(packets[0],18,origin),sizes[1])
                        preview.publish(add(second,(False,True)))
                    else:
                        preview.publish(add(second,(True,False)))
                    def playing():
                        state=status()
                        assert state['state'] not in ('error','cancelled'),state
                        return state if state['state']=='playing' and state.get('positionSeconds',0)>=6 else None
                    viewed=wait(playing,case+' before audio complete',24)
                    assert not viewed['complete'] and len(viewed['mediaTracks'])==2
                    assert all(int(track['decoderIoBytes'])>0 for track in viewed['mediaTracks']),viewed
                    if args.edition=='classic':
                        post_command(peer.process.pid,888)
                        paused=wait(lambda:(s if (s:=status())['state']=='paused' else None),case+' pause',5)
                        # Jump backwards five seconds from the real clock.
                        post_command(peer.process.pid,901)
                        wait(lambda:(s if (s:=status())['state']=='paused' and s['positionSeconds']<paused['positionSeconds']-.5 else None),
                             case+' backwards seek',5)
                        post_command(peer.process.pid,887)
                        wait(lambda:status()['state']=='playing',case+' resume',5)
                    if early_audio:
                        expected=float(max(Fraction(int(x['pts'])+int(x['duration'])) for x in packets[1]['packets'])
                                       *Fraction(packets[1]['streams'][0]['time_base']))-origin/10000000
                        wait(lambda:(s if (s:=status()).get('positionSeconds',0)>expected+.3 else None),
                             case+' playback past completed shorter audio',24)
                    preview.publish(add(sizes,(True,True)))
                    wait(lambda:status()['state']=='finished',case+' natural EOF',32)
                    assert all((folder/f'track-{i}.part').read_bytes()==data[i] for i in range(2))
                    rows.append(dict(case=case,bufferedAtSeconds=stalled['availableSeconds'],
                                     beforeCompleteSeconds=viewed['positionSeconds'],independentEof=True,naturalEof=True))
                finally:
                    assert preview.close(timeout=3)['released']
                # A failure on the second file must terminate its required A/V
                # session even when the primary video resource is still valid.
                failed_model=copy.deepcopy(model)
                failed_model['sessionId']=uuid.uuid4().hex
                failed=root/(case+'-failure')
                failed.mkdir()
                update=snapshots(failed_model,data,failed)
                preview=V2PreviewSession(peer.client,str(failed),title='Private required input failure')
                try:
                    ready=(first[0],cutoff(packets[1],12,origin))
                    preview.publish(update(ready))
                    wait(lambda:playing(),case+' started before input failure',15)
                    try:
                        response=preview.publish(update(ready,failed=1))
                    except ApiError as exc:
                        response=exc.reply
                    assert not response.get('ok',True),(case,response)
                    def terminal():
                        state=preview.status()
                        assert state.get('state')!='finished',state
                        return state if state.get('state')=='error' else None
                    wait(terminal,case+' reports required input failure',5)
                    rows[-1]['requiredInputFailure']=True
                finally:
                    assert preview.close(timeout=3)['released']
        finally:
            if peer.process and peer.process.poll() is None:
                peer.kill('cleanup-owned-idle-process')
            peer.cleanup()
            for log in root.glob('launch-*.log'):
                (args.report.parent/log.name).write_bytes(log.read_bytes())
            if registration is not None:
                assert registration_snapshot()==registration
    return rows


def controls(args):
    rows=[]
    for case,_,data,packets,model in fixtures(args.corpus,args.case):
        if case==PREMATURE_EOF:
            continue
        with tempfile.TemporaryDirectory(prefix='foxicmp-separate-controls-') as temporary:
            root=Path(temporary)
            add=snapshots(model,data,root)
            origin=int(model['timeline']['timestampOffset'])
            sizes=tuple(map(len,data))
            cuts=tuple(cutoff(p,12,origin) for p in packets)
            stages=(add(cuts),add((sizes[0],cuts[1]),(True,False)),add(sizes,(True,True)))
            inputs=[]
            for i,value in enumerate(stages):
                value['sessionDirectory']=str(root)
                path=root/f'{i}.json'
                path.write_text(json.dumps(value))
                inputs.append(str(path))
            result=subprocess.run([args.controls,*inputs,str(root/'profile')],capture_output=True,text=True,timeout=55)
            assert result.returncode==0,(case,result.returncode,result.stderr)
            rows.append(dict(case=case,exitCode=result.returncode,**json.loads(result.stdout)))
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--corpus',required=True,type=Path)
    p.add_argument('--media',type=Path)
    p.add_argument('--ts',type=Path)
    p.add_argument('--runner')
    p.add_argument('--player')
    p.add_argument('--controls')
    p.add_argument('--reader-runner')
    p.add_argument('--edition',choices=('qt','classic'))
    p.add_argument('--case',action='append')
    p.add_argument('--report',type=Path)
    args=p.parse_args()
    if args.media:
        prepare(args.corpus,args.media,args.ts)
        return
    args.report.parent.mkdir(parents=True,exist_ok=True)
    rows=ordinary(args) if args.player else controls(args) if args.controls else native(args)
    assert rows
    rejected=reject(args) if args.runner and not args.case else []
    args.report.write_text(json.dumps(dict(result='PASS',rows=rows,rejected=rejected),indent=2)+'\n')


if __name__=='__main__':
    main()
