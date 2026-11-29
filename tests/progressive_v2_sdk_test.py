"""Schema-2 SDK safety: counters, incarnation guards and release receipts."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qt'/'tools'))
from progressive_client import ApiError
from progressive_v2 import V2PreviewSession,counter

class Client:
    def __init__(self):self.calls=[];self.released=True
    def request(self,message):return dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc'))
    def start(self,value,**options):
        self.calls.append(('start',copy.deepcopy(value),options))
        return dict(ok=True,readerId='c'*32,generation=value['generation'],revision=value['revision'],writerInstanceId=value['writer']['instanceId'])
    def update(self,value,**options):self.calls.append(('update',copy.deepcopy(value),options));return dict(ok=True)
    def command(self,action,session,**fields):self.calls.append((action,session,fields));return dict(ok=True)
    def release_reader(self,reader,timeout):self.calls.append(('release-reader',reader));return dict(released=self.released,readerId=reader)
    def forget_reader(self,reader):self.calls.append(('forget-reader',reader));return dict(forgotten=True)

def snapshot(ready=True):
    return dict(schemaVersion=2,sessionId='a'*32,generation='18446744073709551615',revision='9007199254740993',writer=dict(instanceId='b'*32,state='downloading'),
        tracks=[dict(kind=kind,required=True,initializationReady=ready) for kind in ('video','audio')])

class V2SdkTest(unittest.TestCase):
    def test_optional_cover_requires_negotiated_isolation(self):
        client=Client();value=snapshot();value['metadata']={'revision':'1','coverResourceId':'cover'}
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)

    def test_unused_cover_index_does_not_require_an_audio_rf64_profile(self):
        client=Client();original=client.request
        def request(message):
            result=original(message)
            result['schema2Playback'].update(coverMetadataOnly=True,integrity=dict(algorithm='sha256'))
            return result
        client.request=request;value=snapshot()
        value['metadata']={'revision':'1','coverResourceId':'cover'}
        value['resources']=[dict(id='cover',integrity=dict(algorithm='sha256',index=dict(name='missing-cover-index')))]
        V2PreviewSession(client,'/unused').publish(value)
        self.assertEqual(client.calls[0][1]['resources'],value['resources'])
        self.assertEqual(client.calls[0][1]['metadata'],value['metadata'])
        client.calls.clear();value['resources'].append(dict(id='audio',integrity=dict(algorithm='sha256',index={})))
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)

    def test_cover_cannot_hide_required_media_subtitle_or_initialization(self):
        for source in ({'resourceId':'cover'},{'segments':[{'resourceId':'cover'}]},
                       {'segments':[{'resourceId':'other','initializationResourceId':'cover'}]}):
            client=Client();original=client.request
            def request(message):
                result=original(message);result['schema2Playback']['coverMetadataOnly']=True
                return result
            client.request=request;value=snapshot();value['metadata']={'revision':'1','coverResourceId':'cover'}
            value['tracks'][0]['source']=source
            with self.subTest(source=source),self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
            self.assertFalse(client.calls)

    def test_mov_negotiates_separately_and_requires_an_explicit_codec(self):
        client=Client()
        reply=client.request
        requests=[]
        value=snapshot()
        value['tracks']=[dict(kind='video',required=True,initializationReady=True,codecHint='mpeg4-part2',
                              containerHint='mov',source=dict(resourceId='media'))]
        value['resources']=[dict(id='media',length='4000',integrity=dict(algorithm='sha256'))]
        capability=dict(version=1,containerHint='mov',profiles=['growing-indexed-mov-video'],
                        videoCodecs=['h264','hevc','mpeg4-part2'],audioCodec='aac-lc')
        def request(message):
            requests.append(message['action'])
            if message['action']=='indexedMovCapabilities':
                return capability
            result=reply(message)
            result['schema2Playback']['integrity']={'algorithm':'sha256'}
            return result
        client.request=request
        session=V2PreviewSession(client,'/unused')
        self.assertEqual(requests,['capabilities'])
        invalid=copy.deepcopy(value)
        invalid['tracks'][0].pop('codecHint')
        with self.assertRaises(RuntimeError):session.publish(invalid)
        self.assertFalse(client.calls)
        session.publish(value)
        self.assertEqual(requests,['capabilities','indexedMovCapabilities'])
        self.assertEqual(len(client.calls),1)

    def test_m4a_requires_its_explicit_exact_trim_contract(self):
        client=Client();value=snapshot();value['tracks']=[dict(kind='audio',required=True,initializationReady=True,codecHint='he-aac',containerHint='m4a',source=dict(resourceId='media'))]
        value['resources']=[dict(id='media',length='4000',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-indexed-m4a-aac-v1',profiles=['standalone-indexed-m4a-aac'],exactPcmWindow=True)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(m4a=cap)))
        for codec in ('aac-lc','he-aac'):
            value['tracks'][0]['codecHint']=codec;V2PreviewSession(client,'/unused').publish(value)
        self.assertEqual(len(client.calls),2);client.calls.clear()
        for field,bad in [('version',True),('version',2),('exactPcmWindow',False),('mode','unverified')]:
            good=cap[field];cap[field]=bad
            with self.subTest(field=field),self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
            cap[field]=good
        for section,field,bad in [('tracks','codecHint','opus'),('tracks','kind','video'),('resources','length',None)]:
            other=copy.deepcopy(value);other[section][0][field]=bad
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(other)
        self.assertFalse(client.calls)

    def test_sparse_rf64_requires_explicit_island_capability_and_known_length(self):
        for bits in (16,24):
            client=Client();value=snapshot();value['tracks']=[dict(kind='audio',required=True,initializationReady=True,codecHint='pcm-s'+str(bits)+'le',containerHint='rf64-sparse-pcm'+str(bits),source=dict(resourceId='media'))]
            value['resources']=[dict(id='media',length='4000',ranges=[dict(offset='0',length='100'),dict(offset='2000',length='1000')],integrity=dict(algorithm='sha256'))]
            base={};key='rf64Pcm'+str(bits)
            client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone={key:base}))
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
            self.assertFalse(client.calls)
            base['sparsePlayback']=dict(version=1,mode='standalone-rf64-sparse-pcm'+str(bits)+'-v1',profiles=['standalone-rf64-sparse-pcm'+str(bits)],islandSeek=True,knownLengthRequired=True)
            V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1);client.calls.clear()
            value['resources'][0]['length']=None
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
            self.assertFalse(client.calls)
    def test_rf64_islands_require_explicit_prefix_gated_capability(self):
        client=Client();value=snapshot();value['tracks']=[dict(kind='audio',required=True,initializationReady=True,codecHint='pcm-s16le',containerHint='rf64-pcm16',source=dict(resourceId='media'))]
        value['resources']=[dict(id='media',ranges=[dict(offset='0',length='100'),dict(offset='200',length='100')],integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-rf64-pcm16-v1',profiles=['standalone-rf64-pcm16'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(rf64Pcm16=cap)))
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
        cap['outOfOrder']=dict(version=1,mode='prefix-gated-v1',playback='confirmed-contiguous-prefix',islandSeek=False)
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        client.calls.clear();cap['outOfOrder']['version']=True
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
        cap.pop('outOfOrder');value['resources'][0]['ranges']=[dict(offset='0',length='100'),dict(offset='100',length='100')]
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
    def test_external_integrity_requires_matching_negotiated_rf64_capability(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='pcm-s16le',containerHint='rf64-pcm16',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256',index=dict(format='sha256-blocks-le-v1',name='index.idx',bytes='44',sha256='a'*64)))];index={}
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256',externalIndex=index),standalone=dict(rf64Pcm16=dict(version=1,mode='standalone-rf64-pcm16-v1',profiles=['standalone-rf64-pcm16']))))
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
        index.update(version=1,format='sha256-blocks-le-v1',playbackContainers=['rf64-pcm16','rf64-pcm24'])
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        index['version']=True;client.calls.clear()
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_gapless_mp3_requires_explicit_backend_and_audible_contract(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='mp3',containerHint='mp3-gapless',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))];cap={}
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
        expected=dict(version=1,mode='standalone-mp3-gapless-v1',profiles=['standalone-mp3-gapless'],timeline='audible-samples',gaplessTrim=True,encoderTagCrcRequired=True,pcmWindowAdapter='qt-lavfi-absolute-samples-v1')
        for key,wrong in [('version',True),('version',2),('timeline','encoded-samples'),('gaplessTrim',False),('encoderTagCrcRequired',False),('pcmWindowAdapter','unknown')]:
            cap['mp3Gapless']=dict(expected);cap['mp3Gapless'][key]=wrong
            with self.subTest(key=key,value=wrong),self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
            self.assertFalse(client.calls)
        cap['mp3Gapless']=expected;V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
    def test_eac3_requires_explicit_capability_and_eac3_track(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='eac3',containerHint='eac3',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-eac3-v1',profiles=['standalone-eac3'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(eac3=cap)))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        for field,bad in [('codecHint','ac3'),('kind','video')]:
            other=copy.deepcopy(value);other['tracks'][0][field]=bad;client.calls.clear()
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(other)
            self.assertFalse(client.calls)
        cap['mode']='unverified';client.calls.clear()
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_ac3_requires_explicit_capability_and_ac3_track(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='ac3',containerHint='ac3',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-ac3-v1',profiles=['standalone-ac3'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(ac3=cap)))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        for field,bad in [('codecHint','eac3'),('kind','video')]:
            other=copy.deepcopy(value);other['tracks'][0][field]=bad;client.calls.clear()
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(other)
            self.assertFalse(client.calls)
        cap['mode']='unverified';client.calls.clear()
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_ogg_vorbis_requires_explicit_capability_and_vorbis_track(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='vorbis',containerHint='ogg-vorbis',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-ogg-vorbis-v1',profiles=['standalone-ogg-vorbis'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(oggVorbis=cap)))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        for field,bad in [('codecHint','opus'),('kind','video')]:
            other=copy.deepcopy(value);other['tracks'][0][field]=bad;client.calls.clear()
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(other)
            self.assertFalse(client.calls)
        cap['mode']='unverified';client.calls.clear()
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_ogg_opus_requires_explicit_capability_and_opus_track(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='opus',containerHint='ogg-opus',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-ogg-opus-v1',profiles=['standalone-ogg-opus'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(oggOpus=cap)))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        for field,bad in [('codecHint','vorbis'),('kind','video')]:
            other=copy.deepcopy(value);other['tracks'][0][field]=bad;client.calls.clear()
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(other)
            self.assertFalse(client.calls)
        cap['mode']='unverified';client.calls.clear()
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_rf64_pcm16_requires_explicit_capability_and_pcm24_track(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='pcm-s16le',containerHint='rf64-pcm16',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-rf64-pcm16-v1',profiles=['standalone-rf64-pcm16'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(rf64Pcm16=cap)))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        for field,bad in [('codecHint','pcm-s24le'),('kind','video')]:
            other=copy.deepcopy(value);other['tracks'][0][field]=bad;client.calls.clear()
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(other)
            self.assertFalse(client.calls)
        cap['mode']='unverified';client.calls.clear()
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_rf64_pcm24_requires_explicit_capability_and_pcm24_track(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='pcm-s24le',containerHint='rf64-pcm24',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-rf64-pcm24-v1',profiles=['standalone-rf64-pcm24'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(rf64Pcm24=cap)))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        for field,bad in [('codecHint','pcm-s16le'),('kind','video')]:
            other=copy.deepcopy(value);other['tracks'][0][field]=bad;client.calls.clear()
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(other)
            self.assertFalse(client.calls)
        cap['mode']='unverified';client.calls.clear()
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_wav_ext24_requires_explicit_capability_and_pcm24_track(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='pcm-s24le',containerHint='wav-extensible-pcm24',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-wav-extensible-pcm24-v1',profiles=['standalone-wav-extensible-pcm24'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(wavExtensible24=cap)))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        for field,bad in [('codecHint','pcm-s16le'),('kind','video')]:
            other=copy.deepcopy(value);other['tracks'][0][field]=bad;client.calls.clear()
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(other)
            self.assertFalse(client.calls)
        cap['mode']='unverified';client.calls.clear()
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_wav24_requires_explicit_capability_and_pcm24_track(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='pcm-s24le',containerHint='wav-pcm24',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-wav-pcm24-v1',profiles=['standalone-wav-pcm24'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(wavPcm24=cap)))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        for field,bad in [('codecHint','pcm-s16le'),('kind','video')]:
            other=copy.deepcopy(value);other['tracks'][0][field]=bad;client.calls.clear()
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(other)
            self.assertFalse(client.calls)
        cap['mode']='unverified';client.calls.clear()
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_wav_requires_explicit_capability_and_pcm16_track(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='pcm-s16le',containerHint='wav',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-wav-pcm16-v1',profiles=['standalone-wav-pcm16'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(wav=cap)))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        for field,bad in [('codecHint','pcm-s24le'),('kind','video')]:
            other=copy.deepcopy(value);other['tracks'][0][field]=bad;client.calls.clear()
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(other)
            self.assertFalse(client.calls)
        cap['mode']='unverified';client.calls.clear()
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_classic_gapless_requires_verified_backend(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='mp3',containerHint='mp3-gapless',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        cap=dict(version=1,mode='standalone-mp3-gapless-v1',profiles=['standalone-mp3-gapless'],timeline='audible-samples',gaplessTrim=True,encoderTagCrcRequired=True,pcmWindowAdapter='classic-directshow-mp3-window-v1')
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=dict(mp3Gapless=cap)))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
        client.calls.clear();cap['pcmWindowAdapter']='classic-unverified'
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_standalone_requires_independent_versioned_capability(self):
        client=Client();value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='aac-lc',containerHint='fmp4',source=dict(resourceId='media'))
        value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))];cap={}
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        for version in (None,True,2):
            cap.update(version=version,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-aac-lc'])
            preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(value)
            self.assertFalse(client.calls);self.assertIsNone(preview.last)
        cap['version']=1;V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1)
    def test_standalone_refuses_extra_resources_and_unsupported_shapes_before_start(self):
        client=Client();cap=dict(version=1,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-h264','standalone-fmp4-aac-lc'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='video',codecHint='h264',containerHint='fmp4',source=dict(resourceId='media'));value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        for change in (lambda v:v['tracks'][0].update(required=False),lambda v:v['tracks'][0].update(codecHint='hevc'),lambda v:v['tracks'][0].update(containerHint='webm'),lambda v:v['tracks'][0].update(initializationResourceId='init'),lambda v:v['resources'][0].pop('integrity'),lambda v:v['resources'].append(dict(id='extra')),lambda v:v.update(segmentCatalog=[])):
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last)

    def test_standalone_opus_requires_its_own_profile(self):
        client=Client();cap=dict(version=1,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-aac-lc'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='opus',containerHint='fmp4',source=dict(resourceId='media'));value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaises(RuntimeError):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last)
        cap['profiles'].append('standalone-fmp4-opus');V2PreviewSession(client,'/unused').publish(value)
        self.assertEqual(client.calls[0][1]['tracks'][0]['codecHint'],'opus')

    def test_standalone_webm_requires_own_versioned_profiles(self):
        client=Client();cap=dict(version=1,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-opus'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='opus',containerHint='webm',source=dict(resourceId='media'));value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        for version in (None,True,2):
            cap['webm']=dict(version=version,mode='standalone-webm-audio-v1',profiles=['standalone-webm-opus','standalone-webm-vorbis'])
            preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(value)
            self.assertFalse(client.calls);self.assertIsNone(preview.last)
        cap['webm']['version']=1
        for codec in ('opus','vorbis'):
            value['tracks'][0]['codecHint']=codec;V2PreviewSession(client,'/unused').publish(value)
        self.assertEqual(len(client.calls),2);client.calls.clear()
        for change in (lambda v:v['tracks'][0].update(kind='video'),lambda v:v['tracks'][0].update(codecHint='aac-lc'),lambda v:v['tracks'][0].update(initializationResourceId='init'),lambda v:v['tracks'][0].update(required=False)):
            bad=copy.deepcopy(value);change(bad)
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(bad)
            self.assertFalse(client.calls)

    def test_standalone_webm_video_requires_own_profiles_and_media_kind(self):
        client=Client();cap=dict(version=1,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-h264'],webm=dict(version=1,mode='standalone-webm-audio-v1',profiles=['standalone-webm-opus']))
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='video',codecHint='vp8',containerHint='webm',source=dict(resourceId='media'));value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        for version in (None,True,2):
            cap['webmVideo']=dict(version=version,mode='standalone-webm-video-v1',profiles=['standalone-webm-vp8','standalone-webm-vp9','standalone-webm-av1'])
            preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(value)
            self.assertFalse(client.calls);self.assertIsNone(preview.last)
        cap['webmVideo']['version']=1
        for codec in ('vp8','vp9','av1'):
            value['tracks'][0]['codecHint']=codec;V2PreviewSession(client,'/unused').publish(value)
        self.assertEqual(len(client.calls),3);client.calls.clear()
        for change in (lambda v:v['tracks'][0].update(kind='audio'),lambda v:v['tracks'][0].update(codecHint='h264'),lambda v:v['tracks'][0].update(required=False)):
            bad=copy.deepcopy(value);change(bad)
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(bad)
            self.assertFalse(client.calls)

    def test_standalone_fmp4_new_video_codecs_require_exact_profiles(self):
        client=Client();cap=dict(version=1,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-h264','standalone-fmp4-opus'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='video',codecHint='hevc',containerHint='fmp4',source=dict(resourceId='media'));value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        for codec in ('hevc','av1','vp9'):
            value['tracks'][0]['codecHint']=codec
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
            self.assertFalse(client.calls)
        cap['profiles']+=['standalone-fmp4-'+c for c in ('hevc','av1','vp9')]
        for codec in ('hevc','av1','vp9'):
            value['tracks'][0]['codecHint']=codec;V2PreviewSession(client,'/unused').publish(value)
        self.assertEqual(len(client.calls),3);client.calls.clear()
        for change in (lambda v:v['tracks'][0].update(kind='audio'),lambda v:v['tracks'][0].update(codecHint='vp8'),lambda v:v['tracks'][0].update(required=False)):
            bad=copy.deepcopy(value);change(bad)
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(bad)
            self.assertFalse(client.calls)

    def test_standalone_flac_requires_exact_profile_and_audio_kind(self):
        client=Client();cap=dict(version=1,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-aac-lc','standalone-fmp4-opus'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='flac',containerHint='fmp4',source=dict(resourceId='media'));value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls);cap['profiles'].append('standalone-fmp4-flac');V2PreviewSession(client,'/unused').publish(value)
        self.assertEqual(len(client.calls),1);client.calls.clear()
        for change in (lambda v:v['tracks'][0].update(kind='video'),lambda v:v['tracks'][0].update(containerHint='webm'),lambda v:v['tracks'][0].update(required=False)):
            bad=copy.deepcopy(value);change(bad)
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(bad)
            self.assertFalse(client.calls)

    def test_raw_flac_requires_its_own_capability(self):
        client=Client();cap=dict(version=1,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-flac'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='flac',containerHint='flac',source=dict(resourceId='media'));value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        for version in (None,True,2):
            cap['rawFlac']=dict(version=version,mode='standalone-raw-flac-v1',profiles=['standalone-flac'])
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
            self.assertFalse(client.calls)
        cap['rawFlac']['version']=1;V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1);client.calls.clear()
        for change in (lambda v:v['tracks'][0].update(kind='video'),lambda v:v['tracks'][0].update(codecHint='aac-lc'),lambda v:v['tracks'][0].update(required=False),lambda v:v['tracks'][0].update(initializationResourceId='init')):
            bad=copy.deepcopy(value);change(bad)
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(bad)
            self.assertFalse(client.calls)

    def test_adts_requires_its_own_capability(self):
        client=Client();cap=dict(version=1,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-flac'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='aac-lc',containerHint='adts',source=dict(resourceId='media'));value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        for version in (None,True,2):
            cap['adts']=dict(version=version,mode='standalone-adts-aac-lc-v1',profiles=['standalone-adts-aac-lc'])
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
            self.assertFalse(client.calls)
        cap['adts']['version']=1;V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1);client.calls.clear()
        for change in (lambda v:v['tracks'][0].update(kind='video'),lambda v:v['tracks'][0].update(codecHint='opus'),lambda v:v['tracks'][0].update(required=False),lambda v:v['tracks'][0].update(initializationResourceId='init')):
            bad=copy.deepcopy(value);change(bad)
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(bad)
            self.assertFalse(client.calls)

    def test_mp3_requires_its_own_capability(self):
        client=Client();cap=dict(version=1,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-flac'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='mp3',containerHint='mp3',source=dict(resourceId='media'));value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        for version in (None,True,2):
            cap['mp3']=dict(version=version,mode='standalone-mp3-v1',profiles=['standalone-mp3'])
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
            self.assertFalse(client.calls)
        cap['mp3']['version']=1;V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1);client.calls.clear()
        for change in (lambda v:v['tracks'][0].update(kind='video'),lambda v:v['tracks'][0].update(codecHint='opus'),lambda v:v['tracks'][0].update(required=False),lambda v:v['tracks'][0].update(initializationResourceId='init')):
            bad=copy.deepcopy(value);change(bad)
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(bad)
            self.assertFalse(client.calls)

    def test_indexed_mp3_requires_encoded_timeline_capability(self):
        client=Client();cap=dict(version=1,mode='standalone-fmp4-v1',profiles=['standalone-fmp4-flac'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),standalone=cap))
        value=snapshot();value['tracks']=value['tracks'][:1];value['tracks'][0].update(kind='audio',codecHint='mp3',containerHint='mp3-indexed',source=dict(resourceId='media'));value['resources']=[dict(id='media',integrity=dict(algorithm='sha256'))]
        for version in (None,True,2):
            cap['mp3Indexed']=dict(version=version,mode='standalone-mp3-indexed-v1',profiles=['standalone-mp3-indexed'],timeline='encoded-samples',gaplessTrimApplied=False)
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
            self.assertFalse(client.calls)
        cap['mp3Indexed']['version']=1;V2PreviewSession(client,'/unused').publish(value);self.assertEqual(len(client.calls),1);client.calls.clear()
        cap['mp3Indexed']['gaplessTrimApplied']=True
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls);cap['mp3Indexed']['gaplessTrimApplied']=False
        cap['mp3Indexed']['timeline']='audible-samples'
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls);cap['mp3Indexed']['timeline']='encoded-samples'
        for change in (lambda v:v['tracks'][0].update(kind='video'),lambda v:v['tracks'][0].update(codecHint='opus'),lambda v:v['tracks'][0].update(required=False),lambda v:v['tracks'][0].update(initializationResourceId='init')):
            bad=copy.deepcopy(value);change(bad)
            with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused').publish(bad)
            self.assertFalse(client.calls)

    def test_tail_mp4_requires_own_capability_and_waiting_index_is_recoverable(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',length='1000',integrity=dict(algorithm='sha256'))]
        for track in value['tracks']:track.update(containerHint='mp4-tail',source=dict(resourceId='mux'),codecHint='h264' if track['kind']=='video' else 'aac-lc')
        cap=dict(mode='growing-muxed-mp4-h264-aac-lc')
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),muxedPlayback=dict(mp4=cap)))
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'tail-index MP4'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last)
        cap['tailIndex']=dict(version=1,mode='tail-moov-mp4-v1',containerHint='mp4-tail',playbackMode='growing-tail-mp4-h264-aac-lc')
        preview=V2PreviewSession(client,'/unused');start=client.start
        def wait(*args,**kwargs):raise ApiError(dict(ok=False,code='waiting-index',error='Index not confirmed'))
        client.start=wait
        self.assertEqual(preview.publish(value)['state'],'waiting-index')
        self.assertFalse(preview.started);self.assertFalse(preview.uncertain);self.assertTrue(preview.status()['released'])
        client.start=start;preview.publish(value);self.assertTrue(preview.started)

    def test_ordinary_mp4_has_independent_capability_and_strict_resource_contract(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',length='1000',integrity=dict(algorithm='sha256'))]
        for track in value['tracks']:track.update(containerHint='mp4-muxed',source=dict(resourceId='mux'),codecHint='h264' if track['kind']=='video' else 'aac-lc')
        cap={}
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),muxedPlayback=dict(fmp4=dict(mode='growing-muxed-fmp4-h264-aac-lc'),mp4=cap)))
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'ordinary fast-start MP4'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last)
        cap['mode']='growing-muxed-mp4-h264-aac-lc';V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v['resources'][0].update(length=None),lambda v:v['resources'][0].pop('integrity'),lambda v:v['tracks'][1].update(containerHint='fmp4-muxed'),lambda v:v['tracks'][0].update(codecHint='hevc'),lambda v:v['tracks'][1].update(codecHint='opus'),lambda v:v.update(segmentCatalog=[]),lambda v:v['tracks'][0].update(initializationResourceId='mux'),lambda v:v['tracks'][1].update(source=dict(resourceId='other'))]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last)

    def test_muxed_webm_does_not_inherit_other_shared_container_capabilities(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity=dict(algorithm='sha256'))]
        for t in value['tracks']:t.update(containerHint='webm-muxed',source=dict(resourceId='mux'),codecHint='vp9' if t['kind']=='video' else 'opus')
        capability={}
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',muxed=True,integrity=dict(algorithm='sha256'),muxedPlayback=dict(fmp4=dict(mode='growing-muxed-fmp4-h264-aac-lc'),webm=capability)))
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'muxed WebM'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        capability['mode']='growing-muxed-webm-vp9-opus';V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v.update(segmentCatalog=[]),lambda v:v['resources'][0].pop('integrity'),lambda v:v['tracks'][0].update(initializationResourceId='mux'),lambda v:v['tracks'][1].update(containerHint='fmp4-muxed'),lambda v:v['tracks'][0].update(source=dict(segments=[])),lambda v:v['tracks'][1].update(source=dict(resourceId='different')),lambda v:v['tracks'][0].update(codecHint='av1')]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
    def test_muxed_av1_webm_requires_exact_capability_and_keeps_legacy_vp9(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity=dict(algorithm='sha256'))]
        for t in value['tracks']:t.update(containerHint='webm-muxed',source=dict(resourceId='mux'),codecHint='av1' if t['kind']=='video' else 'opus')
        webm=dict(mode='growing-muxed-webm-vp9-opus',profiles=['av1'],av1={})
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),muxedPlayback=dict(webm=webm)))
        for mode in (None,'segmented-webm-av1-opus','growing-muxed-webm-vp9-opus'):
            webm['av1']={} if mode is None else dict(mode=mode);preview=V2PreviewSession(client,'/unused')
            with self.assertRaisesRegex(RuntimeError,'AV1/Opus'):preview.publish(value)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        webm['av1']=dict(mode='growing-muxed-webm-av1-opus');V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for codec in ('vp8','hevc'):
            bad=copy.deepcopy(value);bad['tracks'][0]['codecHint']=codec;preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last)
        value['tracks'][0]['codecHint']='vp9';webm.pop('av1');V2PreviewSession(client,'/unused').publish(value)

    def test_muxed_vp8_requires_exact_mode_and_preserves_other_webm_profiles(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity=dict(algorithm='sha256'))]
        for t in value['tracks']:t.update(containerHint='webm-muxed',source=dict(resourceId='mux'),codecHint='vp8' if t['kind']=='video' else 'opus')
        webm=dict(mode='growing-muxed-webm-vp9-opus',av1=dict(mode='growing-muxed-webm-av1-opus'),profiles=['vp8'],vp8={})
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),muxedPlayback=dict(webm=webm)))
        for mode in (None,'segmented-webm-vp8-opus','growing-muxed-webm-vp9-opus'):
            webm['vp8']={} if mode is None else dict(mode=mode);preview=V2PreviewSession(client,'/unused')
            with self.assertRaisesRegex(RuntimeError,'VP8/Opus'):preview.publish(value)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        webm['vp8']=dict(mode='growing-muxed-webm-vp8-opus');V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        bad=copy.deepcopy(value);bad['tracks'][1]['codecHint']='vorbis';preview=V2PreviewSession(client,'/unused')
        with self.assertRaises(RuntimeError):preview.publish(bad)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        for codec in ('vp9','av1'):
            value['tracks'][0]['codecHint']=codec;webm.pop('vp8',None);V2PreviewSession(client,'/unused').publish(value)

    def test_shared_vorbis_requires_exact_video_audio_pair_before_state_changes(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity=dict(algorithm='sha256'))]
        for t in value['tracks']:t.update(containerHint='webm-muxed',source=dict(resourceId='mux'),codecHint='vp9' if t['kind']=='video' else 'vorbis')
        vorbis=dict(mode='growing-muxed-webm-vorbis',profiles=[])
        webm=dict(mode='growing-muxed-webm-vp9-opus',av1=dict(mode='growing-muxed-webm-av1-opus'),vp8=dict(mode='growing-muxed-webm-vp8-opus'),vorbis=vorbis)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),muxedPlayback=dict(webm=webm)))
        for codec in ('vp8','vp9','av1'):
            value['tracks'][0]['codecHint']=codec;vorbis['profiles']=[];preview=V2PreviewSession(client,'/unused')
            with self.assertRaisesRegex(RuntimeError,'Vorbis'):preview.publish(value)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
            vorbis['profiles']=['growing-muxed-webm-'+codec+'-vorbis'];V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v['tracks'][0].pop('codecHint'),lambda v:v['tracks'][1].update(codecHint='aac-lc'),lambda v:v['resources'][0].pop('integrity')]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        vorbis['mode']='segmented-webm-vorbis';preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'Vorbis'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last)

    def test_muxed_mp4_requires_its_own_capability_before_mutating_session(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity=dict(algorithm='sha256'))]
        for t in value['tracks']:t.update(containerHint='fmp4-muxed',source=dict(resourceId='mux'),codecHint='h264' if t['kind']=='video' else 'aac-lc')
        capability={}
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',muxed=True,integrity=dict(algorithm='sha256'),muxedPlayback=dict(fmp4=capability)))
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'muxed fMP4'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        capability['mode']='growing-muxed-fmp4-h264-aac-lc';V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v.update(segmentCatalog=[]),lambda v:v['resources'][0].pop('integrity'),lambda v:v['tracks'][0].update(initializationResourceId='mux'),lambda v:v['tracks'][1].update(containerHint='fmp4'),lambda v:v['tracks'][0].update(source=dict(segments=[])),lambda v:v['tracks'][1].update(source=dict(resourceId='different')),lambda v:v['tracks'][1].update(codecHint='opus'),lambda v:v['tracks'][0].update(codecHint='av1')]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
    def test_shared_hevc_mp4_requires_exact_capability_and_preserves_unstarted_state(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity=dict(algorithm='sha256'))]
        for t in value['tracks']:t.update(containerHint='fmp4-muxed',source=dict(resourceId='mux'),codecHint='hevc' if t['kind']=='video' else 'aac-lc')
        hevc={};mp4=dict(mode='growing-muxed-fmp4-h264-aac-lc',hevc=hevc)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',profiles=['separate-fmp4-hevc-aac-lc','segmented-fmp4-hevc-aac-lc'],integrity=dict(algorithm='sha256'),muxedPlayback=dict(fmp4=mp4)))
        for mode in (None,'segmented-fmp4-hevc-aac-lc','separate-fmp4-hevc-aac-lc','growing-muxed-fmp4-h264-aac-lc'):
            hevc.clear()
            if mode:hevc['mode']=mode
            preview=V2PreviewSession(client,'/unused')
            with self.assertRaisesRegex(RuntimeError,'HEVC'):preview.publish(value)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        hevc['mode']='growing-muxed-fmp4-hevc-aac-lc';V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v['resources'][0].pop('integrity'),lambda v:v['tracks'][1].update(codecHint='opus'),lambda v:v['tracks'][0].update(source=dict(resourceId='other')),lambda v:v['tracks'][1].update(containerHint='fmp4'),lambda v:v['tracks'][0].update(initializationResourceId='mux')]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        value['tracks'][0]['codecHint']='h264';mp4.pop('hevc');V2PreviewSession(client,'/unused').publish(value)

    def test_shared_av1_mp4_requires_exact_capability_and_preserves_unstarted_state(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity=dict(algorithm='sha256'))]
        for t in value['tracks']:t.update(containerHint='fmp4-muxed',source=dict(resourceId='mux'),codecHint='av1' if t['kind']=='video' else 'aac-lc')
        av1={};mp4=dict(mode='growing-muxed-fmp4-h264-aac-lc',hevc=dict(mode='growing-muxed-fmp4-hevc-aac-lc'),av1=av1)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',profiles=['separate-fmp4-av1-aac-lc','segmented-fmp4-av1-aac-lc'],integrity=dict(algorithm='sha256'),muxedPlayback=dict(fmp4=mp4)))
        for mode in (None,'segmented-fmp4-av1-aac-lc','separate-fmp4-av1-aac-lc','growing-muxed-fmp4-h264-aac-lc','growing-muxed-fmp4-hevc-aac-lc','growing-muxed-webm-av1-opus'):
            av1.clear()
            if mode:av1['mode']=mode
            preview=V2PreviewSession(client,'/unused')
            with self.assertRaisesRegex(RuntimeError,'AV1'):preview.publish(value)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        av1['mode']='growing-muxed-fmp4-av1-aac-lc';V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v['resources'][0].pop('integrity'),lambda v:v['tracks'][1].update(codecHint='opus'),lambda v:v['tracks'][0].update(source=dict(resourceId='other')),lambda v:v['tracks'][1].update(containerHint='fmp4'),lambda v:v['tracks'][0].update(initializationResourceId='mux')]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        value['tracks'][0]['codecHint']='h264';mp4.pop('av1');V2PreviewSession(client,'/unused').publish(value)

    def test_shared_vp9_mp4_requires_exact_capability_and_preserves_unstarted_state(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity=dict(algorithm='sha256'))]
        for t in value['tracks']:t.update(containerHint='fmp4-muxed',source=dict(resourceId='mux'),codecHint='vp9' if t['kind']=='video' else 'aac-lc')
        vp9={};mp4=dict(mode='growing-muxed-fmp4-h264-aac-lc',hevc=dict(mode='growing-muxed-fmp4-hevc-aac-lc'),av1=dict(mode='growing-muxed-fmp4-av1-aac-lc'),vp9=vp9)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',profiles=['separate-fmp4-vp9-aac-lc','segmented-fmp4-vp9-aac-lc'],integrity=dict(algorithm='sha256'),muxedPlayback=dict(fmp4=mp4)))
        for mode in (None,'segmented-fmp4-vp9-aac-lc','separate-fmp4-vp9-aac-lc','growing-muxed-fmp4-h264-aac-lc','growing-muxed-fmp4-hevc-aac-lc','growing-muxed-fmp4-av1-aac-lc','growing-muxed-webm-vp9-opus'):
            vp9.clear()
            if mode:vp9['mode']=mode
            preview=V2PreviewSession(client,'/unused')
            with self.assertRaisesRegex(RuntimeError,'VP9'):preview.publish(value)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        vp9['mode']='growing-muxed-fmp4-vp9-aac-lc';V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v['resources'][0].pop('integrity'),lambda v:v['tracks'][1].update(codecHint='opus'),lambda v:v['tracks'][0].update(source=dict(resourceId='other')),lambda v:v['tracks'][1].update(containerHint='fmp4'),lambda v:v['tracks'][0].update(initializationResourceId='mux')]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        value['tracks'][0]['codecHint']='h264';mp4.pop('vp9');V2PreviewSession(client,'/unused').publish(value)

    def test_shared_mp4_opus_requires_exact_pair_and_preserves_legacy_aac(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity=dict(algorithm='sha256'))]
        for t in value['tracks']:t.update(containerHint='fmp4-muxed',source=dict(resourceId='mux'),codecHint='h264' if t['kind']=='video' else 'opus')
        opus=dict(mode='growing-muxed-fmp4-opus',profiles=[])
        mp4=dict(mode='growing-muxed-fmp4-h264-aac-lc',hevc=dict(mode='growing-muxed-fmp4-hevc-aac-lc'),av1=dict(mode='growing-muxed-fmp4-av1-aac-lc'),vp9=dict(mode='growing-muxed-fmp4-vp9-aac-lc'),opus=opus)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',profiles=['separate-fmp4-h264-opus'],integrity=dict(algorithm='sha256'),muxedPlayback=dict(fmp4=mp4,webm=dict(mode='growing-muxed-webm-vp9-opus'))))
        for video in ('h264','hevc','av1','vp9'):
            value['tracks'][0]['codecHint']=video
            pair='growing-muxed-fmp4-'+video+'-opus'
            for mode,profiles in [('growing-muxed-fmp4-opus',[]),('separate-fmp4-h264-opus',[pair]),('growing-muxed-webm-vp9-opus',[pair]),('growing-muxed-fmp4-opus',['growing-muxed-fmp4-vp8-opus'])]:
                opus.update(mode=mode,profiles=profiles);preview=V2PreviewSession(client,'/unused')
                with self.assertRaisesRegex(RuntimeError,'Opus'):preview.publish(value)
                self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
            opus.update(mode='growing-muxed-fmp4-opus',profiles=[pair]);V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v['tracks'][0].update(codecHint=''),lambda v:v['tracks'][0].pop('codecHint'),lambda v:v['tracks'][1].update(codecHint='vorbis'),lambda v:v['resources'][0].pop('integrity'),lambda v:v['tracks'][1].update(source=dict(resourceId='other'))]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        # The new child mode must work without claiming AAC siblings, while the old default stays AAC.
        saved=copy.deepcopy(mp4);mp4.clear();mp4['opus']=opus;V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        mp4.clear();mp4.update(saved);value['tracks'][0]['codecHint']='h264';value['tracks'][1]['codecHint']='aac-lc';mp4.pop('opus')
        V2PreviewSession(client,'/unused').publish(value)

    def test_growing_ts_requires_its_own_capability_and_shared_scalar_views(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity=dict(algorithm='sha256'))]
        for t in value['tracks']:t.update(containerHint='mpegts-growing',source=dict(resourceId='mux'),codecHint='h264' if t['kind']=='video' else 'aac-lc')
        growing={}
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),segmentedPlayback=dict(mpegts=dict(mode='segmented-mpegts-h264-aac-lc',muxed=dict(mode='segmented-muxed-mpegts-h264-aac-lc'),growing=growing))))
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'growing MPEG-TS'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        growing['mode']='growing-muxed-mpegts-h264-aac-lc';V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v.update(segmentCatalog=[]),lambda v:v['resources'][0].pop('integrity'),lambda v:v['tracks'][0].update(initializationResourceId='mux'),lambda v:v['tracks'][1].update(containerHint='mpegts-muxed'),lambda v:v['tracks'][0].update(source=dict(segments=[])),lambda v:v['tracks'][1].update(source=dict(resourceId='different')),lambda v:v['tracks'][1].update(codecHint='opus'),lambda v:v['tracks'][0].update(codecHint='av1')]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
    def test_muxed_ts_does_not_reuse_separate_ts_or_fmp4_negotiation(self):
        client=Client();value=snapshot();value['resources']=[dict(id='mux',integrity={})]
        for t in value['tracks']:t.update(containerHint='mpegts-muxed',source=dict(segments=[]),codecHint='h264' if t['kind']=='video' else 'aac-lc')
        mux={}
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc',mpegts=dict(mode='segmented-mpegts-h264-aac-lc',muxed=mux))))
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'muxed MPEG-TS'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        mux.update(mode='segmented-muxed-mpegts-h264-aac-lc');V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        value['segmentCatalog']=[]
        with self.assertRaisesRegex(RuntimeError,'paged muxed'):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls);mux['catalog']=dict(mode='paged-muxed-mpegts-v1');V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v['resources'][0].pop('integrity'),lambda v:v['tracks'][0].update(containerHint='mpegts'),lambda v:v['tracks'][1].update(codecHint='opus'),lambda v:v['tracks'][0].update(codecHint='av1')]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertIsNone(preview.last);self.assertFalse(preview.uncertain);self.assertFalse(client.calls)
    def test_mpegts_negotiation_is_separate_and_requires_integrity(self):
        client=Client();value=snapshot();value['resources']=[dict(id='v',integrity={}),dict(id='a',integrity={})]
        for t in value['tracks']:t.update(containerHint='mpegts',source=dict(segments=[]),codecHint='h264' if t['kind']=='video' else 'aac-lc')
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'MPEG-TS'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last)
        ts=dict(mode='segmented-mpegts-h264-aac-lc')
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',integrity=dict(algorithm='sha256'),segmentedPlayback=dict(mpegts=ts)))
        V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for change in [lambda v:v['resources'][0].pop('integrity'),lambda v:v['tracks'][0].update(containerHint='webm'),lambda v:v['tracks'][1].update(codecHint='opus'),lambda v:v['tracks'][0].update(codecHint='av1')]:
            bad=copy.deepcopy(value);change(bad);preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertIsNone(preview.last);self.assertFalse(preview.uncertain);self.assertFalse(client.calls)
        value['segmentCatalog']=[]
        with self.assertRaisesRegex(RuntimeError,'paged MPEG-TS'):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls);ts['catalog']=dict(mode='paged-mpegts-v1');V2PreviewSession(client,'/unused').publish(value)
    def test_webm_requires_its_own_codec_and_catalog_capabilities(self):
        client=Client();value=snapshot()
        for t in value['tracks']:t.update(containerHint='webm',source=dict(segments=[]),codecHint='vp9' if t['kind']=='video' else 'opus')
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'WebM'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        webm=dict(mode='segmented-webm-vp9-opus',profiles=['segmented-webm-vp9-opus'])
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(webm=webm)))
        preview=V2PreviewSession(client,'/unused');preview.publish(value);self.assertTrue(preview.started);client.calls.clear()
        value['segmentCatalog']=[];preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'catalog'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last)
        webm['catalog']=dict(mode='paged-webm-v1');V2PreviewSession(client,'/unused').publish(value);client.calls.clear()
        for field,setting in [('codecHint','av1'),('containerHint','fmp4')]:
            bad=copy.deepcopy(value);bad['tracks'][0][field]=setting;preview=V2PreviewSession(client,'/unused')
            with self.assertRaises(RuntimeError):preview.publish(bad)
            self.assertIsNone(preview.last);self.assertFalse(preview.uncertain);self.assertFalse(client.calls)
        bad=copy.deepcopy(value);bad['tracks'][1]['codecHint']='vorbis'
        with self.assertRaisesRegex(RuntimeError,'WebM'):V2PreviewSession(client,'/unused').publish(bad)
        self.assertFalse(client.calls)
    def test_catalog_requires_separate_capability_before_mutating_state(self):
        client=Client();preview=V2PreviewSession(client,'/unused');value=snapshot();value['segmentCatalog']=[]
        with self.assertRaisesRegex(RuntimeError,'catalog'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
    def test_catalog_capability_forwards_root_without_reading_pages(self):
        client=Client();client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc',catalog=dict(mode='paged-fmp4-v1'))))
        value=snapshot();value['segmentCatalog']=[dict(id='p',name='does-not-exist.json',length='1',sha256='0'*64)]
        preview=V2PreviewSession(client,'/unused');preview.publish(value)
        self.assertEqual(client.calls[0][1]['segmentCatalog'],value['segmentCatalog']);self.assertTrue(preview.started)
    def test_missing_catalog_page_start_is_known_waiting_not_uncertain_start(self):
        client=Client();client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc',catalog=dict(mode='paged-fmp4-v1'))))
        client.start=lambda *args,**kw:(_ for _ in ()).throw(ApiError(dict(code='waiting-index',error='not published')))
        value=snapshot();value['segmentCatalog']=[];preview=V2PreviewSession(client,'/unused')
        self.assertEqual(preview.publish(value)['state'],'waiting-index');self.assertFalse(preview.started);self.assertFalse(preview.uncertain)
        self.assertTrue(preview.close()['released'])
    def test_failed_catalog_update_retains_last_accepted_revision(self):
        client=Client();client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc',catalog=dict(mode='paged-fmp4-v1'))))
        value=snapshot();value['segmentCatalog']=[];preview=V2PreviewSession(client,'/unused');preview.publish(value)
        following=copy.deepcopy(value);following['revision']=str(int(value['revision'])+1)
        client.update=lambda *args,**kw:(_ for _ in ()).throw(ApiError(dict(code='waiting-index',error='not published')))
        with self.assertRaises(ApiError):preview.publish(following)
        self.assertEqual(preview.last,value);self.assertTrue(preview.started);self.assertFalse(preview.uncertain)
    def test_segments_require_playback_capability_not_diagnostic_probe(self):
        client=Client();preview=V2PreviewSession(client,'/unused');value=snapshot()
        value['tracks'][0]['source']=dict(segments=[])
        with self.assertRaisesRegex(RuntimeError,'segment'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,segmentProbeVersion=1,
                                    schema2Playback=dict(mode='separate-fmp4-h264-aac-lc'))
        with self.assertRaisesRegex(RuntimeError,'segment'):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
    def test_segment_playback_capability_admits_segment_session(self):
        client=Client();client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc')))
        value=snapshot();value['tracks'][0]['source']=dict(segments=[])
        preview=V2PreviewSession(client,'/unused');preview.publish(value);self.assertEqual(client.calls[0][0],'start')
    def test_segmented_hevc_requires_explicit_profile(self):
        client=Client();client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc')))
        value=snapshot();value['tracks'][0].update(codecHint='hevc',source=dict(segments=[]))
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'HEVC'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc',profiles=['segmented-fmp4-hevc-aac-lc'])))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(client.calls[0][0],'start')
    def test_segmented_av1_requires_explicit_profile(self):
        client=Client();client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc',profiles=['segmented-fmp4-hevc-aac-lc'])))
        value=snapshot();value['tracks'][0].update(codecHint='av1',source=dict(segments=[]))
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'AV1'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc',profiles=['segmented-fmp4-av1-aac-lc'])))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(client.calls[0][0],'start')
    def test_segmented_vp9_requires_exact_audio_pair(self):
        client=Client();client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc',profiles=['segmented-fmp4-av1-aac-lc'])))
        value=snapshot();value['tracks'][0].update(codecHint='vp9',source=dict(segments=[]))
        with self.assertRaisesRegex(RuntimeError,'VP9'):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc',profiles=['segmented-fmp4-vp9-aac-lc'])))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(client.calls[-1][0],'start');client.calls.clear()
        value['tracks'][1].update(codecHint='opus',source=dict(segments=[]))
        with self.assertRaisesRegex(RuntimeError,'VP9/opus'):V2PreviewSession(client,'/unused').publish(value)
        self.assertFalse(client.calls)
        client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc',profiles=['segmented-fmp4-vp9-opus'])))
        V2PreviewSession(client,'/unused').publish(value);self.assertEqual(client.calls[-1][0],'start')
    def test_segmented_opus_is_not_implied_by_h264_support(self):
        client=Client();client.request=lambda _:dict(playbackSchemaVersions=[1,2],readerLeaseProtocol=1,
            schema2Playback=dict(mode='separate-fmp4-h264-aac-lc',segmentedPlayback=dict(mode='segmented-fmp4-h264-aac-lc')))
        value=snapshot();value['tracks'][0].update(codecHint='h264',source=dict(segments=[]));value['tracks'][1].update(codecHint='opus',source=dict(segments=[]))
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaisesRegex(RuntimeError,'Opus'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
    def test_integrity_requires_player_capability_before_start(self):
        client=Client();preview=V2PreviewSession(client,'/unused');value=snapshot()
        value['resources']=[dict(integrity=dict(algorithm='sha256',blocks=[]))]
        with self.assertRaisesRegex(RuntimeError,'SHA-256'):preview.publish(value)
        self.assertFalse(client.calls);self.assertIsNone(preview.last);self.assertFalse(preview.uncertain)
    def test_canonical_exact_counters(self):
        self.assertEqual(counter('18446744073709551615'),2**64-1)
        for value in (True,1,1.0,'01','0','+1','1.0','１２','18446744073709551616',''):
            with self.subTest(value=value),self.assertRaises(ValueError):counter(value)
    def test_old_capabilities_rejected(self):
        client=Client();client.request=lambda _:dict(playbackSchemaVersions=[1],readerLeaseProtocol=1)
        with self.assertRaises(RuntimeError):V2PreviewSession(client,'/unused')
    def test_initialization_wait_does_not_open_or_probe(self):
        client=Client();preview=V2PreviewSession(client,'/unused')
        self.assertEqual(preview.publish(snapshot(False))['state'],'waiting-initialization');self.assertEqual(client.calls,[])
        self.assertTrue(preview.close()['released']);self.assertEqual(client.calls,[])
    def test_native_initialization_wait_can_retry_same_revision(self):
        client=Client();start=client.start
        client.start=lambda *a,**kw:(_ for _ in ()).throw(ApiError(dict(code='waiting_initialization')))
        preview=V2PreviewSession(client,'/unused');self.assertEqual(preview.publish(snapshot())['state'],'waiting-initialization');self.assertTrue(preview.status()['released'])
        client.start=start;preview.publish(snapshot());self.assertTrue(preview.started)
    def test_lost_start_never_proves_release(self):
        client=Client();client.start=lambda *a,**kw:(_ for _ in ()).throw(TimeoutError('Lost reply'))
        preview=V2PreviewSession(client,'/unused')
        with self.assertRaises(TimeoutError):preview.publish(snapshot())
        self.assertFalse(preview.status()['released']);self.assertFalse(preview.close()['released'])
    def test_readers_guard_every_mutation_and_release(self):
        client=Client();preview=V2PreviewSession(client,'/unused');value=snapshot();preview.publish(value);preview.heartbeat();preview.status()
        value['revision']=str(int(value['revision'])+1);preview.publish(value);self.assertTrue(preview.close()['released']);self.assertTrue(preview.close()['released'])
        self.assertEqual([x[0] for x in client.calls],['start','heartbeat','status','update','release-reader','forget-reader'])
        self.assertEqual(client.calls[0][1]['generation'],'18446744073709551615');self.assertTrue(client.calls[0][2]['track_reader'])
        self.assertEqual(client.calls[1][2]['readerId'],'c'*32);self.assertEqual(client.calls[3][2]['reader_id'],'c'*32)
    def test_false_release_never_forgets_and_can_retry(self):
        client=Client();client.released=False;preview=V2PreviewSession(client,'/unused');preview.publish(snapshot())
        self.assertFalse(preview.close()['released']);self.assertNotIn('forget-reader',[x[0] for x in client.calls])
        client.released=True;self.assertTrue(preview.close()['released'])
    def test_writer_incarnation_and_revision_conflicts(self):
        client=Client();preview=V2PreviewSession(client,'/unused');value=snapshot();preview.publish(value)
        for field in ('generation','revision','writer'):
            other=copy.deepcopy(value)
            if field=='writer':other[field]['instanceId']='d'*32
            else:other[field]='1'
            with self.subTest(field=field),self.assertRaises(ValueError):preview.publish(other)
        other=copy.deepcopy(value);other['tracks'][0]['initializationReady']=False
        with self.assertRaises(ValueError):preview.publish(other)
        self.assertEqual(len(client.calls),1)
    def test_repeated_publication_is_heartbeat_and_caller_copy_isolated(self):
        client=Client();preview=V2PreviewSession(client,'/unused');value=snapshot();preview.publish(value);preview.publish(value)
        value['revision']='9007199254740994';self.assertEqual(preview.last['revision'],'9007199254740993');self.assertEqual(client.calls[-1][0],'heartbeat')
    def test_idempotent_recovered_start_advances_older_revision(self):
        client=Client();start=client.start
        client.start=lambda value,**options:dict(start(value,**options),revision=str(int(value['revision'])-1))
        preview=V2PreviewSession(client,'/unused');preview.publish(snapshot());self.assertEqual(client.calls[-1][0],'update')
    def test_complete_update_uses_complete_action(self):
        client=Client();preview=V2PreviewSession(client,'/unused');value=snapshot();preview.publish(value)
        value['revision']=str(int(value['revision'])+1);value['writer']['state']='complete';preview.publish(value)
        self.assertTrue(client.calls[-1][2]['complete']);preview.heartbeat();self.assertEqual(client.calls[-1][0],'status')
    def test_cancel_detaches_reader_and_never_changes_downloader(self):
        client=Client();preview=V2PreviewSession(client,'/unused');value=snapshot();preview.publish(value)
        value['revision']=str(int(value['revision'])+1);value['writer']['state']='cancelled';self.assertTrue(preview.publish(value)['released'])
        self.assertEqual([x[0] for x in client.calls],['start','release-reader','forget-reader'])
        with self.assertRaises(RuntimeError):preview.publish(value)

if __name__=='__main__':unittest.main()
