#!/usr/bin/env python3
"""Verify an SDK ZIP's manifest, safe file layout and standalone Python imports."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
import zipfile


def verify(path, require_clean=False):
    with zipfile.ZipFile(path) as archive:
        names=archive.namelist()
        if len(names)!=len(set(names)) or sum(i.file_size for i in archive.infolist())>256*1024*1024:
            raise ValueError('Duplicate entries or oversized SDK')
        for info in archive.infolist():
            p=PurePosixPath(info.filename)
            if p.is_absolute() or '..' in p.parts or '\\' in info.filename or ':' in info.filename or stat.S_ISLNK(info.external_attr>>16):
                raise ValueError('Unsafe SDK entry')
        manifest=json.loads(archive.read('sdk-manifest.json'))
        if manifest.get('sdkVersion') not in ('1.82','1.83','1.84','1.85','1.86','1.87','1.88','1.89','1.90','1.91','1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115') or manifest.get('continuousRemux',{}).get('mode')!='continuous-h264-video-v1':
            raise ValueError('Unexpected SDK contract/version')
        if manifest['sdkVersion'] in ('1.83','1.84','1.85','1.86','1.87','1.88','1.89','1.90','1.91','1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            contract=manifest['continuousRemux'];mode='continuous-h264-reordered-video-v1'
            profile=contract.get('profiles',{}).get(mode,{})
            if (contract.get('modeSelection')!='continuousRemuxStart.mode' or profile.get('mode')!=mode
                    or profile.get('bFrames') is not True or profile.get('audio') is not False
                    or profile.get('inheritsCommonContract') is not True or profile.get('explicitSelectionRequired') is not True):
                raise ValueError('Missing explicit reordered profile')
        if manifest['sdkVersion'] in ('1.84','1.85','1.86','1.87','1.88','1.89','1.90','1.91','1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-h264-aac-window-v1';profile=manifest['continuousRemux'].get('profiles',{}).get(mode,{})
            expected=dict(version=1,mode=mode,containerHint='mp4',videoCodec='h264',videoOnly=False,audio=True,
                audioCodec='aac-lc',bFrames=True,sampleRates=[44100,48000],channels=[1,2],requiredTrackKinds=['video','audio'],
                sharedResourceRequired=True,pcmWindowRequired=True,pcmWindowVersion=1,initialSkipSamples=1024,
                presentationSamplesRequired=True,inheritsCommonContract=True,explicitSelectionRequired=True)
            # JSON equality alone considers true == 1; retain exact scalar types.
            if json.dumps(profile,sort_keys=True)!=json.dumps(expected,sort_keys=True):
                raise ValueError('Missing exact explicit AAC PCM-window profile')
        if manifest['sdkVersion'] in ('1.85','1.86','1.87','1.88','1.89','1.90','1.91','1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            expected=dict(version=1,field='continuousRemuxPlay.startSeconds',range='published-presentation-prefix',completeRange='source-duration',pending='caller-retry',decoderMayBuffer=True)
            if json.dumps(manifest['continuousRemux'].get('initialPosition'),sort_keys=True)!=json.dumps(expected,sort_keys=True):
                raise ValueError('Missing explicit initial-position contract')
        if manifest['sdkVersion'] in ('1.86','1.87','1.88','1.89','1.90','1.91','1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            expected=dict(version=1,field='continuousPlaybackControl.allowGrowing',range='published-presentation-prefix',unavailable='waiting-range',maxSeeksPerPlayback=16,decoderMayBuffer=True)
            if json.dumps(manifest['continuousRemux'].get('growingSeek'),sort_keys=True)!=json.dumps(expected,sort_keys=True):
                raise ValueError('Missing bounded growing-seek contract')
        if manifest['sdkVersion'] in ('1.87','1.88','1.89','1.90','1.91','1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            expected=dict(version=1,field='continuousPlaybackControl.waitForRange',requiresGrowingOptIn=True,maxPending=1,
                superseding='latest-target',cancelCommand='cancelSeek',previousPlaybackUntilCommit=True)
            if json.dumps(manifest['continuousRemux'].get('queuedSeek'),sort_keys=True)!=json.dumps(expected,sort_keys=True):
                raise ValueError('Missing explicit queued-seek contract')
        if manifest['sdkVersion'] in ('1.88','1.89','1.90','1.91','1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-hevc-reordered-video-v1'
            expected=dict(version=1,mode=mode,containerHint='mp4',videoCodec='hevc',videoOnly=True,audio=False,
                bFrames=True,inheritsCommonContract=True,explicitSelectionRequired=True,
                hevcProfiles=['main','main10'],bitDepths=[8,10],chromaSubsampling='4:2:0',
                sampleEntries=['hvc1','hev1'],nalLengthBytes=4,singleLayer=True,
                requiredTrackKinds=['video'],codecHintRequired=True,maxParameterSetsPerType=1,firstPicture='irap')
            profile=manifest['continuousRemux'].get('profiles',{}).get(mode,{})
            if json.dumps(profile,sort_keys=True)!=json.dumps(expected,sort_keys=True):
                raise ValueError('Missing exact explicit HEVC video profile')
        if manifest['sdkVersion'] in ('1.89','1.90','1.91','1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-hevc-aac-window-v1'
            paired=dict(expected,mode=mode,videoOnly=False,audio=True,audioCodec='aac-lc',
                sampleRates=[44100,48000],channels=[1,2],requiredTrackKinds=['video','audio'],
                sharedResourceRequired=True,pcmWindowRequired=True,pcmWindowVersion=1,
                initialSkipSamples=1024,presentationSamplesRequired=True)
            profile=manifest['continuousRemux'].get('profiles',{}).get(mode,{})
            if json.dumps(profile,sort_keys=True)!=json.dumps(paired,sort_keys=True):
                raise ValueError('Missing exact explicit HEVC/AAC PCM-window profile')
        if manifest['sdkVersion'] in ('1.90','1.91','1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-av1-video-v1'
            expected=dict(version=1,mode=mode,containerHint='mp4',videoCodec='av1',videoOnly=True,audio=False,
                bFrames=False,inheritsCommonContract=True,explicitSelectionRequired=True,
                requiredTrackKinds=['video'],codecHintRequired=True,av1Profiles=['main'],bitDepths=[8,10],
                chromaSubsampling='4:2:0',sampleEntries=['av01'],singleLayer=True,packetReorder=False,
                oneDisplayedFramePerSample=True,hiddenFrames=False,showExistingFrames=False,stillPicture=False,
                lowOverheadObuRequired=True,obuTypes=[1,2,5,6,15],sequenceHeaderRequiredInFirstPacket=True)
            profile=manifest['continuousRemux'].get('profiles',{}).get(mode,{})
            if json.dumps(profile,sort_keys=True)!=json.dumps(expected,sort_keys=True):
                raise ValueError('Missing exact explicit AV1 video profile')
        if manifest['sdkVersion'] in ('1.91','1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-av1-aac-window-v1'
            paired=dict(expected,mode=mode,videoOnly=False,audio=True,audioCodec='aac-lc',
                sampleRates=[44100,48000],channels=[1,2],requiredTrackKinds=['video','audio'],
                sharedResourceRequired=True,pcmWindowRequired=True,pcmWindowVersion=1,
                initialSkipSamples=1024,presentationSamplesRequired=True)
            profile=manifest['continuousRemux'].get('profiles',{}).get(mode,{})
            if json.dumps(profile,sort_keys=True)!=json.dumps(paired,sort_keys=True):
                raise ValueError('Missing exact explicit AV1/AAC PCM-window profile')
        if manifest['sdkVersion'] in ('1.92','1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-vp9-video-v1'
            expected=dict(version=1,mode=mode,containerHint='mp4',videoCodec='vp9',videoOnly=True,audio=False,
                bFrames=False,inheritsCommonContract=True,explicitSelectionRequired=True,
                requiredTrackKinds=['video'],codecHintRequired=True,vp9Profiles=[0,2],bitDepths=[8,10],
                chromaSubsampling='4:2:0',sampleEntries=['vp09'],configurationVersion=1,
                headMoovRequired=True,maxHeadBytes=1048576,packetReorder=False,oneDisplayedFramePerSample=True,
                hiddenFrames=False,showExistingFrames=False,superframes=False,fixedCodedAndRenderSize=True)
            profile=manifest['continuousRemux'].get('profiles',{}).get(mode,{})
            if json.dumps(profile,sort_keys=True)!=json.dumps(expected,sort_keys=True):
                raise ValueError('Missing exact explicit VP9 video profile')
        if manifest['sdkVersion'] in ('1.93','1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-vp9-aac-window-v1'
            paired=dict(expected,mode=mode,videoOnly=False,audio=True,audioCodec='aac-lc',
                sampleRates=[44100,48000],channels=[1,2],requiredTrackKinds=['video','audio'],
                sharedResourceRequired=True,pcmWindowRequired=True,pcmWindowVersion=1,
                initialSkipSamples=1024,presentationSamplesRequired=True)
            profile=manifest['continuousRemux'].get('profiles',{}).get(mode,{})
            if json.dumps(profile,sort_keys=True)!=json.dumps(paired,sort_keys=True):
                raise ValueError('Missing exact explicit VP9/AAC PCM-window profile')
        if manifest['sdkVersion'] in ('1.94','1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-vp9-superframe-video-v1'
            indexed=dict(expected,mode=mode,superframes=True,hiddenFrames=True,indexedSuperframesRequired=True,
                maxFramesPerSample=8,maxHiddenFramesPerSample=7,displayedFrameLast=True,
                hiddenInterFramesOnly=True,firstSampleSingleKeyframe=True)
            profile=manifest['continuousRemux'].get('profiles',{}).get(mode,{})
            if json.dumps(profile,sort_keys=True)!=json.dumps(indexed,sort_keys=True):
                raise ValueError('Missing exact indexed VP9 superframe video profile')
        if manifest['sdkVersion'] in ('1.95','1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-vp9-superframe-aac-window-v1'
            indexed_paired=dict(indexed,mode=mode,videoOnly=False,audio=True,audioCodec='aac-lc',
                sampleRates=[44100,48000],channels=[1,2],requiredTrackKinds=['video','audio'],
                sharedResourceRequired=True,pcmWindowRequired=True,pcmWindowVersion=1,
                initialSkipSamples=1024,presentationSamplesRequired=True)
            profile=manifest['continuousRemux'].get('profiles',{}).get(mode,{})
            if json.dumps(profile,sort_keys=True)!=json.dumps(indexed_paired,sort_keys=True):
                raise ValueError('Missing exact indexed VP9/AAC PCM-window profile')
        if manifest['sdkVersion'] in ('1.96','1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-webm-vp9-video-v1'
            webm=dict(expected,mode=mode,containerHint='webm',unknownSegmentSizeRequired=True,
                finiteClusters=True,unknownSizeClusters=True,simpleBlocksOnly=True,lacing=False,blockGroups=False,
                timestampScaleNanoseconds=1000000,defaultDurationNanoseconds=40000000,frameRate=25,
                expectedSamplesFromTimeline=True,maxClusterBytes=16777216,maxClusters=8192,
                maxTopLevelElements=32768,maxClusterChildren=65536,maxMetadataDepth=8,maxHeadElements=32)
            webm.pop('headMoovRequired')
            if json.dumps(manifest['continuousRemux'].get('profiles',{}).get(mode,{}),sort_keys=True)!=json.dumps(webm,sort_keys=True):
                raise ValueError('Missing exact bounded WebM VP9 profile')
        if manifest['sdkVersion'] in ('1.97','1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mode='continuous-webm-vp9-superframe-video-v1'
            indexed_webm=dict(webm,mode=mode,superframes=True,hiddenFrames=True,indexedSuperframesRequired=True,
                maxFramesPerSample=8,maxHiddenFramesPerSample=7,displayedFrameLast=True,
                hiddenInterFramesOnly=True,firstSampleSingleKeyframe=True)
            if json.dumps(manifest['continuousRemux'].get('profiles',{}).get(mode,{}),sort_keys=True)!=json.dumps(indexed_webm,sort_keys=True):
                raise ValueError('Missing exact indexed WebM VP9 profile')
        if manifest['sdkVersion'] in ('1.98','1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            opus=dict(indexed_webm,mode='continuous-webm-vp9-opus-v1',videoOnly=False,audio=True,audioCodec='opus',
                requiredTrackKinds=['video','audio'],sharedResourceRequired=True,pcmWindowRequired=False,
                sampleRates=[48000],channels=[1,2],opusPacketSamples=960,opusPreSkipSamples=312,opusGain=0,
                opusMappingFamily=0,seekPreRollNanoseconds=80000000,minAudioPackets=2,
                audioSamplesField='continuousRemuxStart.audioSamples',maxAudioPresentationSamples=48000000,
                simpleBlocksOnly=False,blockGroups=True,audioBlockGroupsOnly=True,
                discardPaddingPreserved=True,clusterSealing=True)
            if json.dumps(manifest['continuousRemux'].get('profiles',{}).get(opus['mode'],{}),sort_keys=True)!=json.dumps(opus,sort_keys=True):
                raise ValueError('Missing exact bounded WebM VP9/Opus profile')
        if manifest['sdkVersion'] in ('1.99','1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            ntsc=dict(opus,mode='continuous-webm-vp9-opus-ntsc-v1',
                frameRate=dict(numerator=30000,denominator=1001),
                defaultDurationNanoseconds=[33366666,33366667],fractionalFrameClock=True,
                timelineDurationRounding='floor-or-ceil-100ns',packetTimestampRounding='nearest-millisecond',
                videoCoverage='validated-frame-grid-minus-one-millisecond')
            if json.dumps(manifest['continuousRemux'].get('profiles',{}).get(ntsc['mode'],{}),sort_keys=True)!=json.dumps(ntsc,sort_keys=True):
                raise ValueError('Missing exact WebM VP9/Opus NTSC frame clock')
        if manifest['sdkVersion'] in ('1.100','1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            cfr=dict(ntsc,mode='continuous-webm-vp9-opus-cfr-v1',
                frameRate=dict(field='continuousRemuxStart.videoRate'),
                defaultDurationNanoseconds='floor-or-ceil-from-videoRate',defaultDurationToleranceNanoseconds=1,
                videoRateField='continuousRemuxStart.videoRate',
                allowedVideoRates=[dict(numerator=n,denominator=d) for n,d in
                    ((24000,1001),(24,1),(25,1),(30000,1001),(30,1),(50,1),(60000,1001),(60,1))])
            if manifest['continuousRemux'].get('profiles',{}).get(cfr['mode'])!=cfr:
                raise ValueError('Missing exact WebM VP9/Opus CFR clock contract')
        if manifest['sdkVersion'] in ('1.101','1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            vfr=dict(cfr)
            for key in ('defaultDurationToleranceNanoseconds','videoRateField','allowedVideoRates','fractionalFrameClock'):vfr.pop(key)
            vfr.update(mode='continuous-webm-vp9-opus-vfr-v1',frameRate='variable',
                defaultDurationNanoseconds='optional-bounded-when-video-block-duration-present',
                expectedSamplesFromTimeline=False,variableFrameClock=True,videoSamplesField='continuousRemuxStart.videoSamples',
                videoBlockDurationRequired=True,videoBlockGroupsRequired=True,videoReferences=True,audioBlockGroupsOnly=False,
                videoCoverage='validated-contiguous-explicit-sample-intervals',timelineDurationRounding='exact-100ns-from-block-end',
                packetTimestampRounding='original-millisecond',maxVideoFrameDurationTicks=1000,defaultDurationOptional=True)
            if manifest['continuousRemux'].get('profiles',{}).get(vfr['mode'])!=vfr:
                raise ValueError('Missing exact bounded WebM VFR frame plan')
        if manifest['sdkVersion'] in ('1.102','1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            simple=dict(vfr)
            simple.update(mode='continuous-webm-vp9-opus-simple-vfr-v1',defaultDurationNanoseconds='absent',defaultDurationOptional=False,
                videoBlockDurationRequired=False,videoBlockGroupsRequired=False,videoSimpleBlocksRequired=True,
                videoCoverage='validated-next-pts-and-final-endpoint',timelineDurationRounding='exact-100ns-from-final-endpoint',
                nextPtsLookahead=True,lastFrameRequiresSourceComplete=True,maxPendingBytes=33554432,maxPendingClusters=32,postMediaTags=False)
            if manifest['continuousRemux'].get('profiles',{}).get(simple['mode'])!=simple:
                raise ValueError('Missing exact SimpleBlock VFR lookahead contract')
        if manifest['sdkVersion'] in ('1.103','1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            auto=dict(simple);auto.pop('videoSamplesField')
            auto.update(mode='continuous-webm-vp9-opus-simple-vfr-auto-count-v1',videoSampleCount='derived-at-confirmed-eof',videoSamplesRequired=False,
                indexedVideoSamplesField='indexedVideoSamples',videoSampleCountFinalField='videoSampleCountFinal')
            if manifest['continuousRemux'].get('profiles',{}).get(auto['mode'])!=auto:
                raise ValueError('Missing exact WebM VFR derived frame-count contract')
        if manifest['sdkVersion'] in ('1.104','1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            nominal=dict(auto)
            nominal.update(mode='continuous-webm-vp9-opus-simple-vfr-nominal-v1',defaultDurationNanoseconds='bounded-nominal-hint',
                nominalDefaultDurationRequired=True,minNominalDefaultDurationNanoseconds=1000000,
                maxNominalDefaultDurationNanoseconds=1000000000,nominalDefaultDurationPreserved=True)
            if manifest['continuousRemux'].get('profiles',{}).get(nominal['mode'])!=nominal:
                raise ValueError('Missing exact nominal DefaultDuration VFR contract')
        if manifest['sdkVersion'] in ('1.105','1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            derived=dict(auto);derived.pop('audioSamplesField')
            derived.update(mode='continuous-webm-vp9-opus-simple-vfr-derived-av-v1',audioSamplesRequired=False,
                audioSampleCount='derived-from-packets-preskip-end-trim',indexedAudioSamplesField='indexedAudioSamples',
                audioSampleCountFinalField='audioSampleCountFinal',audioTrackEndObservedField='audioTrackEndObserved',
                audioPacketLookahead=True,shortAudioWithoutTrim='wait-for-source-complete',maxEndTrimSamples=959)
            if manifest['continuousRemux'].get('profiles',{}).get(derived['mode'])!=derived:
                raise ValueError('Missing exact derived-audio WebM contract')

        if manifest['sdkVersion'] in ('1.106','1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            packet=dict(derived)
            packet.update(mode='continuous-webm-vp9-opus-packet-clock-v1',opusPacketSamples='from-toc',
                opusPreSkipSamples=[120,312],minOpusPacketSamples=120,maxOpusPacketSamples=5760,
                opusPacketSampleQuantum=120,maxEndTrimSamples=5759,
                endTrimBound='less-than-final-packet-duration',packetClockFromPayload=True,
                qtAudioTimestampScaleNanoseconds=1000,qtSeekTrim='presentation-samples-before-user-filters')
            if manifest['continuousRemux'].get('profiles',{}).get(packet['mode'])!=packet:
                raise ValueError('Missing exact packet-derived Opus clock contract')

        if manifest['sdkVersion'] in ('1.107','1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            for field in ('schema2Playback','qtSchema2Playback','classicSchema2Playback'):
                cap=manifest[field].get('standalone',{}).get('m4a',{})
                if (cap.get('mode')!='standalone-indexed-m4a-aac-v1'
                    or cap.get('audioCodecs')!=['aac-lc','he-aac']
                    or cap.get('exactPcmWindow') is not True
                    or 'standalone-indexed-m4a-aac' not in manifest[field]['profiles']):
                    raise ValueError('Missing ordinary M4A exact PCM playback contract')

        if manifest['sdkVersion'] in ('1.108','1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            mov=manifest.get('indexedMovCapabilities',{})
            if (mov.get('containerHint')!='mov' or mov.get('videoCodecs')!=['h264','hevc','mpeg4-part2']
                or mov.get('profiles')!=['growing-indexed-mov-video','growing-indexed-mov-aac-lc']
                or mov.get('audioCodec')!='aac-lc' or mov.get('headOrConfirmedTailIndex') is not True):
                raise ValueError('Missing indexed QuickTime MOV contract')

        if manifest['sdkVersion'] in ('1.109','1.110','1.111','1.112','1.113','1.114','1.115'):
            webm=manifest.get('continuousWebmCapabilities',{})
            profiles={
                f'continuous-webm-{codec}-{kind}-v1':dict(videoCodec=codec,audio=kind=='opus')
                for codec in ('vp8','av1') for kind in ('video','opus')
            }
            if manifest['sdkVersion'] in ('1.110','1.111','1.112','1.113','1.114','1.115'):
                profiles.update({f'continuous-webm-{codec}-vorbis-v1':
                    dict(videoCodec=codec,audio=True,audioCodec='vorbis') for codec in ('vp8','vp9','av1')})
                expected = dict(sampleRate=48000, channels=[1,2],
                    codecDelay='whole-samples-up-to-half-largest-block',
                    seekPreroll='previous-overlap-window', maxInitialVideoOffsetMilliseconds=100)
                if webm.get('vorbis')!=expected:
                    raise ValueError('Missing continuous WebM/Vorbis contract')
            if (webm.get('action')!='continuousWebmCapabilities' or webm.get('containerHint')!='webm'
                or webm.get('profiles')!=profiles or webm.get('frameCount')!='derived'
                or webm.get('videoDuration')!='required-exact-millisecond-endpoint'
                or webm.get('discardPaddingPreserved') is not True):
                raise ValueError('Missing continuous VP8/AV1 WebM contract')

        if manifest['sdkVersion'] in ('1.111','1.112','1.113','1.114','1.115'):
            matroska=manifest.get('indexedMatroskaCapabilities',{})
            supported={
                'h264':('video','aac-lc','he-aac','opus','vorbis','mp3','pcm-s16le','ac3'),
                'hevc':('video','aac-lc','he-aac','opus','vorbis','flac','eac3'),
            }
            expected={f'growing-matroska-{codec}-{audio}' for codec, audios in supported.items() for audio in audios}
            profiles=matroska.get('profiles',[])
            if (set(profiles)!=expected or len(profiles)!=len(expected)
                or matroska.get('containerHint')!='matroska'
                or matroska.get('maxInputBytes')!=268435456
                or matroska.get('lacing') is not (manifest['sdkVersion']!='1.111')
                or any(matroska.get(k) is not True for k in ('knownLengthRequired','integrityRequired',
                    'contiguousPrefix','finiteClusters','unknownSizeClusters'))):
                raise ValueError('Missing indexed Matroska playback contract')
            if manifest['sdkVersion'] in ('1.112','1.113','1.114','1.115'):
                structures=dict(lacingModes=['xiph','fixed','ebml'],maxLaceFrames=256,
                    codecState='same-initialization-or-video-pps-at-random-access',
                    maxCodecStateBytes=65536,cuePlacement=['before-media','after-media'],
                    maxAttachments=16,maxAttachmentsBytes=1048576)
                if any(matroska.get(key)!=value for key,value in structures.items()):
                    raise ValueError('Missing Matroska structural playback contract')

        if manifest['sdkVersion'] in ('1.113','1.114','1.115'):
            ts=manifest.get('growingTsCodecCapabilities',{})
            pairs={'hevc':('video','aac-lc','ac3','eac3'),'h264':('he-aac','ac3','eac3'),
                   'mpeg2':('video','aac-lc')}
            expected={f'growing-mpegts-{video}-{audio}' for video, audios in pairs.items() for audio in audios}
            expected.add('growing-muxed-mpegts-h264-aac-lc')
            if manifest['sdkVersion'] in ('1.114','1.115'):
                expected.add('growing-separate-mpegts-h264-aac-lc')
                if any(ts.get(k) is not True for k in ('separateResources','independentTrackEof')):
                    raise ValueError('Missing separate growing MPEG-TS contract')
            profiles=ts.get('profiles',[])
            if (set(profiles)!=expected or len(profiles)!=len(expected)
                or ts.get('version')!=1 or ts.get('containerHint')!='mpegts-growing'
                or ts.get('decoderContainer')!='fmp4' or ts.get('maxExtendedInputBytes')!=268435456
                or ts.get('heAacDeclaration')!='explicit-adts-core-22050-or-24000'
                or any(ts.get(k) is not True for k in ('integrityRequired','closedGopPublication','singleProgram'))
                or any(ts.get(k) is not False for k in ('discontinuity','clockRollover'))):
                raise ValueError('Missing extended growing MPEG-TS codec contract')

        if manifest['sdkVersion']=='1.115':
            for key in ('schema2Playback','qtSchema2Playback','classicSchema2Playback'):
                if manifest.get(key,{}).get('coverMetadataOnly') is not True:
                    raise ValueError('Missing separate optional cover metadata isolation')

        if require_clean and manifest.get('sourceDirty') is not False:
            raise ValueError('SDK was packaged from an uncommitted tree')
        files=manifest['files']
        if set(names)!=set(files)|{'sdk-manifest.json'}:
            raise ValueError('SDK file list differs from manifest')
        for name,digest in files.items():
            if hashlib.sha256(archive.read(name)).hexdigest()!=digest:
                raise ValueError('SDK hash mismatch: '+name)
        modules=sorted(name for name in files if name.endswith('.py') and name.startswith('progressive_'))
        if len(modules)!=10:
            raise ValueError('Expected all ten SDK modules')
        with tempfile.TemporaryDirectory(prefix='foxicmp-sdk-verify-') as directory:
            for name in modules:
                if '/' in name:raise ValueError('SDK modules must be flat')
                Path(directory,name).write_bytes(archive.read(name))
            imports=[Path(name).stem for name in modules if name!='progressive_windows.py' or sys.platform=='win32']
            code='import sys;sys.path.insert(0,sys.argv[1]);'+''.join('import '+name+';' for name in imports)
            result=subprocess.run([sys.executable,'-B','-I','-c',code,directory],capture_output=True,text=True,timeout=10)
            if result.returncode:raise RuntimeError(result.stderr)
    return dict(result='PASS',sdkVersion=manifest['sdkVersion'],sourceCommit=manifest['sourceCommit'],
        sourceDirty=manifest['sourceDirty'],filesVerified=len(files),modulesVerified=len(modules),
        standaloneImportExitCode=result.returncode,sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sdk',type=Path);p.add_argument('--require-clean',action='store_true');args=p.parse_args()
    print(json.dumps(verify(args.sdk,args.require_clean)))
