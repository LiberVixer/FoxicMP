"""Copy packet adapters: decoded frame/PCM reference, no physical-output claim."""
import argparse,hashlib,json,subprocess,tempfile,uuid,time
from pathlib import Path
from progressive_backend_demux_conformance import snapshot,wait,forget,ApiRpc
from progressive_mux_ts_conformance import Rpc

def sha(data):return hashlib.sha256(data).hexdigest()
def prepare(rpc,folder,source,hint,*,partial=False,limit=50000):
 raw=source.read_bytes();value=snapshot(folder/'input.part',raw,complete=not partial,prefix=len(raw)*3//4 if partial else None)
 answer=rpc('resourceProbe',version=1,session=value,sessionDirectory=str(folder),reads=[],media=dict(resourceId='clip',formatHint=hint,demux='packet-demux-v1',decoderAdapter='packet-copy-v1',packetLimit=limit))
 assert answer['ok'],answer
 result=wait(rpc,answer['probeId']);assert result['state']=='finished' and result['allReadable'] and result['media']['decoder']['transcoded'] is False,result
 return answer['probeId'],result,value

def decoded(path,kind):
 args=['ffmpeg','-v','error','-i',str(path)]
 if kind=='audio':args+=['-map','0:a:0','-c:a','pcm_s32le','-f','s32le','-']
 else:args+=['-map','0:v:0','-fps_mode','passthrough','-f','framemd5','-']
 p=subprocess.run(args,capture_output=True,timeout=45);assert p.returncode==0,p.stderr
 return p.stdout if kind=='audio' else [line.split(',')[-1].strip() for line in p.stdout.decode().splitlines() if not line.startswith('#')]

def native(corpus,runner,report_dir):
 corpus=Path(corpus);report_dir=Path(report_dir);report_dir.mkdir(parents=True,exist_ok=True)
 manifest=json.loads((corpus/'manifest.json').read_text());rows=[]
 with tempfile.TemporaryDirectory(prefix='foxicmp-packet-decode-') as tmp:
  rpc=Rpc([str(Path(runner).resolve()),'--registry',str(Path(tmp)/'receipts')])
  try:
   for case in manifest['cases']:
    folder=Path(tmp)/case['id'];folder.mkdir();original=corpus/case['file'];raw=original.read_bytes();assert sha(raw)==case['sha256']
    id,result,value=prepare(rpc,folder,original,case['hint']);adapter=result['media']['decoder'];out=report_dir/(case['id']+'.'+adapter['container'])
    assert rpc('dumpDecoder',probeId=id,path=str(out))['retained'];assert sha(out.read_bytes())==adapter['sha256'];forget(rpc,id)
    a,b=decoded(original,'audio'),decoded(out,'audio');assert a==b,(case['id'],len(a),len(b))
    oracle=json.loads((corpus/(case['id']+'.oracle.json')).read_text());video=any(s['codec_type']=='video' for s in oracle['streams'])
    row=dict(id=case['id'],decoder=adapter,sourceSha256=sha(raw),pcmBytes=len(a),pcmSha256=sha(a),pcmExact=True)
    if video:
     a,b=decoded(original,'video'),decoded(out,'video');assert a==b,(case['id'],'decoded video mismatch',len(a),len(b));row.update(videoFrames=len(a),videoFramesExact=True)
    assert (folder/'input.part').read_bytes()==raw;rows.append(row)
  finally:rpc.close()
 return dict(result='PASS',rows=rows,inputs=len(rows),nativeExitCode=0,physicalOutput=False,harvesterChanged=False)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--corpus',type=Path,required=True);p.add_argument('--runner',required=True);p.add_argument('--report-directory',type=Path,required=True);a=p.parse_args()
 result=native(a.corpus,a.runner,a.report_directory);(a.report_directory/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(result='PASS',inputs=len(result['rows']))))
