"""Completion published with the last data reply must be explicitly synchronized."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import threading
import tempfile
import traceback


def attempt(worker, source, fault=None):
    raw = source.read_bytes()
    child = subprocess.Popen([str(worker)], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
    events, results, errors = [], [], []
    output = bytearray()
    def send(value):
        child.stdin.write(json.dumps(value)+'\n');child.stdin.flush()
    def dialog():
        complete = False
        try:
            send(dict(mode='continuous-webm-vp9-video-v1',formatHint='webm',
                      length=str(len(raw)),complete=False,videoSamples='600'))
            while True:
                line = child.stdout.readline(140001)
                if not line:break
                message = json.loads(line)
                if 'result' in message:
                    results.append(message['result']);break
                if message['io']=='read':
                    offset, count = int(message['offset']),message['length']
                    assert 0<=offset<=len(raw) and 0<count<=65536
                    if fault=='early-eof':send(dict(code='eof'))
                    elif offset<len(raw):
                        end=min(len(raw),offset+count)
                        # Writer flips complete while replying to the final data
                        # request, so the worker has not seen a resume(true).
                        complete = complete or end==len(raw)
                        send(dict(code='data',hex=raw[offset:end].hex()))
                    elif complete:send(dict(code='eof'))
                    else:send(dict(code='waiting-range'))
                elif message['io']=='wait':
                    events.append(dict(message,writerComplete=complete))
                    send(dict(code='cancelled') if fault=='cancel-completion' else
                         dict(code='resume',complete=complete))
                elif message['io']=='write':
                    assert int(message['offset'])==len(output)
                    output.extend(bytes.fromhex(message['hex']))
                    send(dict(code='data'))
                else:raise AssertionError(message)
        except BaseException:
            errors.append(traceback.format_exc())
            child.kill()
    thread = threading.Thread(target=dialog,daemon=True);thread.start()
    try:child.wait(timeout=30)
    finally:
        if child.poll() is None:child.kill();child.wait(timeout=2)
        thread.join(timeout=2)
    stderr=child.stderr.read()
    for stream in (child.stdin,child.stdout,child.stderr):stream.close()
    assert not errors and not thread.is_alive() and len(results)==1,(errors,stderr,results)
    return dict(workerExitCode=child.returncode,result=results[0],waits=events,
                outputBytes=len(output),stderr=stderr),bytes(output)


def main(arguments=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--worker',type=Path,required=True)
    p.add_argument('--source',type=Path,help='Exact 600-frame VP9/25 fps fixture; generated privately when omitted')
    p.add_argument('--report',type=Path,required=True)
    p.add_argument('--expect-bug',action='store_true')
    a=p.parse_args(arguments)
    if a.source is None:
        from progressive_stream_webm_vp9_test import fixture
        with tempfile.TemporaryDirectory(prefix='foxicmp-completion-race-') as directory:
            source=fixture(Path(directory),'source')
            command=['--worker',str(a.worker.resolve()),
                '--source',str(source),'--report',str(a.report.resolve())]
            if a.expect_bug:command.append('--expect-bug')
            # Re-enter with an explicit source while the private fixture lives.
            main(command)
        return
    attempts={fault or 'complete-with-last-data':attempt(a.worker.resolve(),a.source.resolve(),fault)
              for fault in [None,'early-eof','cancel-completion']}
    rows={key:value[0] for key,value in attempts.items()}
    normal=rows['complete-with-last-data']
    if a.expect_bug:
        assert normal['workerExitCode']!=0 and normal['result']['code']=='unconfirmed-eof',normal
    else:
        assert normal['workerExitCode']==0 and normal['result']['code']=='data',normal
        assert any(w['reason']=='source-complete' and w['writerComplete'] for w in normal['waits'])
        assert rows['cancel-completion']['result']['code']=='cancelled'
    assert rows['early-eof']['workerExitCode']!=0 and rows['early-eof']['result']['code']=='unconfirmed-eof'
    a.report.parent.mkdir(parents=True,exist_ok=True)
    if not a.expect_bug:
        from progressive_stream_remux_worker_test import probe
        from progressive_stream_hevc_test import frames
        output=a.report.with_suffix('.fmp4')
        output.write_bytes(attempts['complete-with-last-data'][1])
        left,right=probe(a.source.resolve()),probe(output)
        aclock=Fraction(left['streams'][0]['time_base'])
        bclock=Fraction(right['streams'][0]['time_base'])
        assert len(left['packets'])==len(right['packets'])==600
        for a_packet,b_packet in zip(left['packets'],right['packets']):
            assert a_packet['data_hash']==b_packet['data_hash']
            for key in ('pts','dts'):
                assert abs(int(a_packet[key])*aclock-int(b_packet[key])*bclock)<=bclock
        decoded=frames(a.source.resolve(),'yuv420p')
        assert decoded==frames(output,'yuv420p') and len(decoded)==600
        normal['referenceComparison']=dict(packets=600,decodedFrames=600,
            payloadIdentical=True,ptsDtsPreservedWithinOutputTick=True,decodedFramesIdentical=True,
            packetDurationFieldCompared=False,
            durationNote='ffprobe omits packet duration for this VP9/fMP4 output; no duration-field claim')
    a.report.write_text(json.dumps(dict(result='PASS',expectedOldBug=a.expect_bug,rows=rows),indent=2)+'\n')
    print(json.dumps(dict(result='PASS',expectedOldBug=a.expect_bug,cases=len(rows))))


if __name__=='__main__':main()
