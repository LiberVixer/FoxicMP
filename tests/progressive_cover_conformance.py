"""Optional cover isolation: native contract and physically growing A/V fixtures."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import struct
import zlib

def png_chunk(kind, data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))


PNG = (b'\x89PNG\r\n\x1a\n'
       + png_chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,6,0,0,0))
       + png_chunk(b'IDAT',zlib.compress(b'\0\xff\x80\0\xff'))
       + png_chunk(b'IEND',b''))
CASES = ('complete', 'missing', 'growing', 'oversized', 'external-index')


def add_cover(value, root, mode):
    resource = dict(id='optional-cover', name='обложка.png', length=str(len(PNG)),
                    ranges=[dict(offset='0', length=str(len(PNG)))], state='complete')
    path = Path(root) / resource['name']
    if mode == 'complete':
        path.write_bytes(PNG)
    elif mode == 'growing':
        path.write_bytes(PNG[:12])
        resource.update(length=None, ranges=[dict(offset='0', length='12')], state='downloading')
    elif mode == 'oversized':
        resource.update(length='4194305', ranges=[dict(offset='0', length='4194305')])
        with path.open('wb') as stream:
            stream.truncate(4194305)
    elif mode == 'external-index':
        resource['integrity'] = dict(algorithm='sha256', index=dict(
            format='sha256-blocks-le-v1', name='missing-cover.sha256', bytes='44', sha256='0'*64))
    elif mode != 'missing':
        raise AssertionError(mode)
    value['resources'].append(resource)
    value.setdefault('metadata', dict(revision='1', title='Optional cover test', chapters=[dict(id='intro',time='0',title='Initial chapter')]))['coverResourceId'] = resource['id']


def native(runner, fixtures):
    from progressive_multitrack_conformance import fixture
    results = []
    def case(name, mode='complete', edit=None, error=None, full=False):
        with tempfile.TemporaryDirectory(prefix='foxicmp-cover-') as folder:
            root=Path(folder);value,data=fixture(fixtures,root/'data')
            if not full:
                value['resources']=value['resources'][:2];value['tracks']=value['tracks'][:2]
            add_cover(value,root/'data',mode)
            if edit:edit(value,root/'data')
            process=subprocess.Popen([str(runner),'--registry',str(root/'registry')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
            def rpc(action,**kw):
                process.stdin.write(json.dumps(dict(action=action,**kw))+'\n');process.stdin.flush()
                return json.loads(process.stdout.readline())
            try:
                reply=rpc('open',directory=str(root/'data'),session=value)
                if error:
                    assert not reply['ok'] and reply['code']==error,(name,reply)
                else:
                    assert reply['ok'],(name,reply)
                    state=rpc('status');cover=state['cover']
                    assert not cover['fileOpened'] and not cover['rendered'] and not cover['required'],cover
                    assert rpc('read',track=0,offset='0',length='8')['hex']==data[0][:8].hex()
                    assert rpc('read',track=1,offset='0',length='8')['hex']==data[1][:8].hex()
                    assert rpc('verify')['ok']
                    value['revision']='2';value['metadata']['revision']='2';value['metadata']['chapters'][0]['title']='Updated chapter'
                    assert rpc('publish',session=value)['ok']
                    assert rpc('status')['metadata']['chapters'][0]['title']=='Updated chapter'
                    rpc('release')
                results.append(dict(case=name,result='PASS'))
            finally:
                process.stdin.close();process.wait(timeout=10)
                assert process.returncode==0,process.stderr.read()
    for mode in CASES:case('optional-cover-'+mode,mode)
    case('corrupt-image-never-decoded',edit=lambda v,p:(p/'обложка.png').write_bytes(b'not an image'))
    case('failed-cover',edit=lambda v,p:v['resources'][-1].update(state='failed'))
    case('cover-media-alias-rejected',edit=lambda v,p:v['metadata'].update(coverResourceId=v['resources'][0]['id']),error='unsupported_media')
    case('unknown-extra-resource-rejected',edit=lambda v,p:v['metadata'].pop('coverResourceId'),error='unsupported_media')
    case('cover-traversal-rejected',edit=lambda v,p:v['resources'][-1].update(name='../cover.png'),error='invalid_snapshot')
    case('required-audio-corruption-still-fatal',edit=lambda v,p:(p/v['resources'][1]['name']).write_bytes(b'broken'),error='source_not_ready')
    case('cover-with-optional-SRT-and-multi-audio',full=True)
    case('required-integrity-index-remains-gated',edit=lambda v,p:v['resources'][0].update(integrity=dict(algorithm='sha256',index=dict(format='sha256-blocks-le-v1',name='missing-media.sha256',bytes='44',sha256='0'*64))),error='unsupported_media')
    case('unknown-cover-id-rejected',edit=lambda v,p:v['metadata'].update(coverResourceId='unknown'),error='invalid_snapshot')
    return dict(result='PASS',cases=results,passed=len(results),imageRendering=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--runner',required=True);parser.add_argument('--fixtures',required=True)
    args=parser.parse_args();print(json.dumps(native(args.runner,args.fixtures),ensure_ascii=False))
