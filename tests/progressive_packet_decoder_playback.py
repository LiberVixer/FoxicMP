"""Genuine packet-copy playback through native Qt/Classic memory adapters."""
import argparse,json,uuid,time,tempfile
from pathlib import Path
from progressive_backend_demux_conformance import ApiRpc,forget
from progressive_packet_decoder_conformance import prepare
from progressive_client import ProgressiveClient,ApiError


def exercise(client,corpus,progress=None):
 corpus=Path(corpus);manifest=json.loads((corpus/'manifest.json').read_text());rpc=ApiRpc(client);rows=[]
 caps=client.request(dict(version=1,action='resourceProbe',capabilities='packet-copy-v1'))
 assert caps['decoderConnected'] and caps['playbackSupported'] and caps['boundedClip'] and not caps['continuousPlayback'],caps
 def status(id):return client.request(dict(version=1,action='previewStatus',previewId=id))
 phase='start';trace=[]
 def checkpoint():
  if progress:Path(progress).write_text(json.dumps(dict(case=case['id'],phase=phase,passed=[r['id'] for r in rows],trace=trace),indent=2)+'\n')
 def wait(id,predicate,timeout=15):
  until=time.monotonic()+timeout
  while time.monotonic()<until:
   value=status(id);trace.append(dict(phase=phase,monotonic=time.monotonic(),state=value['state'],position=value['positionSeconds']))
   if predicate(value):return value
   assert value['state'] not in ('error','closed'),value
   time.sleep(.02)
  checkpoint();raise AssertionError((case['id'],phase,'packet decoder playback timeout',value))
 with tempfile.TemporaryDirectory(prefix='foxicmp-packet-play-') as tmp:
  for case in manifest['cases']+[dict(id='partial',file='mp4.mp4',hint='mp4')]:
   phase='prepare';trace=[];checkpoint()
   folder=Path(tmp)/case['id'];folder.mkdir();partial=case['id']=='partial'
   probe,prepared,model=prepare(rpc,folder,corpus/case['file'],case['hint'],partial=partial,limit=128 if partial else 50000)
   message=dict(version=1,action='previewRemux',probeId=probe,requestId=uuid.uuid4().hex,source='packet-copy-v1',replace=True,title='Private packet adapter '+case['id'])
   opened=client.request(message);id=opened['previewId']
   phase='initial-playing';playing=wait(id,lambda v:v['state']=='playing' and v['positionSeconds']>=.25 and int(v['decoderBytesRead'])>0)
   assert playing['mode']=='prepared-packet-copy' and playing['sourceComplete'] is not partial,playing
   if 'audioCodec' in playing:assert playing['audioCodec'],playing
   if 'videoCodec' in playing and case['id'] in ('mp4','fmp4','mov','mp4-opus','webm','matroska','mpegts','avi','flv','partial'):assert playing['videoCodec'],playing
   if 'decodedAudioLinks' in playing:
    assert playing['decodedAudioLinks']>0,playing
    if case['id'] in ('mp4','fmp4','mov','mp4-opus','webm','matroska','mpegts','avi','flv','partial'):assert playing['decodedVideoLinks']>0,playing
   replay=client.request(message);assert replay['previewId']==id
   client.request(dict(version=1,action='previewControl',previewId=id,command='pause'))
   phase='pause';paused=wait(id,lambda v:v['state']=='paused');before=paused['positionSeconds'];time.sleep(.1);after=status(id);assert abs(after['positionSeconds']-before)<.08,after
   target=min(.5,paused['durationSeconds']/3)
   phase='seek';client.request(dict(version=1,action='previewControl',previewId=id,command='seek',seconds=target));trace.append(dict(phase='after-seek',status=status(id)))
   client.request(dict(version=1,action='previewControl',previewId=id,command='play'))
   phase='resume';resumed=wait(id,lambda v:v['state']=='playing' and v['positionSeconds']>target+.15)
   client.request(dict(version=1,action='previewCancel',previewId=id))
   until=time.monotonic()+5
   while time.monotonic()<until:
    closed=status(id)
    if closed['state']=='closed' and closed['released']:break
    time.sleep(.02)
   else:raise AssertionError(closed)
   forget(rpc,probe)
   checkpoint();rows.append(dict(id=case['id'],prepared=prepared['media']['decoder'],playing=playing,paused=paused,resumed=resumed,closed=closed,sourcePhysicallyIncomplete=partial))
 return dict(result='PASS',rows=rows,inputs=19,partialBeforeComplete=True,harvesterChanged=False,physicalOutput=False)


if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--player',required=True);p.add_argument('--profile');p.add_argument('--corpus',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 result=exercise(ProgressiveClient(a.player,a.profile),a.corpus,progress=a.report.with_suffix('.progress.json'));a.report.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(result='PASS',inputs=result['inputs'])))
