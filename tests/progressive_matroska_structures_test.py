"""Matroska structure fixtures and decoder acceptance for the three editions."""
import argparse
import copy
import json
from pathlib import Path
import tempfile
import uuid

from progressive_indexed_matroska_test import corpus as matroska_corpus, run
from progressive_indexed_mov_test import controls, native, ordinary, probe
from progressive_growing_ts_fixture import publish
from progressive_mux_ts_conformance import Rpc
from progressive_webm_fixtures import element, width

CLUSTER = 0x1f43b675
CUES = 0x1c53bb6b
ATTACHMENTS = 0x1941a469
TRACKS = 0x1654ae6b
NUMBERS = (129, 145)
UIDS = (2134567890123456789, 7654321012345678901)
LACE_MODES = {'xiph': 1, 'fixed': 2, 'ebml': 3}


def vint(value):
    for n in range(1, 9):
        if value < (1 << (7*n))-1:
            return ((1 << (7*n)) | value).to_bytes(n, 'big')
    raise ValueError(value)


def signed_vint(value):
    for n in range(1, 9):
        bias = (1 << (7*n-1))-1
        if -bias <= value <= bias+1:
            return ((1 << (7*n)) | (value+bias)).to_bytes(n, 'big')
    raise ValueError(value)


def eb(tag, data):
    return tag.to_bytes((tag.bit_length()+7)//8, 'big')+vint(len(data))+data


def number(tag, value, size=0):
    return eb(tag, value.to_bytes(size or max(1, (value.bit_length()+7)//8), 'big'))


def elements(data):
    at = 0
    while at < len(data):
        tag, body, end = element(data, at)
        assert end is not None and end <= len(data), (tag, at, end, len(data))
        yield at, tag, data[body:end]
        at = end


def split(raw):
    _, _, head = element(raw, 0)
    tag, at, end = element(raw, head)
    assert tag == 0x18538067
    return raw[:head], list(elements(raw[at:end]))


def child(data, tag, default=None):
    return next((body for _, key, body in elements(data) if key == tag), default)


def tracks_of(data):
    entries = [body for _, id, body in elements(data) if id == 0xae]
    return sorted(entries, key=lambda entry: child(entry, 0x83))


def track_data(track, k, audio_ns, duplicate=False, bad_uid=False, disable=False):
    configured = {0xd7: NUMBERS[k if not duplicate else 0], 0x73c5: UIDS[k if not bad_uid else 0],
                  0x9c: int(not disable)}
    if k:
        configured[0x23e383] = audio_ns
    fields = [number(id, n) for id, n in configured.items() if n or id==0x9c]
    fields += [eb(id, body) for _, id, body in elements(track) if id not in configured and id != 0xbf]
    return eb(0xae, b''.join(fields))


def raw_block(block):
    n = width(block[0])
    track = int.from_bytes(block[:n], 'big') ^ (1 << (7*n))
    return track, block[n:n+2], block[n+2], block[n+3:]


def lace(mode, payloads):
    sizes = [len(x) for x in payloads]
    code = b''
    if mode == 'xiph':
        code = b''.join(b'\xff'*(n//255)+bytes([n % 255]) for n in sizes[:-1])
    elif mode == 'ebml':
        code = vint(sizes[0])+b''.join(signed_vint(b-a) for a, b in zip(sizes, sizes[1:-1]))
    else:
        assert len(set(sizes)) == 1
    return bytes([len(sizes)-1])+code+b''.join(payloads)


def rewrite_cluster(data, mode, frame_ns, with_duration, state, config_at,
                    replacement, inline_state, fault=None):
    children = list(elements(data))
    stamp = int.from_bytes(child(data, 0xe7), 'big')
    blocks = {}
    audio = []
    video_sync = False
    for pos, tag, body in children:
        if tag not in (0xa3, 0xa0):
            continue
        block = body if tag == 0xa3 else child(body, 0xa1)
        track, rel, flags, payload = raw_block(block)
        assert track in (1, 2) and not flags & 6
        blocks[pos] = tag, body, track, rel, flags, payload
        if track == 2:
            audio.append(pos)
        elif tag == 0xa3 and flags & 128:
            video_sync = True
    selected = {}
    for i in range(len(audio)):
        at = audio[i]
        if at in selected or i+1 == len(audio):
            continue
        first = blocks[at]
        if first[0] != 0xa3:
            continue
        frames = [first[-1]]
        initial = int.from_bytes(first[3], 'big', signed=True)
        for later in audio[i+1:i+4]:
            other = blocks[later]
            shift = int.from_bytes(other[3], 'big', signed=True)-initial
            if other[0] != 0xa3 or abs(shift-len(frames)*frame_ns/1000000)>1.01:
                break
            if mode=='fixed' and len(other[-1])!=len(frames[0]):
                break
            selected[later] = b''
            frames.append(other[-1])
        if len(frames) < 2:
            continue
        if fault=='excess-lace-duration':
            frames = [frames[0]]*256
        record = lace(mode, frames)
        if fault=='one-frame-lace':
            record = bytes([0])+record[1:]
        if fault=='bad-xiph-size':
            record = record[:1]+b'\xff'*(len(record)-1)
        if fault=='bad-fixed-size':
            record += b'\x00'
        if fault=='bad-ebml-delta' and len(frames)>2:
            first_size=vint(len(frames[0]))
            delta=signed_vint(len(frames[1])-len(frames[0]))
            record=record[:1]+first_size+signed_vint(-len(frames[0]))+record[1+len(first_size)+len(delta):]
        flags = (first[-2] & ~6) | LACE_MODES[mode]*2
        payload = vint(NUMBERS[1])+first[3]+bytes([flags])+record
        selected[at] = (eb(0xa0, eb(0xa1, payload[:len(vint(NUMBERS[1]))+2]+bytes([flags&0x7f])+record)+
                           number(0x9b, round(len(frames)*frame_ns/1000000)))
                        if with_duration else eb(0xa3, payload))
        if fault:
            break
    out = bytearray()
    codec_state_offset = None
    for pos, tag, body in children:
        if pos in selected:
            out += selected[pos]
        elif pos in blocks:
            _, _, track, rel, flags, payload = blocks[pos]
            key = track == 1 and tag == 0xa3 and flags & 128
            pts = stamp+int.from_bytes(rel, 'big', signed=True)
            if track==1 and pts>=config_at and replacement:
                new_key, payload = replacement[pts]
                assert bool(key)==new_key
                if key:
                    payload=inline_state+payload
            block = vint(NUMBERS[track-1])+rel+bytes([flags])+payload
            if key and state and pts>=config_at and codec_state_offset is None:
                group = eb(0xa1, block[:len(vint(NUMBERS[0]))+2]+bytes([flags&0x7f])+payload)
                state_element = eb(0xa4, state)
                parent = eb(0xa0, group+state_element)
                codec_state_offset = len(out)+len(parent)-len(state_element)
                out += parent
            elif tag == 0xa3:
                out += eb(tag, block)
            else:
                fields = b''.join(eb(id, value) for _, id, value in elements(body) if id not in (0xa1, 0xbf))
                out += eb(tag, eb(0xa1, block)+fields)
        elif tag == 0xe7:
            out += eb(tag, body)
    return stamp, bytes(out), sum(bool(value) for value in selected.values()), codec_state_offset, video_sync


def attachment(count, unsafe_name=False):
    return eb(ATTACHMENTS, b''.join(eb(0x61a7, number(0x46ae, i+11)
        +eb(0x466e, b'../../must-not-extract.txt' if unsafe_name else f'test-{i}.txt'.encode())
        +eb(0x4660, b'text/plain')+eb(0x465c, b'Matroska inert fixture attachment\n'))
        for i in range(count)))


def source_bytes(original, mode, audio_ns, *, early=False, unknown=False, config=None,
                 change_at=4000, replacement=None, inline_state=b'', bad=None):
    header, top = split(original)
    info = next(body for _, id, body in top if id == 0x1549a966)
    tracks = tracks_of(next(body for _, id, body in top if id == TRACKS))
    original_private = child(tracks[0], 0x63a2)
    cue_state = config or original_private
    head = eb(0x1549a966, info)+eb(TRACKS, b''.join(track_data(tracks[k], k, audio_ns,
        duplicate=bad=='duplicate-number', bad_uid=bad=='duplicate-uid',
        disable=bad=='disabled-lacing' and k==1) for k in (1, 0)))
    files = attachment(17 if bad=='too-many-attachments' else 2, unsafe_name=True)
    if early:
        head += files
    generated = []
    for _, id, body in top:
        if id != CLUSTER:
            continue
        stamp, data, laces, state, sync = rewrite_cluster(body, mode, audio_ns,
            with_duration=(len(generated)%2==0), state=cue_state,
            config_at=change_at, replacement=replacement, inline_state=inline_state,
            fault=bad if bad in ('one-frame-lace','excess-lace-duration','bad-xiph-size',
                                 'bad-fixed-size','bad-ebml-delta') else None)
        if state is not None:
            cue_state = None
        total = eb(CLUSTER, data) if not unknown else bytes.fromhex('1f43b675ff')+data
        generated.append((stamp, total, state, len(total)-len(data), laces, sync))
    def cue_table(at):
        current_state = 0
        items = []
        for stamp, block, state, cluster_head, _, key in generated:
            if state is not None:
                current_state = at+cluster_head+state
            if key:
                data = number(0xf7, 166 if bad=='wrong-cue-track' else NUMBERS[0])
                data += number(0xf1, at+(1 if bad=='wrong-cue-cluster' else 0), 8)
                data += number(0xea, current_state+(1 if bad=='wrong-cue-state' and current_state else 0), 8)
                items.append(eb(0xbb, number(0xb3, stamp)+eb(0xb7, data)))
            at += len(block)
        return eb(CUES, b''.join(items))
    media = b''.join(row[1] for row in generated)
    if early:
        cues = cue_table(len(head)+len(cue_table(0)))
        body = cues+head+media
    else:
        body = head+media+files+cue_table(len(head))
    assert sum(row[4] for row in generated) > 0
    segment = bytes.fromhex('18538067ff')+body if unknown else eb(0x18538067, body)
    return header+segment, sum(row[4] for row in generated)


def avc_sets(config):
    at = 6
    sets = []
    for n in range(2):
        count = config[5]&31 if n == 0 else config[at]
        if n:
            at += 1
        for _ in range(count):
            size = int.from_bytes(config[at:at+2], 'big')
            at += 2
            sets.append(config[at:at+size])
            at += size
    return sets


def video_payloads(raw):
    for _, tag, cluster in split(raw)[1]:
        if tag!=CLUSTER:
            continue
        stamp=int.from_bytes(child(cluster,0xe7),'big')
        for _, tag, body in elements(cluster):
            if tag not in (0xa3,0xa0):
                continue
            track,rel,flags,payload=raw_block(body if tag==0xa3 else child(body,0xa1))
            if track==1:
                yield stamp+int.from_bytes(rel,'big',signed=True),bool(flags&128),payload


def prepare(target, base):
    target.mkdir(parents=True, exist_ok=True)
    input_opus = target/'opus-cbr.mkv'
    run('-i', base/'hevc-opus-finite/source.mkv','-map','0:v','-map','0:a','-c:v','copy',
        '-c:a','libopus','-b:a','96k','-vbr','off','-cluster_time_limit','650',input_opus)
    alt = target/'avc-alternate.mkv'
    run('-f','lavfi','-i','testsrc2=size=160x96:rate=25:duration=16',
        '-i',base/'h264-aac-lc-finite/source.mkv','-map','0:v','-map','1:a','-c:a','copy',
        '-c:v','libx264','-preset','veryfast','-x264-params','open-gop=0:chroma-qp-offset=4',
        '-pix_fmt','yuv420p','-threads','2','-g','25','-bf','2','-cluster_time_limit','650',alt)

    for video, audio, ns in [('h264','aac-lc',21333333), ('hevc','opus',20000000)]:
        source = base/f'{video}-{audio}-finite'
        model_template = json.loads((source/'model.json').read_text())
        choices = [(mode, mode!='ebml', mode!='xiph', None) for mode in LACE_MODES]
        if video=='h264':
            choices.append(('ebml',True,False,'pps'))
        for mode, early, unknown, changed in choices:
            folder = target/f'{video}-{audio}-{mode}{("-"+changed) if changed else ""}'
            folder.mkdir(exist_ok=True)
            original = input_opus if audio=='opus' and mode=='fixed' else source/'source.mkv'
            raw = original.read_bytes()
            configs = {}
            if changed:
                def private(data):
                    return child(tracks_of(next(body for _, id, body in split(data)[1] if id==TRACKS))[0], 0x63a2)
                alt_raw=alt.read_bytes()
                initial=private(raw)
                updated=private(alt_raw)
                one,two=map(avc_sets,(initial,updated))
                assert one!=two and one[:-1]==two[:-1], (one,two)
                original_video=list(video_payloads(raw))
                alternate=list(video_payloads(alt_raw))
                assert [(pts,key) for pts,key,_ in original_video]==[(pts,key) for pts,key,_ in alternate]
                configs.update(config=updated, change_at=8000,
                    replacement={pts:(key,payload) for pts,key,payload in alternate})
                prefix=b''.join(len(nal).to_bytes(4,'big')+nal for nal in two)
                expected,_=source_bytes(raw,mode,ns,early=early,unknown=unknown,inline_state=prefix,**configs)
                (folder/'decode-reference.mkv').write_bytes(expected)
            prepared,count = source_bytes(raw,mode,ns,early=early,unknown=unknown,**configs)
            path = folder/'source.mkv'
            path.write_bytes(prepared)
            reference = probe(path)
            model = copy.deepcopy(model_template)
            model.update(sessionId=uuid.uuid4().hex)
            model['resources'][0].update(length=str(len(prepared)))
            model['timeline']['duration']=str(round(float(reference['format']['duration'])*10000000))
            if changed:
                expected_packets=probe(folder/'decode-reference.mkv')['packets']
                expected_video=[p for p in expected_packets if p['codec_type']=='video']
                in_file=[p for p in reference['packets'] if p['codec_type']=='video']
                for packet, expected in zip(in_file,expected_video,strict=True):
                    assert packet.get('pts')==expected.get('pts')
                    packet['data_hash']=expected['data_hash']
            (folder/'model.json').write_text(json.dumps(model))
            (folder/'reference.json').write_text(json.dumps(reference))
            (folder/'structures.json').write_text(json.dumps(dict(lacedBlocks=count,mode=mode,earlyCues=early,
                unknownClusters=unknown,codecState=changed or 'reasserted',primaryTrackNumbers=NUMBERS)))
    original = (base/'hevc-opus-finite/source.mkv').read_bytes()
    folder = target/'negative'
    folder.mkdir(exist_ok=True)
    for bad in ('duplicate-number','duplicate-uid','disabled-lacing','one-frame-lace','wrong-cue-track',
                'wrong-cue-cluster','wrong-cue-state','too-many-attachments','excess-lace-duration','bad-xiph-size'):
        paths = source_bytes(original,'xiph',20000000,early=True,bad=bad)
        (folder/f'{bad}.mkv').write_bytes(paths[0])
    for mode in ('fixed','ebml'):
        bad='bad-fixed-size' if mode=='fixed' else 'bad-ebml-delta'
        source=input_opus.read_bytes() if mode=='fixed' else original
        bad_bytes,_=source_bytes(source,mode,20000000,early=True,bad=bad)
        (folder/f'{bad}.mkv').write_bytes(bad_bytes)


def corpus(root, cases):
    for name, path, raw, model, groups, scales, publisher in matroska_corpus(root,cases):
        reference = path.with_name('decode-reference.mkv')
        yield name, reference if reference.exists() else path, raw, model, groups, scales, publisher


def reject(args):
    *_, model, _, _, _ = next(corpus(args.corpus,['hevc-opus-xiph']))
    checked = []
    for path in sorted((args.corpus/'negative').glob('*.mkv')):
        with tempfile.TemporaryDirectory(prefix='matroska-structures-negative-') as directory:
            root = Path(directory)
            raw = path.read_bytes()
            value = copy.deepcopy(model)
            value['resources'][0]['length']=str(len(raw))
            value = publish(value,raw,root,len(raw),complete=True)
            rpc = Rpc([args.runner,'--registry',str(root/'readers')])
            try:
                answer = rpc('open',directory=str(root),session=value)
                assert answer.get('code')=='unsupported_media', (path,answer)
                assert not rpc('readers',version=1,sessionId=model['sessionId'],generation='1')['readers']
                checked.append(dict(case=path.stem,reason=answer['error']))
            finally:
                rpc.close()
    return checked


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--corpus', required=True, type=Path)
    p.add_argument('--prepare', type=Path, help='Existing K01/K02 corpus')
    p.add_argument('--player')
    p.add_argument('--edition', choices=('qt','classic'))
    p.add_argument('--reader-runner')
    p.add_argument('--runner')
    p.add_argument('--controls')
    p.add_argument('--case', action='append')
    p.add_argument('--report', type=Path)
    args = p.parse_args()
    if args.prepare:
        prepare(args.corpus,args.prepare)
        return
    rejected = []
    if args.player:
        rows = ordinary(args,corpus,'Matroska structures')
    elif args.controls:
        rows = controls(args,corpus)
    else:
        rows = native(args,corpus)
        if not args.case:
            rejected = reject(args)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(dict(result='PASS',rows=rows,rejected=rejected),indent=2)+'\n')


if __name__=='__main__':
    main()
