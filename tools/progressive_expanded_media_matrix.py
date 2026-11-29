#!/usr/bin/env python3
"""Freeze/verify FX-02 test definitions; does not run players or grant capabilities."""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT/'docs/ProgressiveExpandedMediaMatrix-2026-11-22.json'
MD_PATH = JSON_PATH.with_suffix('.md')
EDITIONS = ('linux-qt', 'windows-qt', 'windows-classic')
BASE_PATH = 'docs/ProgressiveRequiredMediaMatrix.json'
SPEC_PATH = 'docs/foxicmp-expansion-spec-20261122-ru.md'
FROZEN_CASES = 619
FROZEN_DEFINITION_SHA256 = '21b366278395c6aacd64078f12c2c60e1a9b048c103be4eb0064425a7046d7b0'
GATES = ['confirmed-io','packet-copy','decode-reference','incomplete-playback',
         'timeline-controls','lifecycle','negative-cases','resource-bounds']
GROUPS = {'FMP4':'Фрагментированный MP4', 'MP4':'Обычный MP4', 'MOV':'QuickTime MOV',
          'WEBM':'WebM', 'MKV':'Matroska', 'TS':'MPEG-TS', 'M4A':'M4A AAC / MP4 audio',
          'ADTS':'ADTS AAC', 'MP3':'MPEG audio', 'OGG':'Ogg Opus/Vorbis',
          'FLAC':'FLAC', 'WAVE':'WAV/RF64', 'AC3':'AC-3/E-AC-3', 'LEGACY':'Локальные AVI/FLV/MPEG',
          'SEGMENTS':'Конечные локальные HLS/DASH segments', 'VARIANTS':'Отдельные временные/структурные профили',
          'NEGATIVE':'Отрицательные и waiting-контроли'}


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def file_sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def video_catalog():
    v = {}
    # Levels are explicit acceptance targets, not claims about existing binaries.
    for id,codec,profile,level,bits,fps in [
        ('AVC8','h264','High','4.1',8,'25/1'),
        ('AVCBASE','h264','Baseline','3.1',8,'30/1'),
        ('AVCMAIN','h264','Main','3.1',8,'30/1'),
        ('HEVC8','hevc','Main','4.0',8,'25/1'),
        ('HEVC10','hevc','Main10','4.0',10,'30000/1001'),
        ('VP8','vp8','bitstream-version-0',None,8,'30/1'),
        ('VP9P0','vp9','0','3.1',8,'25/1'),
        ('VP9P2','vp9','2','3.1',10,'30000/1001'),
        ('AV18','av1','Main','3.1',8,'25/1'),
        ('AV110','av1','Main','3.1',10,'30000/1001'),
        ('MP2V','mpeg2video','Main','Main',8,'25/1'),
        ('MP4V','mpeg4-part2','Advanced-Simple','5',8,'25/1')]:
        v[id] = dict(codec=codec,profile=profile,level=level,
            levelMeaning='codec-does-not-define-a-level' if level is None else
                'binding-metadata-and-level-constraints; VP9 does not signal a level in each coded frame' if codec=='vp9' else 'explicit-coded-level',
            bitDepth=bits,chroma='4:2:0',frameRate=fps,cadence='CFR',bFrames=0,
            width=720 if codec=='mpeg2video' else 320,height=576 if codec=='mpeg2video' else 180,
            tier='Main' if codec=='hevc' else '0' if codec=='av1' else None)
    return v


def audio_catalog():
    a = {}
    def add(id,codec,rate,channels,profile,**extra):
        layout={1:'mono',2:'stereo',6:'5.1',8:'7.1'}[channels]
        a[id]=dict(codec=codec,profile=profile,level=None,levelMeaning='not-applicable-to-this-audio-profile',
            sampleRate=rate,channels=channels,channelLayout=layout,
            encodedBitDepth=None,encodedBitDepthMeaning='perceptual codec has no fixed PCM bit depth',
            decodedPcm='sample frames at declared output rate/layout; report actual decoder format',**extra)
    for rate in (44100,48000):
        for channels in (1,2):
            add(f'AAC{rate}-{channels}','aac-lc',rate,channels,'AAC-LC',audioObjectType=2,coreSampleRate=rate,coreChannels=channels,packetSamples=1024)
            add(f'HE{rate}-{channels}','he-aac',rate,channels,'HE-AACv1',audioObjectType=5,coreSampleRate=rate//2,coreChannels=channels,packetSamples=2048,sbr=True,ps=False)
        add(f'PS{rate}-2','he-aac',rate,2,'HE-AACv2',audioObjectType=29,coreSampleRate=rate//2,coreChannels=1,packetSamples=2048,sbr=True,ps=True)
    for channels in (6,8):
        add(f'AAC48000-{channels}','aac-lc',48000,channels,'AAC-LC',audioObjectType=2,coreSampleRate=48000,coreChannels=channels,packetSamples=1024,channelDescription='explicit ASC/PCE checked against decoded channel layout')
    for channels in (1,2,6,8):
        add(f'OPUS{channels}','opus',48000,channels,'Opus',packetSamples=960,preSkip=312,
            mappingFamily=0 if channels<=2 else 1,channelDescription='RFC 7845 family layout; preserve encoded mapping, no implicit downmix')
    for rate,channels in [(44100,1),(44100,2),(48000,1),(48000,2),(96000,1),(96000,2),(48000,6),(48000,8)]:
        add(f'VORBIS{rate}-{channels}','vorbis',rate,channels,'Vorbis-I',blockSizes=[512,2048],floorType=1,channelDescription='Vorbis channel order, explicit decoder layout')
    for rate in (44100,48000,88200,96000):
        for channels in ((1,2,6,8) if rate==48000 else (1,2)):
            for bits in (16,24):
                id=f'FLAC{rate}-{channels}-{bits}';add(id,'flac',rate,channels,'FLAC',blockSamples=4096)
                a[id].update(encodedBitDepth=bits,encodedBitDepthMeaning='STREAMINFO bits-per-sample',decodedPcm='exact signed integer samples, layout and rate')
    for version,rates in [('1',(32000,44100,48000)),('2',(16000,22050,24000)),('2.5',(8000,11025,12000))]:
        for rate in rates:
            for channels in (1,2):
                add(f'MP3-{version}-{rate}-{channels}','mp3',rate,channels,'MPEG-'+version+'-Layer-III',mpegVersion=version,packetSamples=1152 if version=='1' else 576,bitrateKbps=128 if version=='1' else 64)
    for layer,rate in [(1,48000),(2,44100),(2,48000)]:
        add(f'MP{layer}-{rate}-2',f'mp{layer}',rate,2,f'MPEG-1-Layer-{layer}',mpegVersion='1',packetSamples=384 if layer==1 else 1152,bitrateKbps=192)
    for codec in ('ac3','eac3'):
        for rate in (32000,44100,48000):
            for channels in ((1,2,6) if codec=='ac3' else (1,2,6,8)):
                add(f'{codec.upper()}{rate}-{channels}',codec,rate,channels,'AC-3' if codec=='ac3' else 'E-AC-3',packetSamples=1536,
                    substreams='independent-plus-dependent' if channels==8 else 'independent',lfe=channels>=6)
    for fmt,bits in [('u8',8),('s16le',16),('s24le',24),('s32le',32),('f32le',32),('f64le',64)]:
        for rate,channels in [(44100,1),(44100,2),(48000,1),(48000,2),(96000,1),(96000,2),(48000,6),(48000,8)]:
            id=f'PCM-{fmt}-{rate}-{channels}';add(id,'pcm-'+fmt,rate,channels,'IEEE-float' if fmt.startswith('f') else 'integer-PCM')
            a[id].update(encodedBitDepth=bits,encodedBitDepthMeaning='container/valid bits equal for this row',
                blockAlign=bits//8*channels,channelMask={1:'0x4',2:'0x3',6:'0x3f',8:'0x63f'}[channels],decodedPcm='exact sample count/rate/layout; lossless integer or IEEE value reference')
    return a


V_BINDINGS = {
 'mp4':dict(h264='avc1',hevc='hvc1',av1='av01',vp9='vp09',**{'mpeg4-part2':'mp4v'}),
 'fmp4':dict(h264='avc1',hevc='hvc1',av1='av01',vp9='vp09'),
 'mov':dict(h264='avc1',hevc='hvc1',**{'mpeg4-part2':'mp4v'}),
 'webm':dict(vp8='V_VP8',vp9='V_VP9',av1='V_AV1'),
 'matroska':dict(h264='V_MPEG4/ISO/AVC',hevc='V_MPEGH/ISO/HEVC',vp9='V_VP9',av1='V_AV1',mpeg2video='V_MPEG2',**{'mpeg4-part2':'V_MPEG4/ISO/ASP'}),
 'mpegts':dict(h264='0x1b',hevc='0x24',mpeg2video='0x02'),
 'avi':dict(h264='H264',**{'mpeg4-part2':'XVID'}), 'flv':dict(h264='VideoCodecID=7')}
A_BINDINGS = {
 'mp4':{'aac-lc':'mp4a','he-aac':'mp4a','opus':'Opus','flac':'fLaC','mp3':'mp4a/OTI=0x6b','ac3':'ac-3','eac3':'ec-3'},
 'fmp4':{'aac-lc':'mp4a','he-aac':'mp4a','opus':'Opus','flac':'fLaC'},
 'mov':{'aac-lc':'mp4a'}, 'webm':{'opus':'A_OPUS','vorbis':'A_VORBIS'},
 'matroska':{'aac-lc':'A_AAC','he-aac':'A_AAC','opus':'A_OPUS','vorbis':'A_VORBIS','flac':'A_FLAC','ac3':'A_AC3','eac3':'A_EAC3','mp3':'A_MPEG/L3','mp1':'A_MPEG/L1','mp2':'A_MPEG/L2','pcm-s16le':'A_PCM/INT/LIT'},
 'mpegts':{'mp1':'0x03/MPEG-1-Layer-I','mp2':'0x03/MPEG-1-Layer-II','aac-lc':'0x0f/ADTS','he-aac':'0x0f/ADTS+SBR-or-PS','ac3':'0x06+AC-3-descriptor','eac3':'0x06+E-AC-3-descriptor'},
 'avi':{'mp3':'WAVE_FORMAT_MPEGLAYER3','pcm-s16le':'WAVE_FORMAT_PCM'},
 'flv':{'aac-lc':'SoundFormat=10','mp3':'SoundFormat=2'},
 'ogg':{'opus':'OpusHead','vorbis':'identification-comment-setup'},
 'adts':{'aac-lc':'ADTS/MPEG4/AAC-LC','he-aac':'ADTS LC-core + inband SBR/PS'},
 'flac':{'flac':'fLaC/STREAMINFO'}, 'mp3':{'mp3':'MPEG-syncword/Layer-III'}}


def definitions():
    video,audio=video_catalog(),audio_catalog();rows=[]
    base=json.loads((ROOT/BASE_PATH).read_text());known={p['id']:p for p in base['existingProfiles']}
    def add(id,group,container,v=None,a=None,topology='muxed-av',index='head-index',features=(),owner='P02.C148.01',priority='P0',candidate=None):
        row=dict(id=id,group=group,container=container,videoProfile=v,audioProfile=a,topology=topology,indexLayout=index,
            features=list(dict.fromkeys(list(features)+(['layout-preservation','explicit-stereo-downmix-control'] if a and audio[a]['channels']>2 else []))),priority=priority,workOwners=[owner],expected={'outcome':'progressive-playback','minimumPlayingBeforeCompleteSeconds':10,'allGates':GATES},
            timeline={'containerTimebase':'1/1000' if container in ('webm','matroska') else '1/90000' if v else '1/'+str(audio[a]['sampleRate']),
                'audioSampleClock':None if not a else '1/'+str(audio[a]['sampleRate']), 'decoderTimebase':'1/10000000',
                'originPolicy':'shared-presentation-origin; preserve PTS/DTS, codec delay, preroll and trim',
                'rounding':'container timestamps authoritative; per-sample rational conversion, no independent A/V zeroing'},
            bindings={'video':None if v is None else V_BINDINGS[container][video[v]['codec']],
                      'audio':None if a is None else A_BINDINGS.get(container,{}).get(audio[a]['codec'],audio[a]['codec'])},
            processingPath={'target':'native-progressive' if candidate in known and known[candidate]['path']=='native-progressive' else 'progressive-remux',
                'candidateCapability':candidate if candidate in known else None,
                'admission':'candidate only; exact row still needs three-edition evidence',
                'sourceIo':'confirmed-local-ranges-only','transcoding':False},
            fixturePolicy={'source':'local lawful reference fixture; no signed URLs/cookies','duration':'finite 15..60 s except explicit short-track cases','availability':'physically incomplete resources; append confirmed bytes while playing'},
            limitations=['Exact-row acceptance only; no universal codec/container claim','No physical A/V or hardware/HDR qualification'])
        rows.append(row);return row
    vids=['AVC8','HEVC8','HEVC10','VP9P0','VP9P2','AV18','AV110']
    def code(v):return video[v]['codec']
    def native_code(v):return 'mpeg2' if code(v)=='mpeg2video' else code(v)
    # Explicit legal pair sets, not a product of every container/rate/channel.
    for v in vids:
        for a,ac in [('AAC48000-2','aac-lc'),('OPUS2','opus')]:
            for top,token in [('separate-av','separate'),('muxed-av','growing-muxed')]:
                add(f'FMP4-{token}-{v}-{ac}','FMP4','fmp4',v,a,top,'moof-mdat',candidate=f'{token}-fmp4-{code(v)}-{ac}')
            for index in ['head-index','confirmed-tail-index']:
                candidate='growing-tail-mp4-h264-aac-lc' if code(v)=='h264' and ac=='aac-lc' and index.startswith('confirmed') else 'growing-muxed-mp4-h264-aac-lc' if code(v)=='h264' and ac=='aac-lc' else None
                add(f'MP4-{v}-{ac}-{index}','MP4','mp4',v,a,index=index,candidate=candidate)
        add(f'FMP4-video-{v}','FMP4','fmp4',v,None,'video-only','moof-mdat',candidate=f'standalone-fmp4-{code(v)}')
    for a,ac in [('AAC48000-2','aac-lc'),('OPUS2','opus'),('FLAC48000-2-24','flac')]:
        add(f'FMP4-audio-{a}','FMP4','fmp4',None,a,'audio-only','moof-mdat',owner='P04.C210.04',candidate=f'standalone-fmp4-{ac}')
    for v in ['AVC8','HEVC8','HEVC10','MP4V']:
        for index in ['head-index','confirmed-tail-index']:
            for audio_on in [False,True]:
                add(f'MOV-{v}-{int(audio_on)}-{index}','MOV','mov',v,'AAC48000-2' if audio_on else None,'muxed-av' if audio_on else 'video-only',index,owner='P02.C148.01',priority='P1',candidate='growing-indexed-mov-aac-lc' if audio_on else 'growing-indexed-mov-video')
    for v in ['VP8','VP9P0','VP9P2','AV18','AV110']:
        for a,ac in [('OPUS2','opus'),('VORBIS48000-2','vorbis')]:
            for top,token in [('separate-av','separate'),('muxed-av','growing-muxed')]:
                for index in ['finite-clusters','unknown-clusters']:
                    add(f'WEBM-{v}-{ac}-{token}-{index}','WEBM','webm',v,a,top,index,candidate=f'{token}-webm-{code(v)}-{ac}')
        add(f'WEBM-video-{v}','WEBM','webm',v,None,'video-only','finite-clusters',candidate=f'standalone-webm-{code(v)}')
    mkv_audio=['AAC48000-2','OPUS2','VORBIS48000-2','FLAC48000-2-24','AC348000-2','EAC348000-2']
    for v in vids:
        for a in mkv_audio:
            for index in ['finite-clusters','unknown-clusters']:
                add(f'MKV-{v}-{a}-{index}','MKV','matroska',v,a,index=index,owner='P04.C210.04',candidate=f'growing-matroska-{code(v)}-{audio[a]["codec"]}')
        add(f'MKV-video-{v}','MKV','matroska',v,None,'video-only','finite-clusters',candidate=f'growing-matroska-{code(v)}-video')
    for v,a in [('AVC8','HE48000-2'),('HEVC8','HE48000-2'),('AVC8','MP3-1-48000-2'),('AVC8','PCM-s16le-48000-2')]:
        add(f'MKV-extra-{v}-{a}','MKV','matroska',v,a,index='finite-clusters',owner='P04.C210.04',candidate=f'growing-matroska-{code(v)}-{audio[a]["codec"]}')
    for v in ['AVC8','HEVC8','HEVC10']:
        for a in ['AAC48000-2','HE48000-2','PS48000-2','AC348000-2','EAC348000-2']:
            add(f'TS-{v}-{a}','TS','mpegts',v,a,index='inline-PAT-PMT-PES',candidate=f'growing-mpegts-{code(v)}-{audio[a]["codec"]}',owner='P06.C256.01')
        add(f'TS-video-{v}','TS','mpegts',v,None,'video-only','inline-PAT-PMT-PES',candidate=f'growing-mpegts-{code(v)}-video')
    add('TS-separate-AVC8-AAC','TS','mpegts','AVC8','AAC48000-2','separate-av','inline-PAT-PMT-PES',candidate='growing-separate-mpegts-h264-aac-lc')
    # Audio-only rows. HE-AAC profiles are distinguished by ASC AOT/core clocks.
    for a in list(audio):
        if audio[a]['codec'] in ('aac-lc','he-aac') and audio[a]['channels']<=2:
            for index in ['head-index','confirmed-tail-index']:
                row=add(f'M4A-{a}-{index}','M4A','mp4',None,a,'audio-only',index,owner='P04.C210.01',candidate='standalone-indexed-m4a-aac')
                row['inputExtensions']=['.m4a','.mp4'];row['inputHint']='m4a'
            add(f'ADTS-{a}','ADTS','adts',None,a,'audio-only','ADTS-frame-headers',owner='P04.C211.01',candidate='standalone-adts-aac-lc' if audio[a]['codec']=='aac-lc' else None)
    for a in ['OPUS2','FLAC48000-2-24','MP3-1-48000-2','AC348000-2','EAC348000-2']:
        for index in ['head-index','confirmed-tail-index']:
            add(f'MP4-audio-{a}-{index}','MP4','mp4',None,a,'audio-only',index,owner='P04.C210.04',priority='P1')
    for a in list(audio):
        spec=audio[a];codec=spec['codec']
        if codec=='mp3':
            for mode in ['cbr','vbr-xing-vbri']:
                add(f'MP3-{a}-{mode}','MP3','mp3',None,a,'audio-only',mode,owner='P04.C211.02',candidate='standalone-mp3-indexed' if mode.startswith('vbr') else 'standalone-mp3')
        elif codec in ('opus','vorbis'):
            for index in ['single-logical-stream','chained-logical-streams']:
                add(f'OGG-{a}-{index}','OGG','ogg',None,a,'audio-only',index,owner='P04.C211.03',candidate=f'standalone-ogg-{codec}' if index.startswith('single') else None)
            if spec['channels']<=2 and spec['sampleRate']==48000:
                add(f'WEBM-audio-{a}','WEBM','webm',None,a,'audio-only','finite-clusters',owner='P04.C210.02' if codec=='opus' else 'P04.C210.03',candidate=f'standalone-webm-{codec}')
        elif codec=='flac':
            for index in ['fixed-block','variable-block']:
                add(f'FLAC-{a}-{index}','FLAC','flac',None,a,'audio-only',index,owner='P04.C211.04',candidate='standalone-flac' if index=='fixed-block' else None)
        elif codec.startswith('pcm-'):
            for container in ['wav','rf64']:
                row=add(f'WAVE-{container}-{a}','WAVE',container,None,a,'audio-only','ds64-64bit' if container=='rf64' else 'RIFF-data',owner='P04.C211.05',priority='P1')
                row['bindings']['audio']='WAVE_FORMAT_EXTENSIBLE' if spec['channels']>2 or codec not in ('pcm-u8','pcm-s16le','pcm-s24le') else 'WAVE_FORMAT_PCM'
                row['waveFormat']={'formatTag':'0xfffe' if row['bindings']['audio']=='WAVE_FORMAT_EXTENSIBLE' else '0x0001',
                    'subFormatGuid':('00000003-0000-0010-8000-00aa00389b71' if 'f32' in codec or 'f64' in codec else '00000001-0000-0010-8000-00aa00389b71') if row['bindings']['audio']=='WAVE_FORMAT_EXTENSIBLE' else None,
                    'blockAlign':spec['blockAlign'],'channelMask':spec['channelMask'] if row['bindings']['audio']=='WAVE_FORMAT_EXTENSIBLE' else None,'containerBits':spec['encodedBitDepth'],'validBits':spec['encodedBitDepth']}
        elif codec in ('ac3','eac3'):
            add(f'AC3-{a}','AC3',codec,None,a,'audio-only','syncframe',owner='P04.C211.06',priority='P1',candidate='standalone-'+codec)
    for rate in (44100,48000):
        for channels in (1,2):
            a=f'PCM-s24le-{rate}-{channels}'
            row=add(f'WAVE-extensible-{a}','WAVE','wav',None,a,'audio-only','RIFF-data',features=['WAVEFORMATEXTENSIBLE'],owner='P04.C211.05',priority='P1',candidate='standalone-wav-extensible-pcm24')
            row['bindings']['audio']='WAVE_FORMAT_EXTENSIBLE'
            row['waveFormat']={'formatTag':'0xfffe','subFormatGuid':'00000001-0000-0010-8000-00aa00389b71','blockAlign':audio[a]['blockAlign'],'channelMask':audio[a]['channelMask'],'containerBits':24,'validBits':24}
    # Multichannel is explicit and finite: preserve layout, test an opted-in downmix.
    for container,v,a in [('fmp4','AVC8','AAC48000-6'),('mp4','HEVC10','AAC48000-8'),('webm','VP9P0','OPUS6'),('webm','AV110','OPUS8'),('webm','VP9P0','VORBIS48000-6'),('webm','AV110','VORBIS48000-8'),('matroska','HEVC10','FLAC48000-8-24'),('matroska','AVC8','AC348000-6'),('matroska','HEVC10','EAC348000-8'),('mpegts','AVC8','AC348000-6'),('mpegts','HEVC10','EAC348000-8')]:
        add(f'MULTI-{container}-{v}-{a}','VARIANTS',container,v,a,index='container-native-index',features=['layout-preservation','explicit-stereo-downmix-control'],owner='P04.C211.06')
    # One-factor variants are named rows, not an implicit expansion of every base row.
    variations=[
      ('AVC-baseline30','mp4','AVCBASE','AAC44100-1','head-index',['CFR-30']),
      ('AVC-main30','fmp4','AVCMAIN','AAC48000-2','moof-mdat',['CFR-30']),
      ('AVC-fractional','mp4','AVC8','AAC48000-2','head-index',['CFR-30000/1001']),
      ('AVC-bframes','mp4','AVC8','AAC48000-2','head-index',['B-frames-2','negative-decode-preroll']),
      ('AVC-vfr','mp4','AVC8','AAC44100-2','head-index',['VFR-explicit-durations']),
      ('HEVC8-fractional','mp4','HEVC8','AAC48000-2','confirmed-tail-index',['CFR-30000/1001']),
      ('HEVC10-hev1','fmp4','HEVC10','AAC48000-2','moof-mdat',['sample-entry-hev1']),
      ('AVC-avc3','fmp4','AVC8','AAC48000-2','moof-mdat',['sample-entry-avc3']),
      ('AV1-hidden8','webm','AV18','OPUS2','finite-clusters',['AV1-hidden-show-existing']),
      ('AV1-hidden10','fmp4','AV110','OPUS2','moof-mdat',['AV1-hidden-show-existing']),
      ('VP9-superframe8','webm','VP9P0','OPUS2','finite-clusters',['VP9-superframe','VP9-alt-ref']),
      ('VP9-superframe10','mp4','VP9P2','AAC48000-2','head-index',['VP9-superframe','VP9-alt-ref']),
      ('editlist','mp4','AVC8','AAC48000-2','head-index',['edit-list','AAC-priming-end-padding']),
      ('opus-trim','webm','VP9P0','OPUS2','finite-clusters',['Opus-pre-skip','DiscardPadding','Opus-variable-packet-duration']),
      ('audio-short','fmp4','AVC8','AAC48000-2','moof-mdat',['audio-3s-video-20s','short-audio-confirmed-end']),
      ('audio-leads','matroska','HEVC8','OPUS2','unknown-clusters',['audio-leads-video-100ms','common-origin']),
      ('negative-origin','mp4','AVC8','AAC48000-2','head-index',['negative-preroll','nonzero-origin']),
      ('co64','mp4','HEVC10','AAC48000-2','head-index',['co64','extended-atoms','multiple-mdat']),
      ('large-index','mp4','AVC8','AAC48000-2','confirmed-tail-index',['bounded-large-sample-table','unknown-final-size']),
      ('mkv-xiph','matroska','AVC8','AAC48000-2','finite-clusters',['xiph-lacing']),
      ('mkv-fixed','matroska','HEVC8','OPUS2','finite-clusters',['fixed-lacing']),
      ('mkv-ebml','matroska','HEVC10','OPUS2','unknown-clusters',['ebml-lacing','BlockDuration']),
      ('mkv-state','matroska','HEVC8','OPUS2','unknown-clusters',['CodecState-at-safe-point','late-Cues']),
      ('ts-wrap','mpegts','AVC8','AAC48000-2','inline-PAT-PMT-PES',['PTS-DTS-wrap33']),
      ('ts-discontinuity','mpegts','HEVC8','AAC48000-2','inline-PAT-PMT-PES',['discontinuity','PAT-PMT-program-change'])]
    for container,profiles in [('fmp4',['AVC8','HEVC8','VP9P0','AV18']),('mp4',['HEVC8','VP9P0','AV18']),('mov',['AVC8','HEVC8']),('webm',['VP8','VP9P0','AV18']),('matroska',['AVC8','HEVC10','VP9P2','AV110'])]:
        for v in profiles:
            variations.append((f'{container}-{v}-vfr',container,v,'OPUS2' if container in ('webm','matroska') else 'AAC48000-2','finite-clusters' if container in ('webm','matroska') else 'moof-mdat' if container=='fmp4' else 'head-index',['VFR-explicit-durations']))
    for name,container,v,a,index,features in variations:
        row=add('VAR-'+name,'VARIANTS',container,v,a,index=index,features=features,owner='P06.C255.01')
        if 'CFR-30000/1001' in features:row['videoOverrides']={'frameRate':'30000/1001'}
        if 'B-frames-2' in features:row.setdefault('videoOverrides',{})['bFrames']=2
        if 'VFR-explicit-durations' in features:
            row['videoOverrides']={'cadence':'VFR','frameRate':'25/1','durations':['1/25','1/50','3/50','1/25'],'durationEncoding':'explicit BlockDuration with no DefaultDuration' if container in ('webm','matroska') else 'explicit stts/trun sample durations'}
        if 'sample-entry-hev1' in features:row['bindings']['video']='hev1'
        if 'sample-entry-avc3' in features:row['bindings']['video']='avc3'
        if name.startswith('ts-'):row['workOwners']=['P06.C256.02','P06.C256.03']
    for id,override,features in [
        ('preskip0',{'preSkip':0},['Opus-pre-skip-0']),
        ('preskip65535',{'preSkip':65535},['Opus-pre-skip-65535']),
        ('one-packet',{'preSkip':0,'audibleSamples':960,'packetCount':1},['one-packet-audio','audio-confirmed-end-before-video']),
        ('one-sample',{'preSkip':0,'audibleSamples':1,'discardPaddingSamples':959,'packetCount':1},['one-presentation-sample','audio-confirmed-end-before-video'])]:
        row=add('VAR-opus-'+id,'VARIANTS','webm','VP9P0','OPUS2',index='finite-clusters',features=features,owner='P04.C210.02');row['audioOverrides']=override
    for container,v,a in [('mpegts','MP2V','MP2-48000-2'),('mpegts','AVC8','MP2-48000-2'),('matroska','MP2V','MP2-44100-2'),('matroska','MP4V','MP1-48000-2')]:
        add(f'LOCAL-layer-{container}-{v}-{a}','LEGACY',container,v,a,index='container-native-index',features=['lawful-local-fixture-required','explicit-MPEG-layer'],owner='P04.C211.02',priority='P1')
    # Valid local legacy sources, not an unbounded claim about every AVI/FLV.
    for container,v,a in [('avi','MP4V','MP3-1-48000-2'),('avi','MP4V','PCM-s16le-48000-2'),('avi','AVC8','MP3-1-48000-2'),('avi','AVC8','PCM-s16le-48000-2'),('flv','AVC8','AAC48000-2'),('flv','AVC8','MP3-1-44100-2'),('mpegts','MP2V','AAC48000-2'),('matroska','MP2V','AC348000-2'),('matroska','MP4V','MP3-1-48000-2'),('mp4','MP4V','AAC48000-2')]:
        row=add(f'LOCAL-{container}-{v}-{a}','LEGACY',container,v,a,index='container-native-index',features=['lawful-local-fixture-required'],owner='P04.C238.03',priority='P1')
        row['scope']='conditional-local-fixture; lack of a public service is not a skip of a reproducible local input'
    # Finite local segment catalog, not live or manifest URL fetching.
    for container,pairs in [('fmp4',[('AVC8','AAC48000-2'),('HEVC10','AAC48000-2'),('AV18','AAC48000-2'),('VP9P2','OPUS2')]),('webm',[('VP8','OPUS2'),('VP9P0','OPUS2'),('AV110','OPUS2'),('VP8','VORBIS48000-2'),('VP9P0','VORBIS48000-2'),('AV18','VORBIS48000-2')]),('mpegts',[('AVC8','AAC48000-2'),('HEVC10','AAC48000-2')])]:
        for v,a in pairs:
            for event in ['parallel-gap','new-init-discontinuity']:
                add(f'SEG-{container}-{v}-{a}-{event}','SEGMENTS',container,v,a,'local-init-media-segments','paged-segment-index',features=[event,'DASH-Period-common-clock','no-quadratic-rescan'],owner='P07.C263.02')
    # The old source's twelve reason classes remain separate negative test rows.
    for old in base['negativeCases']:
        row=add('NEG-'+old['id'],'NEGATIVE','mp4','AVC8','AAC48000-2',features=[old['expectedClass']],owner='P15.C334.01')
        row['expected']={'outcome':'waiting' if old['expectedClass'].startswith('waiting-') else 'explicit-error-or-post-download','reasonClass':old['expectedClass'],'successfulEof':False,'apiReasonCodeWorkId':'P14.C327.01'}
    for name,feature in [('webm-h264','invalid-container-codec'),('webm-aac','invalid-container-codec'),('ac3-7.1','invalid-codec-channel-layout'),('mp3-5.1','invalid-codec-channel-layout'),('mp3-mpeg1-16000','invalid-mpeg-version-rate'),('mp4-wrong-sample-entry','sample-entry-codec-mismatch'),('pcm-wrong-block-align','invalid-frame-alignment')]:
        row=add('INVALID-'+name,'NEGATIVE','mp4','AVC8','AAC48000-2',features=[feature],owner='P15.C334.01')
        row['mutation']=name;row['expected']={'outcome':'explicit-error','reasonClass':'unsupported-layout-or-corrupt','successfulEof':False,'apiReasonCodeWorkId':'P14.C327.01'}
        if name=='webm-h264':row.update(container='webm',audioProfile='OPUS2',bindings={'video':'V_MPEG4/ISO/AVC','audio':'A_OPUS'})
        if name=='webm-aac':row.update(container='webm',videoProfile='VP9P0',bindings={'video':'V_VP9','audio':'A_AAC'})
        if name=='ac3-7.1':row.update(container='ac3',videoProfile=None,audioProfile='AC348000-6',audioOverrides={'channels':8,'channelLayout':'7.1','invalidCodedProfileRequest':True},bindings={'video':None,'audio':'AC-3 syncframe'})
        if name=='mp3-5.1':row.update(container='mp3',videoProfile=None,audioProfile='MP3-1-48000-2',audioOverrides={'channels':6,'channelLayout':'5.1','invalidCodedProfileRequest':True},bindings={'video':None,'audio':'MPEG-syncword/Layer-III'})
        if name=='mp3-mpeg1-16000':row.update(container='mp3',videoProfile=None,audioProfile='MP3-1-32000-2',audioOverrides={'sampleRate':16000,'invalidCodedProfileRequest':True},bindings={'video':None,'audio':'MPEG-1/Layer-III invalid sampling-frequency request'})
        if name=='mp4-wrong-sample-entry':row.update(videoProfile='HEVC8',bindings={'video':'avc1','audio':'mp4a'})
        if name=='pcm-wrong-block-align':row.update(container='wav',videoProfile=None,audioProfile='PCM-s24le-48000-2',audioOverrides={'blockAlign':5},bindings={'video':None,'audio':'WAVE_FORMAT_PCM'})
        row['timeline']['containerTimebase']='1/1000' if row['container']=='webm' else '1/'+str(audio[row['audioProfile']]['sampleRate']) if row['videoProfile'] is None else '1/90000'
        row['timeline']['audioSampleClock']='1/'+str(audio[row['audioProfile']]['sampleRate'])
    return video,audio,rows


def expected_definitions_hash(video,audio,rows):
    return digest({'videoProfiles':video,'audioProfiles':audio,'definitions':rows})


def freeze():
    from verify_progressive_media_matrix import source_contracts, digest as contract_digest
    video,audio,rows=definitions();base=json.loads((ROOT/BASE_PATH).read_text());capabilities=source_contracts()
    source_report='docs/ProgressiveM4AValidation-2026-11-18.json';proof=json.loads((ROOT/source_report).read_text())
    inherited_ids={p['id'] for p in base['existingProfiles']}
    for row in rows:
        row['editionResults']={ed:dict(status='NOT_TESTED',exitCode=None,evidence=[],limitation='Exact frozen row has no complete imported runtime/decode proof; capability or related profile is insufficient.') for ed in EDITIONS}
        # Only five exact named M4A cases have complete per-edition ordinary-main,
        # packet/PCM and lifecycle gates. Do not promote the other native cases.
        if row['group']=='M4A':
            a=audio[row['audioProfile']];name=f"{a['sampleRate']}-{a['channels']}-{a['audioObjectType']}-"+('tail' if row['indexLayout'].startswith('confirmed') else 'head')
            for ed in EDITIONS:
                evidence=proof['editions'][ed];matches=[(i,v) for i,v in enumerate(evidence['main']) if v['profile']==name and v['secondsBeforeComplete']>=10]
                native=[i for i,v in enumerate(evidence['native']['realMedia']) if v['profile']==name and v['packetHashAndClockExact']]
                if matches and native and evidence['exitCode']==0 and all(evidence['gates'][g] for g in GATES):
                    row['editionResults'][ed]=dict(status='PASS',exitCode=0,evidence=[dict(path=source_report,sha256=file_sha(source_report),edition=ed,mainIndex=matches[0][0],nativeIndex=native[0],profile=name)],
                        testedPlayerSha256=evidence['playerSha256'],acceptanceScope='historical exact profile, SDK1.107; not a retest of current binaries',latestBuildRetested=False,limitation='Only this exact named M4A case and original report bounds; no other rate/layout/codec inferred.')
    coverage={
        'MP4-fMP4':{'groups':['FMP4','MP4','M4A']},'WebM':{'groups':['WEBM']},'Matroska':{'groups':['MKV']},'MPEG-TS':{'groups':['TS']},'MOV':{'groups':['MOV']},
        'audio-only':{'groups':['M4A','ADTS','MP3','OGG','FLAC','WAVE','AC3']},'conditional-legacy':{'groups':['LEGACY']},'local-VOD-segments':{'groups':['SEGMENTS']},
        '8-10bit':{'videoProfiles':[k for k,v in video.items() if v['codec'] in ('hevc','av1','vp9')]},
        'CFR-VFR-fractional':{'rows':[r['id'] for r in rows if 'VFR-explicit-durations' in r['features'] or 'CFR-30000/1001' in r['features']]},
        'AAC-44100-48000-mono-stereo-SBR-PS':{'rows':[r['id'] for r in rows if r['group']=='M4A']},
        'Opus-48000-trim-short':{'rows':[r['id'] for r in rows if r['id'].startswith('VAR-opus-') or r['id']=='VAR-opus-trim']},
        'hidden-altref-B-edits':{'rows':[r['id'] for r in rows if any(f in r['features'] for f in ['AV1-hidden-show-existing','VP9-alt-ref','B-frames-2','edit-list'])]},
        'short-leading-audio':{'rows':['VAR-audio-short','VAR-audio-leads']},
        '5.1-7.1-layout-downmix':{'rows':[r['id'] for r in rows if r['audioProfile'] and audio[r['audioProfile']]['channels']>2 and r['group']!='NEGATIVE']},
        'negative-waiting':{'groups':['NEGATIVE']}}
    result=dict(schemaVersion=1,revision=1,frozenAt='2026-11-22',workId='P02.FX02.01',productChanged=False,newRuntimeTests=False,fullExpandedPlaybackAccepted=False,
        scope='Finite codec/container/profile acceptance definitions for LQ/WQ/WC; row IDs are tests, not work IDs',
        source=dict(path=SPEC_PATH,sha256=file_sha(SPEC_PATH),requirement='FX-02'),
        outsideFrozenScope=['unlisted codecs/profile/chroma/rate pairs are not universal unsupported claims','H.264 High10, 4:2:2/4:4:4 and wider profiles require a named new row/revision','no physical output certification or universal format support'],
        inheritedMatrix=dict(path=BASE_PATH,sha256=file_sha(BASE_PATH),workId='P02.C149.01'),
        inheritedProfiles=copy.deepcopy(base['existingProfiles']),inheritedFamilyIds=[r['id'] for r in base['remainingFamilies']],
        inheritedScenarioNote='Old families/axes/subtitle/metadata/live requirements remain in the inherited matrix and registry; this annex does not close them.',
        sourceContractDigests={k:contract_digest(v) for k,v in capabilities.items()},
        videoProfiles=video,audioProfiles=audio,rows=rows,requirementCoverage=coverage,
        frozenDefinitionSha256=expected_definitions_hash(video,audio,[{k:v for k,v in x.items() if k!='editionResults'} for x in rows]),
        frozenCaseCount=len(rows),editions=list(EDITIONS),groups=GROUPS,
        sampleEntryNote='Bindings are explicit targets for this container. Codec IDs in other containers are not interchangeable; file extension is not admission.',
        timingNote='Compressed PTS/DTS/offset/edit-list/delay and decoded frame/PCM windows must agree. Quantization is per sample; no resetting video/audio independently.',
        variantPolicy='Only named one-factor variants above; do not multiply every depth/rate/channel/structure into every pair. A new obligation needs a revision and registry owner; fixture rows alone add no tasks.',
        hardwarePolicy='Physical A/V, output devices/HDR and network/removable testing retain deferred boundaries; Wayland excluded. No hardware probe or Harvester edits.',
        pathPolicy='Native candidates preserve their actual bounded contracts. Unaccepted rows target managed confirmed-local-I/O/remux, not ordinary open of a partial file. No second download/transcoding.',
        resultPolicy='PASS requires exact fixture/profile, per-edition decoder/runtime evidence and exact exit. Metadata/worker-only PASS is not playback. Backend absence is BLOCKED/NOT_TESTED, not N/A for mandatory positives.',
        deferred=[dict(subject='live/event',workId='P12',reason='Separate E5 finite matrix and approval, not current VOD acceptance'),dict(subject='physical output',workId='P15.C369',reason='Existing user-deferred physical stand; software clocks do not prove physical A/V')],
        normativeReferences=[dict(title='Matroska codec mappings',url='https://www.matroska.org/technical/codec_specs.html'),dict(title='MP4 sample-entry registry (registration does not grant usage in every context)',url='https://mp4ra.org/registered-types/codecs'),dict(title='WebM container guidelines',url='https://www.webmproject.org/docs/container/'),dict(title='Ogg Opus channel mapping and trim',url='https://www.rfc-editor.org/rfc/rfc7845.html')])
    return result


def verify(matrix):
    def require(ok,message):
        if not ok:raise ValueError(message)
    def local(path):
        p=Path(path);require(not p.is_absolute() and '..' not in p.parts and (ROOT/p).is_file(),'Unsafe/missing reference '+path);return ROOT/p
    registry=json.loads((ROOT/'docs/FoxicMPWorkRegistry.json').read_text());nodes={n['id']:n for n in registry['nodes']}
    require(matrix['workId']=='P02.FX02.01' and matrix['schemaVersion']==1,'Wrong matrix identity')
    require(matrix['productChanged'] is False and matrix['newRuntimeTests'] is False and matrix['fullExpandedPlaybackAccepted'] is False,'Planning is not new playback')
    require(matrix['source']['path']==SPEC_PATH and matrix['inheritedMatrix']['path']==BASE_PATH,'Unexpected source route')
    require(matrix['source']['sha256']==file_sha(SPEC_PATH),'Specification changed')
    require(matrix['inheritedMatrix']['sha256']==file_sha(BASE_PATH),'Inherited matrix changed; review annex rather than hiding denominator drift')
    from verify_progressive_media_matrix import source_contracts, digest as contract_digest
    require(matrix['sourceContractDigests']=={k:contract_digest(v) for k,v in source_contracts().items()},'Capability contract drift')
    expected_v,expected_a,expected_rows=definitions()
    require(matrix['videoProfiles']==expected_v and matrix['audioProfiles']==expected_a,'Profile catalog drift')
    rows=matrix['rows'];defs=[{k:v for k,v in row.items() if k!='editionResults'} for row in rows]
    require(matrix['revision']==1 and len(rows)==FROZEN_CASES and matrix['frozenDefinitionSha256']==FROZEN_DEFINITION_SHA256,'Frozen revision/scope changed without explicit review')
    require(defs==expected_rows,'Frozen case definitions changed')
    require(matrix['frozenCaseCount']==len(rows) and matrix['frozenDefinitionSha256']==expected_definitions_hash(expected_v,expected_a,defs),'Frozen scope fingerprint changed')
    require(len({r['id'] for r in rows})==len(rows),'Duplicate case ID')
    old=json.loads((ROOT/BASE_PATH).read_text())
    require(matrix['inheritedProfiles']==old['existingProfiles'] and matrix['inheritedFamilyIds']==[x['id'] for x in old['remainingFamilies']],'Historical profiles/families lost or promoted')
    totals={ed:Counter() for ed in EDITIONS}
    for row in rows:
        require(re.fullmatch(r'[A-Za-z0-9_.-]+',row['id']) is not None,'Invalid test ID')
        require(row['workOwners'] and all(id in nodes and 'status' in nodes[id] for id in row['workOwners']),'Missing terminal owner')
        require(row['group'] in GROUPS and (row['videoProfile'] in expected_v if row['videoProfile'] else row['audioProfile'] in expected_a),'Missing stream definition')
        a=expected_a.get(row['audioProfile'])
        if a:
            require(not (a['codec']=='ac3' and a['channels']>6),'AC-3 cannot be a positive 7.1 test')
            require(not (a['codec']=='mp3' and a['channels']>2),'MP3 cannot be a positive multichannel test')
            if a['codec']=='mp3':require(a['sampleRate'] in {'1':[32000,44100,48000],'2':[16000,22050,24000],'2.5':[8000,11025,12000]}[a['mpegVersion']],'MPEG rate/version mismatch')
        require(set(row['editionResults'])==set(EDITIONS),'Missing edition outcome')
        for ed,outcome in row['editionResults'].items():
            require(outcome['status'] in ('PASS','FAIL','BLOCKED','NOT_TESTED','N/A'),'Undefined status')
            require(outcome.get('limitation'),'Missing limitation/reason')
            totals[ed][outcome['status']]+=1
            if outcome['status']=='PASS':
                require(row['group']=='M4A' and outcome.get('exitCode')==0 and outcome.get('evidence'),'Unproven profile PASS')
                ref=outcome['evidence'][0];path=local(ref['path']);require(file_sha(ref['path'])==ref['sha256'],'Changed evidence')
                proof=json.loads(path.read_text());e=proof['editions'][ed];a=expected_a[row['audioProfile']]
                name=f"{a['sampleRate']}-{a['channels']}-{a['audioObjectType']}-"+('tail' if row['indexLayout'].startswith('confirmed') else 'head')
                require(ref['edition']==ed and ref['profile']==name,'Evidence belongs to another profile/edition')
                main=e['main'][ref['mainIndex']];native=e['native']['realMedia'][ref['nativeIndex']]
                require(main['profile']==native['profile']==name and main['secondsBeforeComplete']>=10 and main['exactTrimApplied'] and native['packetHashAndClockExact'],'No exact growing main/PCM/payload evidence')
                require(e['result']=='PASS' and e['exitCode']==0 and all(e['gates'][g] for g in GATES) and e['playerSha256']==outcome['testedPlayerSha256'],'Incomplete per-edition gates/build identity')
                require(outcome['latestBuildRetested'] is False,'Historical evidence is not a new run')
            elif outcome['status']=='N/A':
                require(row['group']=='NEGATIVE','Required positives cannot be hidden as N/A')
            elif outcome['status']=='NOT_TESTED':
                require(outcome['exitCode'] is None and not outcome['evidence'],'NOT_TESTED cannot pretend to have execution')
    require(set(GROUPS)=={r['group'] for r in rows},'Missing format group')
    case_ids={r['id'] for r in rows}
    require(len(matrix.get('requirementCoverage',{}))==16,'Missing FX-02 clause coverage')
    require(matrix['requirementCoverage']==freeze()['requirementCoverage'],'Requirement coverage drift')
    for clause,route in matrix['requirementCoverage'].items():
        require(route and all(route.values()),'Empty requirement coverage: '+clause)
        for key,values in route.items():
            allowed=case_ids if key=='rows' else set(expected_v) if key=='videoProfiles' else set(GROUPS)
            require(set(values)<=allowed,'Unknown coverage target: '+clause)
    features={f for r in rows for f in r['features']}
    require({'AV1-hidden-show-existing','VP9-superframe','VP9-alt-ref','B-frames-2','VFR-explicit-durations','AAC-priming-end-padding','explicit-stereo-downmix-control','audio-3s-video-20s'}<=features,'Missing named FX-02 variants')
    require({x['frameRate'] for x in expected_v.values()}>={'25/1','30/1','30000/1001'},'Missing frame rates')
    require({a['sampleRate'] for a in expected_a.values() if a['codec']=='aac-lc'}>={44100,48000},'Missing AAC rates')
    return dict(result='PASS',validationKind='frozen-definitions-and-attributed-historical-proof-only',cases=len(rows),editionCells=len(rows)*3,
        positiveRows=sum(r['group']!='NEGATIVE' for r in rows),negativeRows=sum(r['group']=='NEGATIVE' for r in rows),
        inheritedBoundedProfiles=len(matrix['inheritedProfiles']),groups=dict(Counter(r['group'] for r in rows)),editionResults={ed:dict(x) for ed,x in totals.items()},
        newRuntimeTests=False,harvesterChanged=False,newCapabilities=False)


def render(matrix,summary):
    lines=['# Расширенная матрица FX-02, 22 ноября 2026','',
        'Работа **P02.FX02.01**: конечный план приёмки трёх редакций, revision 1.',
        'Машинные определения: [JSON](ProgressiveExpandedMediaMatrix-2026-11-22.json).',
        'Это фиксация объёма, без нового воспроизведения, сборок, установки и изменений Harvester.','',
        f"Зафиксировано **{summary['cases']} строк**: {summary['positiveRows']} положительных тестовых строк и {summary['negativeRows']} отрицательных/waiting контролей; **{summary['editionCells']} ячеек** LQ/WQ/WC.",
        f"Прежние **{summary['inheritedBoundedProfiles']} bounded-профиля** сохранены отдельным срезом с исходными evidence и admission, без выдачи их за все новые варианты.",'',
        '## Правила чтения','',
        'Каждая строка ссылается на полностью заданные video/audio profiles: codec, profile/level, bit depth/chroma, fps, rate, channels/layout, sample-entry/CodecID, index и clock policy. Level в каталоге — точная цель будущего fixture, а не утверждение о уже испытанном level. Для неприменимого параметра указана причина, а не wildcard.',
        'Частоты/каналы и контейнеры не перемножаются автоматически. Варианты B-frames, VFR, alt-ref, hidden frames, priming, pre-skip, DiscardPadding и layout/downmix названы отдельными строками. Остальные неизвестные варианты не получают PASS по сходству.',
        'Видео 320×180 выбрано для воспроизводимого codec/reference теста. Объявленный level не обещает производительность на максимально разрешённом этим level разрешении; длительные и нагрузочные прогоны остаются отдельными задачами. H.264 High10 и более широкие chroma/profile-наборы вне этого frozen объёма не объявляются универсально unsupported.',
        'Матрица — локальный артефакт; она не отправляется одной IPC-командой. Лимит командного JSON 65 536 bytes сохраняется.',
        'Кандидат capability означает только наличие связанного пути в исходниках. Точные guards остаются в прежнем контракте. У не принятых строк target path — задача разработки через confirmed local I/O, без второго скачивания/перекодирования.',
        'Rows являются тестами существующих work IDs; они не добавляют сотни задач в реестр. Новый профиль приёмки не равен новой advertised capability.','',
        '## Форматы','', '| Группа | Строк | Назначение |','|---|---:|---|']
    for group,title in GROUPS.items():lines.append(f"| {group} | {summary['groups'][group]} | {title} |")
    lines+=['','## Результаты редакций','', '| Редакция | Исторический точный PASS | NOT_TESTED | FAIL / BLOCKED |','|---|---:|---:|---:|']
    for ed,c in summary['editionResults'].items():lines.append(f"| {ed} | {c.get('PASS',0)} | {c.get('NOT_TESTED',0)} | {c.get('FAIL',0)} / {c.get('BLOCKED',0)} |")
    lines+=['',
        'Импортированы только пять точных обычных M4A case IDs из отчёта SDK1.107: 48000-1-2-head, 44100-2-2-tail, 48000-1-5-tail, 44100-2-5-head, 48000-2-29-tail. У каждой ОС собственные main/native pointers, gates, exit=0 и SHA256 испытанного EXE. Это не повторная проверка нынешних бинарников. Остальные старые тесты сохранены в inheritedProfiles/evidence, без расширения их области.',
        'NOT_TESTED означает отсутствие полного доказательства именно этой frozen строки. Это не утверждение, что похожий файл сейчас не играет. Отсутствие decoder/fixture/ОС при будущей проверке отмечается BLOCKED с причиной, а не N/A у обязательного положительного профиля.',
        'Ни один новый запуск плеера или downloader этим документом не заявляется. Числа PASS — перенос старых точных доказательств, не прогресс реализации текущего задания.','',
        '## Приёмка строки','',
        'Metadata admission → native/worker → реальный decoder/player. Для положительного профиля нужны не менее 10 s до writer complete, физически неполные необходимые ресурсы и новые подтверждённые bytes во время просмотра. Отдельно сравнить compressed payload/PTS/DTS и decoded frame/PCM windows; проверить pause/seek/wait/reopen/EOF/release и limits. Ни worker-only, ни наличие декодера в библиотеке не закрывают строку.',
        'Сохранять exact test ID, edition/OS, fixture SHA, commit+dirty diff, EXE/worker/backend hashes, ожидаемое/фактическое поведение и exit. Release и physical A/V — отдельные доказательства. Существующие physical/hardware/network/removable ограничения сохранены, Wayland исключён; live/event остаётся отдельным E5.',
        'M4A строка включает .m4a/.mp4 с явным адаптером m4a; это не допуск всех ordinary MP4 audio codecs. MPEG legacy/AVI/FLV требуют валидного локального reference fixture. Поддержка определяется байтами/дорожками, а не расширением или доменом.','',
        '## Каталог видео','',
        'Это точные цели reference fixture, а не перечень уже доказанных уровней. При videoOverrides применяется указанная в строке частота/VFR/B-frame схема. Для VP9 level задаёт ограничения/metadata binding, а не выдуманное поле внутри каждого кадра.','',
        '| ID | Codec / profile / level | Bits / chroma | CFR fps | Размер |','|---|---|---|---|---|']
    for id,v in matrix['videoProfiles'].items():
        lines.append(f"| {id} | {v['codec']} / {v['profile']} / {v['level'] or 'не определён кодеком'} | {v['bitDepth']} / {v['chroma']} | {v['frameRate']} | {v['width']}×{v['height']} |")
    lines+=['','## Каталог аудио','',
        'Прочерк в coded bits означает неприменимость фиксированной PCM разрядности к perceptual codec. AAC AOT/core rate, Opus mapping/pre-skip, FLAC blocks, PCM mask/alignment и MPEG version находятся в соответствующем объекте JSON; это обязательные параметры определения, не свободные wildcards.','',
        '| ID | Codec / profile | Output Hz | Channels / layout | Coded bits |','|---|---|---:|---|---:|']
    for id,a in matrix['audioProfiles'].items():
        lines.append(f"| {id} | {a['codec']} / {a['profile']} | {a['sampleRate']} | {a['channels']} / {a['channelLayout']} | {a['encodedBitDepth'] or '—'} |")
    lines+=['','## Все строки','', '| ID | Container / topology | Video | Audio | Index / features | LQ / WQ / WC |','|---|---|---|---|---|---|']
    for r in matrix['rows']:
        results=' / '.join(r['editionResults'][ed]['status'] for ed in EDITIONS)
        lines.append(f"| {r['id']} | {r['container']} / {r['topology']} | {r['videoProfile'] or '—'} | {r['audioProfile'] or '—'} | {r['indexLayout']}; {', '.join(r['features'])} | {results} |")
    lines+=['','## Источники и воспроизведение проверки','',
        'Связанные ТЗ, прежняя матрица, registry owners и source contract hashes находятся в JSON. Коды упаковки сверены по первичным справочникам; регистрация sample entry сама по себе не доказывает допустимость произвольного сочетания или поддержку в плеере:','']
    lines += [f"- [{x['title']}]({x['url']})" for x in matrix['normativeReferences']]
    lines+=['','[Отчёт проверки определения матрицы и отрицательных контролей](ProgressiveExpandedMediaMatrixValidation-2026-11-22.json).',
        '', 'Проверка: `python3 -B tools/progressive_expanded_media_matrix.py`.',
        'Перегенерация при сознательном изменении спецификации: `python3 -B tools/progressive_expanded_media_matrix.py --write`; новую revision/изменение знаменателя объяснять явно, прежние IDs не переиспользовать для другого профиля.','']
    return '\n'.join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--write',action='store_true');args=parser.parse_args()
    matrix=freeze() if args.write else json.loads(JSON_PATH.read_text())
    result=verify(matrix)
    if args.write:
        JSON_PATH.write_text(json.dumps(matrix,ensure_ascii=False,indent=2)+'\n');MD_PATH.write_text(render(matrix,result))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
