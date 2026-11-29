// Bounded schema-2 separate fMP4/WebM tracks, including mixed containers. GPL-3.0-or-later.
// Reuses the existing MP4/Matroska demuxers; ALL index and decoder bytes use ResourceSource.
#pragma once
#include "progressiveresourceio.h"
#include "progressivesubtitles.h"
#include "progressivecover.h"
#include "progressivesegmentstream.h"
#include "progressivelocalcatalog.h"
#include "progressivetsmp4.h"
#include "progressivemuxmp4.h"
#include "progressiveindexedmp4.h"
#include "progressivemuxwebm.h"
#include "progressivematroska.h"
#include "progressiverawflac.h"
#include "progressiveadts.h"
#include "progressivem4a.h"
#include "progressivewav.h"
#include "progressiveoggopus.h"
#include "progressiveoggvorbis.h"
#include "progressiveac3.h"
#include "progressiveeac3.h"
#include "progressivemp3.h"
#include "progressivemp3indexed.h"
#include "DSUtil/HarvesterMP4.h"
#include "DSUtil/HarvesterHevc.h"
#include <array>

namespace foxicmp { namespace progressive {
inline const char* Fmp4V2Capabilities() {return R"({"mode":"separate-fmp4-h264-aac-lc","standalone":{"version":1,"mode":"standalone-fmp4-v1","profiles":["standalone-fmp4-h264","standalone-fmp4-aac-lc","standalone-fmp4-opus","standalone-fmp4-hevc","standalone-fmp4-av1","standalone-fmp4-vp9","standalone-fmp4-flac"],"opus":{"channels":[1,2],"sampleRate":48000,"channelMappingFamilies":[0],"editListMatchesPreSkip":true,"seekPrerollMilliseconds":80},"container":"fmp4","trackCount":1,"resourceCount":1,"required":true,"integrityRequired":true,"durationRequired":true,"live":false,"externalInitialization":false,"segments":false,"webm":{"version":1,"mode":"standalone-webm-audio-v1","profiles":["standalone-webm-opus","standalone-webm-vorbis"],"container":"webm","trackCount":1,"resourceCount":1,"required":true,"integrityRequired":true,"durationRequired":true,"knownClusterSizesRequired":true,"lacing":false,"live":false,"externalInitialization":false,"segments":false,"opus":{"channels":[1,2],"sampleRate":48000,"channelMappingFamilies":[0],"seekPrerollMilliseconds":80,"codecDelayMatchesPreSkip":true},"vorbis":{"channels":[1,2],"sampleRate":48000,"floorTypes":[1],"seekPrerollMilliseconds":200,"codebookEntryLimit":65536}},"webmVideo":{"version":1,"mode":"standalone-webm-video-v1","profiles":["standalone-webm-vp8","standalone-webm-vp9","standalone-webm-av1"],"container":"webm","trackCount":1,"resourceCount":1,"required":true,"integrityRequired":true,"durationRequired":true,"knownClusterSizesRequired":true,"lacing":false,"defaultVideoDurationRequired":true,"fractionalDefaultDuration":true,"initialDisplayedKeyframeRequired":true,"codecConfigurationChanges":false,"vp8":{"depths":[8],"versions":[0,1,2,3],"codecPrivateAllowed":false},"vp9":{"profiles":[0,2],"depths":[8,10],"chroma":"420"},"av1":{"profiles":["main"],"depths":[8,10],"chroma":"420","sequenceHeaderRequired":true},"live":false,"externalInitialization":false,"segments":false},"hevc":{"profiles":["Main","Main10"],"depths":[8,10],"sampleEntries":["hvc1","hev1"],"chroma":"420","nalLengthBytes":4},"av1":{"profiles":["main"],"depths":[8,10],"sampleEntries":["av01"],"chroma":"420","sequenceHeaderInConfigurationRequired":true},"vp9":{"profiles":[0,2],"depths":[8,10],"sampleEntries":["vp09"],"chroma":"420"},"flac":{"channels":[1,2],"sampleRates":[44100,48000],"bitsPerSample":[16,24],"sampleEntries":["fLaC"],"configurationBox":"dfLa","configurationVersion":0,"streamInfoBytes":34,"metadataBlocks":1,"mediaClockMatchesSampleRate":true,"sampleEntryMatchesStreamInfo":true,"maxBlockSamples":65535,"editLists":false,"seekPrerollMilliseconds":0},"rawFlac":{"version":1,"mode":"standalone-raw-flac-v1","profiles":["standalone-flac"],"container":"flac","decoderContainer":"fmp4","trackCount":1,"resourceCount":1,"channels":[1,2],"sampleRates":[44100,48000],"bitsPerSample":[16,24],"blockingStrategy":"fixed","headerCrc8":true,"frameCrc16":true,"originalsModified":false,"transcoding":false,"maxMetadataBytes":1048576,"maxFrameBytes":1048576,"maxFrames":250000,"maxAppendBytes":16777216,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false},"eac3":{"version":1,"mode":"standalone-eac3-v1","profiles":["standalone-eac3"],"container":"eac3","decoderContainer":"fmp4","codec":"eac3","channels":[1,2],"sampleRate":48000,"bitstreamId":16,"streamType":0,"substreamId":0,"blocksPerFrame":6,"samplesPerFrame":1536,"bitrateKbps":[64,128,192,384,640,1024],"constantConfigurationRequired":true,"crc":true,"lfe":false,"dependentSubstreams":false,"mixingMetadata":false,"additionalBsi":false,"joc":false,"maxFrameBytes":4096,"maxFrames":250000,"maxAppendBytes":16777216,"trackCount":1,"resourceCount":1,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"originalsModified":false,"transcoding":false},"ac3":{"version":1,"mode":"standalone-ac3-v1","profiles":["standalone-ac3"],"container":"ac3","decoderContainer":"fmp4","codec":"ac3","channels":[1,2],"sampleRate":48000,"bitstreamId":8,"blocksPerFrame":6,"samplesPerFrame":1536,"bitrateKbps":[32,40,48,56,64,80,96,112,128,160,192,224,256,320,384,448,512,576,640],"constantConfigurationRequired":true,"crc1":true,"crc2":true,"lfe":false,"eac3":false,"maxFrameBytes":2560,"maxFrames":250000,"maxAppendBytes":16777216,"trackCount":1,"resourceCount":1,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"originalsModified":false,"transcoding":false},"oggVorbis":{"version":1,"mode":"standalone-ogg-vorbis-v1","profiles":["standalone-ogg-vorbis"],"container":"ogg-vorbis","decoderContainer":"webm","codec":"vorbis","channels":[1,2],"sampleRate":48000,"vorbisVersion":0,"floorTypes":[1],"codebookEntryLimit":65536,"granuleOrigin":0,"initialTrim":false,"endTrim":"final-packet","pageCrc":true,"continuedPackets":true,"chaining":false,"multiplexing":false,"maxPacketBytes":1048576,"maxMetadataBytes":1048576,"maxPages":250000,"maxPackets":250000,"maxAppendBytes":16777216,"trackCount":1,"resourceCount":1,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"originalsModified":false,"transcoding":false},"oggOpus":{"version":1,"mode":"standalone-ogg-opus-v1","profiles":["standalone-ogg-opus"],"container":"ogg-opus","decoderContainer":"webm","codec":"opus","channels":[1,2],"sampleRate":48000,"channelMappingFamily":0,"preSkipMaxSamples":3840,"preSkipMultipleSamples":3,"seekPrerollMilliseconds":80,"granuleOrigin":0,"endTrim":"final-packet","pageCrc":true,"continuedPackets":true,"chaining":false,"multiplexing":false,"maxPacketBytes":1048576,"maxMetadataBytes":1048576,"maxPages":250000,"maxPackets":250000,"maxAppendBytes":16777216,"trackCount":1,"resourceCount":1,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"originalsModified":false,"transcoding":false},"rf64Pcm16":{"version":1,"sparsePlayback":{"version":1,"mode":"standalone-rf64-sparse-pcm16-v1","profiles":["standalone-rf64-sparse-pcm16"],"container":"rf64-sparse-pcm16","knownLengthRequired":true,"islandSeek":true,"packetFrames":16384,"maxPackets":250000,"maxRanges":128,"initialHeadPrefixRequired":true,"maxNewBytes":16777216},"rangeMap":{"version":1,"field":"rf64RangeMap","geometryOnly":true,"payloadVerified":false,"islandSeek":false,"maxIntervals":32,"timebaseDenominator":10000000},"outOfOrder":{"version":1,"mode":"prefix-gated-v1","maxRanges":128,"maxNewBytes":16777216,"playback":"confirmed-contiguous-prefix","islandSeek":false},"mode":"standalone-rf64-pcm16-v1","profiles":["standalone-rf64-pcm16"],"container":"rf64-pcm16","decoderContainer":"fmp4","codec":"pcm-s16le","formatTag":1,"bitsPerSample":[16],"channels":[1,2],"sampleRates":[44100,48000],"rf64":true,"ds64First":true,"ds64Bytes":28,"ds64SizeTable":false,"sampleCountRequired":true,"maxFileBytes":17179869184,"packetSamples":16384,"maxPackets":250000,"maxMetadataBytes":1048576,"maxChunks":64,"maxAppendBytes":16777216,"trackCount":1,"resourceCount":1,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"transcoding":false,"originalsModified":false},"rf64Pcm24":{"version":1,"sparsePlayback":{"version":1,"mode":"standalone-rf64-sparse-pcm24-v1","profiles":["standalone-rf64-sparse-pcm24"],"container":"rf64-sparse-pcm24","knownLengthRequired":true,"islandSeek":true,"packetFrames":16384,"maxPackets":250000,"maxRanges":128,"initialHeadPrefixRequired":true,"maxNewBytes":16777216},"rangeMap":{"version":1,"field":"rf64RangeMap","geometryOnly":true,"payloadVerified":false,"islandSeek":false,"maxIntervals":32,"timebaseDenominator":10000000},"outOfOrder":{"version":1,"mode":"prefix-gated-v1","maxRanges":128,"maxNewBytes":16777216,"playback":"confirmed-contiguous-prefix","islandSeek":false},"mode":"standalone-rf64-pcm24-v1","profiles":["standalone-rf64-pcm24"],"container":"rf64-pcm24","decoderContainer":"fmp4","codec":"pcm-s24le","formatTag":65534,"bitsPerSample":[24],"channels":[1,2],"sampleRates":[44100,48000],"rf64":true,"ds64First":true,"ds64Bytes":28,"ds64SizeTable":false,"sampleCountRequired":true,"maxFileBytes":17179869184,"packetSamples":16384,"maxPackets":250000,"maxMetadataBytes":1048576,"maxChunks":64,"maxAppendBytes":16777216,"trackCount":1,"resourceCount":1,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"transcoding":false,"originalsModified":false,"validBitsPerSample":[24],"channelMasks":{"mono":4,"stereo":3},"subFormat":"00000001-0000-0010-8000-00aa00389b71"},"wavExtensible24":{"version":1,"mode":"standalone-wav-extensible-pcm24-v1","profiles":["standalone-wav-extensible-pcm24"],"container":"wav-extensible-pcm24","decoderContainer":"fmp4","codec":"pcm-s24le","formatTag":65534,"fmtBytes":40,"extensionBytes":22,"bitsPerSample":[24],"validBitsPerSample":[24],"channels":[1,2],"channelMasks":{"mono":4,"stereo":3},"subFormat":"00000001-0000-0010-8000-00aa00389b71","sampleRates":[44100,48000],"sampleEntry":"in24","littleEndian":true,"riffSizeRequired":true,"dataSizeRequired":true,"metadataChunks":["JUNK","LIST","bext"],"maxMetadataBytes":1048576,"maxChunks":64,"maxPackets":250000,"packetSamples":1024,"maxAppendBytes":16777216,"trackCount":1,"resourceCount":1,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"transcoding":false,"originalsModified":false},"wavPcm24":{"version":1,"mode":"standalone-wav-pcm24-v1","profiles":["standalone-wav-pcm24"],"container":"wav-pcm24","decoderContainer":"fmp4","codec":"pcm-s24le","formatTag":1,"bitsPerSample":[24],"channels":[1,2],"sampleRates":[44100,48000],"sampleEntry":"in24","littleEndian":true,"riffSizeRequired":true,"dataSizeRequired":true,"metadataChunks":["JUNK","LIST","bext"],"maxMetadataBytes":1048576,"maxChunks":64,"maxPackets":250000,"packetSamples":1024,"maxAppendBytes":16777216,"trackCount":1,"resourceCount":1,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"transcoding":false,"originalsModified":false},"wav":{"version":1,"mode":"standalone-wav-pcm16-v1","profiles":["standalone-wav-pcm16"],"container":"wav","decoderContainer":"fmp4","codec":"pcm-s16le","formatTag":1,"bitsPerSample":[16],"channels":[1,2],"sampleRates":[44100,48000],"riffSizeRequired":true,"dataSizeRequired":true,"metadataChunks":["JUNK","LIST","bext"],"maxMetadataBytes":1048576,"maxChunks":64,"maxPackets":250000,"packetSamples":1024,"maxAppendBytes":16777216,"trackCount":1,"resourceCount":1,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"transcoding":false,"originalsModified":false},"adts":{"version":1,"mode":"standalone-adts-aac-lc-v1","profiles":["standalone-adts-aac-lc"],"container":"adts","decoderContainer":"fmp4","trackCount":1,"resourceCount":1,"channels":[1,2],"sampleRates":[44100,48000],"audioObjectType":2,"mpegVersion":4,"crcProtected":false,"rawDataBlocksPerFrame":1,"samplesPerFrame":1024,"configurationChanges":false,"maxFrameBytes":8191,"maxFrames":250000,"maxAppendBytes":16777216,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"originalsModified":false,"transcoding":false},"mp3":{"version":1,"mode":"standalone-mp3-v1","profiles":["standalone-mp3"],"container":"mp3","decoderContainer":"fmp4","mpegVersion":1,"layer":3,"channels":[1,2],"sampleRates":[44100,48000],"bitrateKbps":[32,40,48,56,64,80,96,112,128,160,192,224,256,320],"variableBitrate":true,"crcProtected":false,"freeFormat":false,"samplesPerFrame":1152,"bitReservoirBytes":511,"seekPrerollMilliseconds":250,"id3v2Versions":[3,4],"id3v1":true,"maxMetadataBytes":1048576,"xingInfoVbri":false,"gaplessTrim":false,"maxFrameBytes":1441,"maxFrames":250000,"maxAppendBytes":16777216,"trackCount":1,"resourceCount":1,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"transcoding":false,"originalsModified":false},"mp3Indexed":{"version":1,"mode":"standalone-mp3-indexed-v1","profiles":["standalone-mp3-indexed"],"container":"mp3-indexed","decoderContainer":"fmp4","mpegVersion":1,"layer":3,"channels":[1,2],"sampleRates":[44100,48000],"headerTypes":["Xing","Info","VBRI"],"frameCounterRequired":true,"byteCounterRequ)"
R"(ired":true,"countersCheckedAtComplete":true,"encoderDelayMetadataReported":true,"encoderTagCrcVerified":false,"encoderTagValidation":{"version":1,"mode":"lame-info-tag-crc16-v1","opportunistic":true,"requiredForPlayback":false,"headerRevision":0,"encoderPrefixes":["LAME","Lavc","Lavf"],"crc16Polynomial":"0xa001","crc16Initial":0,"musicCrcVerified":false,"trimPlan":{"analysisOnly":true,"decoderPolicy":"ffmpeg-mpeg1-layer3-529-v1","decoderDelaySamples":529,"gaplessPlayback":false}},"gaplessTrimApplied":false,"timeline":"encoded-samples","indexFrameDecoded":false,"seekPrerollMilliseconds":250,"maxFrameBytes":1441,"maxFrames":250000,"maxAppendBytes":16777216,"integrityRequired":true,"durationRequired":true,"live":false,"segments":false,"transcoding":false,"originalsModified":false,"trackCount":1,"resourceCount":1,"required":true,"crcProtected":false,"maxMetadataBytes":1048576,"samplesPerFrame":1152},"m4a":{"version":1,"mode":"standalone-indexed-m4a-aac-v1","profiles":["standalone-indexed-m4a-aac"],"container":"m4a","decoderContainer":"fmp4","audioCodecs":["aac-lc","he-aac"],"sampleRates":[44100,48000],"channels":[1,2],"aacFrameSamples":[1024,2048],"trackCount":1,"resourceCount":1,"knownLengthRequired":true,"durationRequired":true,"zeroTimestampOriginRequired":true,"integrityRequired":true,"headOrConfirmedTailIndex":true,"maxMetadataBytes":1048576,"maxPackets":250000,"maxAppendBytes":16777216,"maxRanges":2,"externalDataReferences":false,"configurationChanges":false,"live":false,"segments":false,"transcoded":false,"originalsModified":false,"exactPcmWindow":true}},"profiles":["standalone-indexed-m4a-aac","standalone-rf64-pcm16","standalone-rf64-pcm24","standalone-rf64-sparse-pcm16","standalone-rf64-sparse-pcm24","standalone-wav-extensible-pcm24","standalone-wav-pcm24","standalone-eac3","standalone-ac3","standalone-ogg-vorbis","standalone-ogg-opus","standalone-wav-pcm16","standalone-mp3-indexed","standalone-mp3","standalone-adts-aac-lc","standalone-flac","standalone-fmp4-flac","standalone-fmp4-hevc","standalone-fmp4-av1","standalone-fmp4-vp9","standalone-webm-vp8","standalone-webm-vp9","standalone-webm-av1","standalone-webm-opus","standalone-webm-vorbis","standalone-fmp4-h264","standalone-fmp4-aac-lc","standalone-fmp4-opus","growing-tail-mp4-h264-aac-lc","growing-muxed-mp4-h264-aac-lc","growing-muxed-fmp4-h264-opus","growing-muxed-fmp4-hevc-opus","growing-muxed-fmp4-av1-opus","growing-muxed-fmp4-vp9-opus","growing-muxed-fmp4-vp9-aac-lc","growing-muxed-fmp4-av1-aac-lc","growing-muxed-fmp4-hevc-aac-lc","growing-muxed-webm-vp8-vorbis","growing-muxed-webm-vp9-vorbis","growing-muxed-webm-av1-vorbis","growing-muxed-webm-vp8-opus","growing-muxed-webm-av1-opus","growing-muxed-webm-vp9-opus","growing-muxed-fmp4-h264-aac-lc","growing-muxed-mpegts-h264-aac-lc","segmented-muxed-mpegts-h264-aac-lc","segmented-mpegts-h264-aac-lc","segmented-webm-vp8-opus","segmented-webm-vp9-opus","segmented-webm-av1-opus","segmented-fmp4-vp9-aac-lc","segmented-fmp4-h264-opus","segmented-fmp4-hevc-opus","segmented-fmp4-av1-opus","segmented-fmp4-vp9-opus","segmented-fmp4-av1-aac-lc","segmented-fmp4-hevc-aac-lc","segmented-fmp4-h264-aac-lc","separate-fmp4-h264-aac-lc","separate-fmp4-hevc-aac-lc","separate-fmp4-av1-aac-lc","separate-fmp4-vp9-aac-lc","separate-fmp4-h264-opus","separate-fmp4-hevc-opus","separate-fmp4-av1-opus","separate-fmp4-vp9-opus","separate-webm-vp9-opus","separate-webm-av1-opus","separate-fmp4-webm-h264-opus","separate-fmp4-webm-hevc-opus","separate-fmp4-webm-av1-opus","separate-fmp4-webm-vp9-opus","separate-webm-fmp4-vp9-aac-lc","separate-webm-fmp4-av1-aac-lc","separate-webm-fmp4-vp9-opus","separate-webm-fmp4-av1-opus","separate-webm-vp8-opus","separate-webm-vp8-vorbis","separate-webm-vp9-vorbis","separate-webm-av1-vorbis","separate-fmp4-webm-h264-vorbis","separate-fmp4-webm-hevc-vorbis","separate-fmp4-webm-av1-vorbis","separate-fmp4-webm-vp9-vorbis","separate-webm-fmp4-vp8-aac-lc","separate-webm-fmp4-vp8-opus"],"mixedContainers":true,"integrity":{"algorithm":"sha256","externalIndex":{"version":1,"format":"sha256-blocks-le-v1","maxBytes":180224,"maxRecords":4096,"recordBytes":44,"metadataOnlyValidation":true,"playbackContainers":["rf64-pcm16","rf64-pcm24","rf64-sparse-pcm16","rf64-sparse-pcm24"]},"maxBlockBytes":4194304,"maxBlocksPerResource":4096,"confirmedRangesCovered":true,"verifiedBeforeDecoder":true,"readChunkBytes":65536,"boundedReadAudit":true},"vorbisChannels":[1,2],"vorbisSampleRate":48000,"vorbisFloorTypes":[1],"vorbisCodebookEntryLimit":65536,"vorbisSeekPrerollMilliseconds":200,"containers":["rf64-pcm16","rf64-pcm24","rf64-sparse-pcm16","rf64-sparse-pcm24","wav-extensible-pcm24","wav-pcm24","eac3","ac3","ogg-vorbis","ogg-opus","wav","fmp4","webm","mpegts","mpegts-muxed","mpegts-growing","fmp4-muxed","webm-muxed","mp4-muxed","mp4-tail","flac","adts","mp3","mp3-indexed"],"webm":{"videoCodecs":["vp8","vp9","av1"],"audioCodecs":["opus","vorbis"],"knownClusterSizesRequired":true,"lacing":false,"defaultVideoDurationRequired":true,"clusterLimitBytes":16777216,"fractionalDefaultDuration":true,"sampleEndRounding":"floor-per-packet-to-100ns"},"audioCodecs":["aac-lc","opus","vorbis"],"opusChannels":[1,2],"opusChannelMappingFamilies":[0],"opusSampleRate":48000,"opusPrerollMilliseconds":80,"opusEditListRequired":true,"videoCodecs":["h264","hevc","av1","vp9","vp8"],"vp9Profiles":[0,2],"vp9BitDepths":[8,10],"vp9SampleEntries":["vp09"],"av1Profiles":["main"],"av1BitDepths":[8,10],"av1SampleEntries":["av01"],"av1SequenceHeaderInConfigurationRequired":true,"hevcProfiles":["main","main10"],"hevcBitDepths":[8,10],"hevcSampleEntries":["hvc1","hev1"],"trackCount":2,"trackCountMin":1,"trackCountMax":13,"mediaTrackCountMax":9,"audioTrackLimit":8,"multiAudio":true,"coverMetadataOnly":true,"subtitles":{"containers":["srt"],"codecs":["srt"],"encoding":"utf-8","trackLimit":4,"completeFileRequired":true,"lateCompletion":true,"optionalErrorIsolation":true,"retainsValidatedCopyOnSourceError":true,"sizeLimitBytes":4194304},"audioTracksRequired":false,"optionalAudio":{"completeFileRequired":false,"selectedTrackBuffering":true,"minimumReadySeconds":5,"lateCompletion":true,"pendingErrorIsolation":true,"activeResourceErrorsFatal":false,"activeOptionalAudioErrorsIsolated":true,"requiredPrimaryAudio":true},"metadataApplied":true,"metadata":{"chapters":true,"lateRevision":true,"title":true,"maxChapters":128},"separateResourcesRequired":false,"durationRequired":true,"timebase":{"numerator":1,"denominator":10000000},"negativeTimestampOffset":false,"muxed":true,"segments":true,"segmentedPlayback":{"mode":"segmented-fmp4-h264-aac-lc","profiles":["segmented-fmp4-h264-aac-lc","segmented-fmp4-hevc-aac-lc","segmented-fmp4-av1-aac-lc","segmented-fmp4-vp9-aac-lc","segmented-fmp4-h264-opus","segmented-fmp4-hevc-opus","segmented-fmp4-av1-opus","segmented-fmp4-vp9-opus"],"videoCodecs":["h264","hevc","av1","vp9"],"hevcProfiles":["main","main10"],"hevcBitDepths":[8,10],"hevcSampleEntries":["hvc1","hev1"],"completeSegmentsRequired":true,"discontinuity":false,"configurationChanges":false,"timestampRebasing":false,"live":false,"trackCount":2,"maxInitBytes":1048576,"maxSegmentBytes":16777216,"av1Profiles":["main"],"av1BitDepths":[8,10],"av1SampleEntries":["av01"],"av1SequenceHeaderInConfigurationRequired":true,"vp9Profiles":[0,2],"vp9BitDepths":[8,10],"vp9SampleEntries":["vp09"],"audioCodecs":["aac-lc","opus"],"opusChannels":[1,2],"opusChannelMappingFamilies":[0],"opusSampleRate":48000,"opusPrerollMilliseconds":80,"opusEditListRequired":true,"catalog":{"mode":"paged-fmp4-v1","maxPages":128,"maxPageBytes":65536,"maxResources":8192,"maxSegmentsPerTrack":4096,"maxOpenResources":8,"integrityRequired":true,"pageIntegrity":"sha256","publishedPagesImmutable":true,"retainAllPublishedResourcesUntilRelease":true,"validation":"probe-with-sessionDirectory"},"webm":{"mode":"segmented-webm-vp9-opus","profiles":["segmented-webm-vp8-opus","segmented-webm-vp9-opus","segmented-webm-av1-opus"],"videoCodecs":["vp8","vp9","av1"],"audioCodecs":["opus"],"vp9Profiles":[0,2],"vp9BitDepths":[8,10],"av1Profiles":["main"],"av1BitDepths":[8,10],"opusChannels":[1,2],"opusChannelMappingFamilies":[0],"opusSampleRate":48000,"opusPrerollMilliseconds":80,"timestampScaleNanoseconds":1000000,"maxTimelineGapTicks":10000,"externalInitializationRequired":true,"unknownSegmentSizeRequired":true,"completeClustersRequired":true,"videoSegmentStartsWithKeyframe":true,"lacing":false,"discontinuity":false,"configurationChanges":false,"timestampRebasing":false,"live":false,"trackCount":2,"maxInitBytes":1048576,"maxSegmentBytes":16777216,"maxSamplesPerSegment":65536,"catalog":{"mode":"paged-webm-v1","maxPages":128,"maxPageBytes":65536,"maxResources":8192,"maxSegmentsPerTrack":4096,"maxOpenResources":8,"integrityRequired":true,"pageIntegrity":"sha256","publishedPagesImmutable":true,"retainAllPublishedResourcesUntilRelease":true,"validation":"probe-with-sessionDirectory"}},"mpegts":{"mode":"segmented-mpegts-h264-aac-lc","profiles":["segmented-mpegts-h264-aac-lc"],"videoCodecs":["h264"],"audioCodecs":["aac-lc"],"avcProfiles":["baseline","main","high"],"videoBitDepths":[8],"chromaSubsampling":"420","progressiveVideo":true,"fixedFrameRateRequired":true,"explicitVuiTimingRequired":true,"audRequired":true,"videoSegmentStartsWithIdr":true,"oneVideoAccessUnitPerPes":true,"aacRates":[32000,44100,48000],"aacChannels":[1,2],"adtsCrc":false,"externalInitializationRequired":true,"initialization":"single-program-pat-pmt","separateTracksRequired":true,"trackCount":2,"originInTimestampOffset":true,"clockBits":33,"clockRollover":false,"completeSegmentsRequired":true,"integrityRequired":true,"decoderContainer":"fmp4","discontinuity":false,"configurationChanges":false,"timestampRebasing":false,"live":false,"maxInitBytes":1048576,"maxSegmentBytes":16777216,"maxPesBytes":4194304,"maxSamplesPerSegment":65536,"maxIndexSamples":2000000,"maxIndexRanges":2000000,"catalog":{"mode":"paged-mpegts-v1","maxPages":128,"maxPageBytes":65536,"maxResources":8192,"maxSegmentsPerTrack":4096,"maxOpenResources":8,"integrityRequired":true,"pageIntegrity":"sha256","publishedPagesImmutable":true,"retainAllPublishedResourcesUntilRelease":true,"validation":"probe-with-sessionDirectory"},"muxed":{"mode":"segmented-muxed-mpegts-h264-aac-lc","profiles":["segmented-muxed-mpegts-h264-aac-lc"],"containerHint":"mpegts-muxed","container":"mpegts","logicalTrackCount":2,"programCount":1,"elementaryStreamCount":2,"videoCodecs":["h264"],"audioCodecs":["aac-lc"],"pcrOnVideoPid":true,"sharedInitializationResourceRequired":true,"sharedMediaResourcesRequired":true,"completeSegmentsRequired":true,"integrityRequired":true,"decoderContainer":"fmp4","segmentsOnly":true,"growingSingleResource":false,"discontinuity":false,"configurationChanges":false,"timestampRebasing":false,"live":false,"catalog":{"mode":"paged-muxed-mpegts-v1","maxPages":128,"maxPageBytes":65536,"maxResources":8192,"maxSegmentsPerTrack":4096,"maxOpenResources":8,"integrityRequired":true,"pageIntegrity":"sha256","publishedPagesImmutable":true,"retainAllPublishedResourcesUntilRelease":true,"validation":"probe-with-sessionDirectory"}},"growing":{"mode":"growing-muxed-mpegts-h264-aac-lc","containerHint":"mpegts-growing","container":"mpegts","logicalTrackCount":2,"physicalResourceCount":1,"videoCodecs":["h264"],"audioCodecs":["aac-lc"],"initialization":"inline-single-program-pat-pmt","sdt":true,"pcrOnVideoPid":true,"contiguousConfirmedPrefixRequired":true,"integrityRequired":true,"decoderContainer":"fmp4","growingSingleResource":true,"closedGopPublication":true,"oneVideoAccessUnitPerPes":true,"partialPacketsWait":true,"partialPesWait":true,"durationRequired":true,"maxAppendBytes":16777216,"maxGopBytes":16777216,"maxPesBytes":4194304,"maxInitBytes":1048576,"readChunkBytes":65536,"discontinuity":false,"configurationChanges":false,"timestampRebasing":false,"clockRollover":false,"live":false,"catalog":false}}},"live":false,"initializationLimitBytes":1048576,"muxedContainers":["mpegts","fmp4","webm","mp4"],"muxedPlay)"
R"(back":{"fmp4":{"mode":"growing-muxed-fmp4-h264-aac-lc","containerHint":"fmp4-muxed","physicalResourceCount":1,"logicalTrackCount":2,"videoCodecs":["h264","hevc","av1","vp9"],"audioCodecs":["aac-lc","opus"],"integrityRequired":true,"decoderContainer":"fmp4","headMoovRequired":true,"completeFragmentsRequired":true,"defaultBaseIsMoofRequired":true,"explicitFirstRunOffsetRequired":true,"contiguousConfirmedPrefixRequired":true,"externalDataReferences":false,"nonfragmentedSampleTables":false,"sharedMdat":true,"partialFragmentsWait":true,"maxInitBytes":1048576,"maxMoofBytes":1048576,"maxMdatBytes":16777216,"maxAppendBytes":16777216,"maxFragments":8192,"maxIndexSamplesPerTrack":2000000,"readChunkBytes":65536,"durationRequired":true,"live":false,"configurationChanges":false,"segmentCatalog":false,"hevc":{"mode":"growing-muxed-fmp4-hevc-aac-lc","videoCodecs":["hevc"],"audioCodecs":["aac-lc"],"videoProfiles":["Main","Main10"],"bitDepths":[8,10],"sampleEntries":["hvc1","hev1"],"chromaSubsampling":"4:2:0","nalLengthBytes":4,"configurationChanges":false},"av1":{"mode":"growing-muxed-fmp4-av1-aac-lc","videoCodec":"av1","audioCodec":"aac-lc","profiles":["main"],"depths":[8,10],"chroma":"420","sampleEntries":["av01"],"videoCodecHintRequired":true,"sequenceHeaderInConfigurationRequired":true,"configurationChanges":false},"vp9":{"mode":"growing-muxed-fmp4-vp9-aac-lc","videoCodec":"vp9","audioCodec":"aac-lc","profiles":[0,2],"depths":[8,10],"chroma":"420","sampleEntries":["vp09"],"videoCodecHintRequired":true,"configurationChanges":false},"opus":{"mode":"growing-muxed-fmp4-opus","profiles":["growing-muxed-fmp4-h264-opus","growing-muxed-fmp4-hevc-opus","growing-muxed-fmp4-av1-opus","growing-muxed-fmp4-vp9-opus"],"audioCodec":"opus","rates":[48000],"channels":[1,2],"channelMappingFamilies":[0],"explicitVideoCodecHintRequired":true,"explicitAudioCodecHintRequired":true,"editListMatchesPreSkip":true,"mediaClock":48000,"configurationChanges":false}},"webm":{"mode":"growing-muxed-webm-vp9-opus","containerHint":"webm-muxed","physicalResourceCount":1,"logicalTrackCount":2,"videoCodecs":["vp9"],"vp9Profiles":[0,2],"videoBitDepths":[8,10],"audioCodecs":["opus"],"opusChannels":[1,2],"opusSampleRate":48000,"opusPrerollMilliseconds":80,"integrityRequired":true,"decoderContainer":"webm","timestampScaleNanoseconds":1000000,"defaultVideoDurationRequired":true,"fractionalDefaultDuration":true,"contiguousConfirmedPrefixRequired":true,"completeClustersRequired":true,"partialClustersWait":true,"lacing":false,"externalTrackReferences":false,"videoClusterKeyframeRequired":false,"initialVideoKeyframeRequired":true,"maxInitBytes":1048576,"maxClusterBytes":16777216,"maxAppendBytes":16777216,"maxClusters":8192,"maxIndexSamplesPerTrack":2000000,"readChunkBytes":65536,"maxTimelineTolerance100ns":10000,"durationRequired":true,"live":false,"configurationChanges":false,"segmentCatalog":false,"av1":{"mode":"growing-muxed-webm-av1-opus","videoCodec":"av1","audioCodec":"opus","profiles":[0],"depths":[8,10],"chroma":"420","codecHintRequired":true,"sequenceHeaderRequired":true,"initialKeyframeRequired":true,"codecConfigurationChanges":false},"vp8":{"mode":"growing-muxed-webm-vp8-opus","videoCodec":"vp8","audioCodec":"opus","depths":[8],"chroma":"420","versions":[0,1,2,3],"videoCodecHintRequired":true,"codecPrivateAllowed":false,"initialDisplayedKeyframeRequired":true,"dimensionAndScalingCheck":true,"firstPartitionBounded":true,"codecConfigurationChanges":false},"vorbis":{"mode":"growing-muxed-webm-vorbis","profiles":["growing-muxed-webm-vp8-vorbis","growing-muxed-webm-vp9-vorbis","growing-muxed-webm-av1-vorbis"],"audioCodec":"vorbis","rates":[48000],"channels":[1,2],"explicitVideoCodecHintRequired":true,"explicitAudioCodecHintRequired":true,"xiphHeaderCount":3,"headerTypes":["identification","comment","setup"],"maxHeaderBytes":1048576,"blockStateAcrossClusters":true,"seekPreRollNanoseconds":0,"classicDecoderPreroll100ns":2000000,"codecConfigurationChanges":false,"defaultCodecDelayNanoseconds":0,"maxCodecDelay":"half-largest-vorbis-block","sampleAlignedCodecDelay":true,"packetModeDurationAuthoritative":true,"discardPaddingSubtractedOnce":true}},"mp4":{"mode":"growing-muxed-mp4-h264-aac-lc","containerHint":"mp4-muxed","videoCodecs":["h264"],"audioCodecs":["aac-lc"],"physicalResourceCount":1,"logicalTrackCount":2,"headMoovRequired":true,"knownLengthRequired":true,"nonfragmentedSampleTables":true,"integrityRequired":true,"decoderContainer":"fmp4","continuousPlayback":true,"wholeSourcePlayback":true,"transcoding":false,"originalsModified":false,"maxInitBytes":1048576,"maxSamplesPerTrack":250000,"maxSampleBytes":16777216,"maxAppendBytes":16777216,"readChunkBytes":65536,"contiguousConfirmedPrefixRequired":true,"oneSizedMdatRequired":true,"qtAudioDecoderContainer":"mp4","maxProjectedInitBytes":4194304,"live":false,"configurationChanges":false,"tailIndex":{"version":1,"mode":"tail-moov-mp4-v1","playbackMode":"growing-tail-mp4-h264-aac-lc","containerHint":"mp4-tail","maxPublishedRanges":2,"mediaPrefixRequired":true,"metadataOutsideMdat":true,"indexProbe":{"version":1,"mode":"mp4-index-locator","analysisOnly":true,"playbackSupported":false,"advisoryRanges":true,"maxMetadataBytes":4194304,"maxAtoms":16,"downloadsPerformed":false}}}}})";}

class Fmp4V2Bridge {
    std::unique_ptr<LocalSegmentCatalog> catalog;
    Snapshot model;
    const uint64_t identityGeneration;
    const std::string identityWriter;
    std::atomic<uint64_t> detailsRevision;
    harvester::Snapshot legacy;
    std::shared_ptr<ResourceSource> source;
    std::unique_ptr<TsMp4Bridge> tsBridge;
    std::unique_ptr<MuxedMp4Bridge> muxedMp4;
    std::unique_ptr<IndexedMp4Bridge> indexedMp4;
    std::unique_ptr<TailMp4Bridge> tailMp4;
    std::unique_ptr<IndexedMovBridge> indexedMov;
    std::unique_ptr<MatroskaBridge> matroska;
    std::unique_ptr<MuxedWebmBridge> muxedWebm;
    std::unique_ptr<Eac3Bridge> eac3;
    std::unique_ptr<Ac3Bridge> ac3;
    std::unique_ptr<OggVorbisBridge> oggVorbis;
    std::unique_ptr<OggOpusBridge> oggOpus;
    std::unique_ptr<WavBridge> wav;
    std::unique_ptr<Wav24Bridge> wav24;
    std::unique_ptr<WavExt24Bridge> wavExt24;
    std::unique_ptr<Rf64Pcm16Bridge> rf16;
    std::unique_ptr<Rf64Pcm24Bridge> rf24;
    std::unique_ptr<RawFlacBridge> rawFlac;
    std::unique_ptr<AdtsBridge> adts;
    std::unique_ptr<M4ABridge> m4a;
    std::unique_ptr<Mp3Bridge> mp3;
    std::unique_ptr<Mp3IndexedBridge> mp3Indexed;
    std::unique_ptr<Mp3GaplessBridge> mp3Gapless;
    std::filesystem::path registry;
    std::array<std::string,harvester::MaxMediaTracks> resourceIds,trackIds,trackCodecs;
    std::array<std::vector<char>,harvester::MaxMediaTracks> initialization;
    std::array<uint64_t,harvester::MaxMediaTracks> initOffsets{};
    std::atomic<uint64_t> decoderBytes[harvester::MaxMediaTracks]{};
    std::string failure;
    std::array<std::string,harvester::MaxMediaTracks> audioErrors,audioErrorCodes;
    std::array<bool,harvester::MaxMediaTracks> optionalFailed{};
    std::string videoCodecName,audioCodecName;
    std::array<bool,harvester::MaxMediaTracks> webmMode{};
    bool segmented=false;
    std::array<SegmentLayout,harvester::MaxMediaTracks> segmentLayouts;
    std::set<std::string> validatedSegments;
    struct Subtitle {std::string id,resource,label,language,bytes,path,errorCode,error;bool defaultTrack=false,forced=false;};
    std::map<std::string,Subtitle> subtitleTracks;
    std::unique_ptr<SubtitleCache> subtitleCache;
    mutable std::mutex mutex;
    std::mutex publicationMutex;
    static bool catalogDeclared(const std::string& json) {
        return catalog_detail::Json(json,harvester::MaxManifestBytes,"$").HasMember("segmentCatalog");
    }
    static std::unique_ptr<LocalSegmentCatalog> openCatalog(const std::filesystem::path& root,const std::string& json) {
        if(Eac3Bridge::Declared(json) || Ac3Bridge::Declared(json) || OggVorbisBridge::Declared(json) || OggOpusBridge::Declared(json) || Rf64Pcm16Bridge::Declared(json) || Rf64Pcm24Bridge::Declared(json) || WavExt24Bridge::Declared(json) || Wav24Bridge::Declared(json) || WavBridge::Declared(json) || Mp3GaplessBridge::Declared(json) || Mp3IndexedBridge::Declared(json) || Mp3Bridge::Declared(json) || M4ABridge::Declared(json) || AdtsBridge::Declared(json) || RawFlacBridge::Declared(json) || TsPlaybackInput::Declared(json) || TailMp4Bridge::Declared(json) || IndexedMp4Bridge::Declared(json) || MuxedMp4Bridge::Declared(json) || MuxedWebmBridge::Declared(json))return {};
        if(!catalogDeclared(json))return {};
        auto value=std::make_unique<LocalSegmentCatalog>(root);value->publish(json);return value;
    }
    static void supported(bool ok,const char* text) {Require(ok,"mediaProfile",text,"unsupported_media");}
    static harvester::State state(const std::string& text) {
        if(text=="paused")return harvester::State::Paused;
        if(text=="merging")return harvester::State::Merging;
        if(text=="complete")return harvester::State::Complete;
        if(text=="failed")return harvester::State::Failed;
        if(text=="cancelled")return harvester::State::Cancelled;
        return harvester::State::Downloading;
    }
    static uint64_t prefix(const Resource& resource) {
        uint64_t end=0;for(const auto& range:resource.ranges){if(range.offset>end)break;end=range.offset+range.length;}return end;
    }
    static bool segmentProfile(const Snapshot& snapshot) {
        for(const auto& item:snapshot.tracks)if((item.second.kind=="video" || item.second.kind=="audio") && item.second.resource.empty())return true;
        return false;
    }
    static harvester::Snapshot mapSegments(const Snapshot& snapshot,std::array<std::string,harvester::MaxMediaTracks>* resources,
                                           std::array<std::string,harvester::MaxMediaTracks>* tracks) {
        supported(!snapshot.live && !snapshot.hasWindow && snapshot.knownDuration && snapshot.numerator==1 && snapshot.denominator==10000000 && snapshot.offset==0,
                  "Segment playback requires VOD with a known duration, 100 ns timebase and zero session offset");
        supported(snapshot.tracks.size()==2,"Segment playback currently requires exactly one video and one audio track");
        const Track* video=nullptr;const Track* audio=nullptr;
        for(const auto& item:snapshot.tracks) {
            if(item.second.kind=="video"){supported(!video,"Only one segmented video track is enabled");video=&item.second;}
            else if(item.second.kind=="audio"){supported(!audio,"Only one segmented audio track is enabled");audio=&item.second;}
        }
        supported(video && audio,"Both segmented video and audio tracks are required");
        supported(video->container==audio->container,"Segmented tracks must use the same container");
        harvester::Snapshot result;result.tracks.resize(2);result.sessionId=snapshot.id;result.generation=snapshot.generation;result.revision=snapshot.revision;
        result.duration=snapshot.duration;result.timestampOffset=0;result.state=state(snapshot.state);std::set<std::string> used;
        const Track* ordered[2]={video,audio};
        for(size_t i=0;i<2;++i) {
            const auto& track=*ordered[i];const auto layout=BuildSegmentLayout(snapshot,track);
            supported(used.insert(layout.initialization).second,"Segmented tracks need independent initialization resources");
            for(const auto& segment:track.segments)supported(used.insert(segment.resource).second,"Segmented tracks need distinct media resources");
            auto& output=result.tracks[i];output.path=snapshot.resources.at(layout.initialization).name;output.container=track.container=="webm"?"webm":i?"m4a":"mp4";
            output.required=true;output.fragmented=true;output.initializationReady=layout.initialized;output.available=layout.available;
            output.total=layout.complete?layout.available:0;output.state=state(track.state);
            if(resources)(*resources)[i]=layout.initialization;if(tracks)(*tracks)[i]=track.id;
        }
        supported(used.size()==snapshot.resources.size(),"Segment playback accepts only resources referenced by its two tracks");
        return result;
    }
    static harvester::Snapshot mapStandalone(const Snapshot& snapshot,std::array<std::string,harvester::MaxMediaTracks>* resources,std::array<std::string,harvester::MaxMediaTracks>* tracks) {
        supported(snapshot.tracks.size()==1 && snapshot.resources.size()==1 && !snapshot.live && !snapshot.hasWindow && snapshot.knownDuration && snapshot.numerator==1 && snapshot.denominator==10000000 && snapshot.offset>=0,"Standalone playback requires known-duration VOD and one resource");
        const auto& t=snapshot.tracks.begin()->second;
        supported(!snapshot.offset || (t.container=="webm" && t.kind=="audio" && t.codec=="opus"),
                  "This standalone profile requires zero timestamp offset");
        supported(t.required && (t.kind=="video" || t.kind=="audio") && ((t.container=="fmp4" && (t.kind=="audio"?(t.codec=="aac-lc" || t.codec=="opus" || t.codec=="flac"):(t.codec=="h264" || t.codec=="hevc" || t.codec=="av1" || t.codec=="vp9"))) || (t.container=="webm" && (t.kind=="audio"?(t.codec=="opus" || t.codec=="vorbis"):(t.codec=="vp8" || t.codec=="vp9" || t.codec=="av1")))) && !t.resource.empty() && t.initialization.empty() && t.segments.empty(),"Standalone requires one explicit supported scalar media track");
        const auto& r=snapshot.resources.at(t.resource);supported(!r.retired,"Standalone resource was retired");Require(r.integrity,"standalone","Standalone playback requires SHA-256","integrity-required");
        uint64_t end=0;for(const auto& range:r.ranges){supported(range.offset==end,"Standalone media requires a contiguous confirmed prefix");end+=range.length;}
        harvester::Snapshot result;result.tracks.resize(1);result.sessionId=snapshot.id;result.generation=snapshot.generation;result.revision=snapshot.revision;result.duration=snapshot.duration;result.timestampOffset=snapshot.offset;result.state=state(snapshot.state);
        auto& out=result.tracks[0];out.audio=t.kind=="audio";out.path=r.name;out.container=t.container=="webm"?"webm":out.audio?"m4a":"mp4";out.required=true;out.fragmented=true;out.initializationReady=t.initializationReady;out.available=end;out.total=r.known?r.length:0;out.state=state(t.state);
        if(resources)(*resources)[0]=r.id;if(tracks)(*tracks)[0]=t.id;return result;
    }
    static harvester::Snapshot map(const Snapshot& snapshot,std::array<std::string,harvester::MaxMediaTracks>* resources=nullptr,std::array<std::string,harvester::MaxMediaTracks>* tracks=nullptr) {
        if(snapshot.tracks.size()==1)return mapStandalone(snapshot,resources,tracks);
        if(segmentProfile(snapshot))return mapSegments(snapshot,resources,tracks);
        supported(!snapshot.live && !snapshot.hasWindow && snapshot.knownDuration && snapshot.numerator==1 && snapshot.denominator==10000000 && snapshot.offset>=0,
                  "Media v2 requires VOD, known duration, 100 ns timebase and nonnegative offset");
        supported(snapshot.tracks.size()>=2 && snapshot.tracks.size()<=harvester::MaxMediaTracks+4,"Use one video and one to eight separate audio resources");
        std::vector<const Track*> ordered;const Track* video=nullptr;unsigned defaults=0,subtitles=0;std::set<std::string> resourcesUsed;
        for(const auto& item:snapshot.tracks){const auto& t=item.second;
            supported(!t.resource.empty() && t.segments.empty() && t.initialization.empty() && resourcesUsed.insert(t.resource).second,"Each track needs a distinct resource without segments/external init");
            if(t.kind=="subtitle"){supported(++subtitles<=4 && !t.required && t.container=="srt" && (t.codec.empty() || t.codec=="srt") && snapshot.offset==0,"Only optional UTF-8 SRT at zero timestamp offset is enabled");continue;}
            supported(t.kind=="video" || t.kind=="audio","Unsupported track kind");
            if(t.kind=="video"){supported(!video,"Only one video track is enabled");video=&t;}
            else if(t.defaultTrack)++defaults;
        }
        CheckSeparateCover(snapshot,resourcesUsed);
        supported(video && video->required && defaults<=1,"Required video and at most one default audio track are needed");ordered.push_back(video);
        for(const auto& item:snapshot.tracks)if(item.second.kind=="audio" && item.second.defaultTrack){supported(item.second.required,"The default audio track must be required");ordered.push_back(&item.second);}
        for(const auto& item:snapshot.tracks)if(item.second.kind=="audio" && item.second.required && !item.second.defaultTrack)ordered.push_back(&item.second);
        supported(ordered.size()>=2,"At least one required primary audio track is needed");
        for(const auto& item:snapshot.tracks)if(item.second.kind=="audio" && !item.second.required)ordered.push_back(&item.second);
        supported(ordered.size()>=2 && ordered.size()<=harvester::MaxMediaTracks,"One video and one to eight audio tracks are required");
        harvester::Snapshot result;result.tracks.resize(ordered.size());result.sessionId=snapshot.id;result.generation=snapshot.generation;result.revision=snapshot.revision;
        result.duration=snapshot.duration;result.timestampOffset=snapshot.offset;result.state=state(snapshot.state);std::set<std::string> ids;
        for(size_t index=0;index<ordered.size();++index){const auto& track=*ordered[index];
            supported(!track.resource.empty() && track.segments.empty() && track.initialization.empty(),"All media tracks must be separate; segments/external init are unsupported");
            const bool webm=track.container=="webm";
            supported((webm || track.container=="fmp4") && (track.codec.empty() || (webm?(index?(track.codec=="opus" || track.codec=="vorbis"):track.codec=="vp8" || track.codec=="vp9" || track.codec=="av1"):(index?(track.codec=="aac-lc" || track.codec=="opus"):track.codec=="h264" || track.codec=="hevc" || track.codec=="av1" || track.codec=="vp9"))),"Unsupported codec/container profile");
            const auto& resource=snapshot.resources.at(track.resource);supported(!resource.retired && ids.insert(resource.id).second,"Tracks need distinct non-retired resources");
            auto& output=result.tracks[index];output.path=resource.name;output.container=webm?"webm":index?"m4a":"mp4";
            output.required=track.required;output.fragmented=true;output.initializationReady=track.initializationReady;output.available=prefix(resource);output.total=resource.known?resource.length:0;output.state=state(track.state);
            if(resources)(*resources)[index]=resource.id;if(tracks)(*tracks)[index]=track.id;
        }
        return result;
    }
    ResourceRead resourceRead(int track,uint64_t offset,void* buffer,size_t count) {
        return segmented?ReadSegmentStream(*source,segmentLayouts[track],offset,buffer,count):source->read(resourceIds[track],offset,buffer,count);
    }
    bool exact(int track,uint64_t offset,void* buffer,size_t count) {
        auto* out=static_cast<char*>(buffer);
        while(count) {
            const auto size=(std::min)(count,size_t(65536));const auto read=resourceRead(track,offset,out,size);
            // Admission may race another source's receipt retirement. Keep the
            // retryable registry result instead of reporting an invalid header.
            if(read.code=="reader_registry_busy")throw Error(read.code.c_str(),"resourceIo",read.reason.c_str());
            if(!read.data() || read.bytes!=size)return false;
            out+=size;offset+=size;count-=size;
        }
        return true;
    }
    static harvester::BoxData descriptor(harvester::BoxData bytes,uint8_t tag) {
        supported(bytes.size>=2 && bytes.data[0]==tag,"Unsupported AAC descriptor layout");
        size_t at=1,length=0;bool ended=false;
        for(unsigned i=0;i<4 && at<bytes.size;++i) {const auto value=bytes.data[at++];length=(length<<7)|(value&127);if(!(value&128)){ended=true;break;}}
        supported(ended && length<=bytes.size-at,"Truncated AAC descriptor");return bytes.Slice(at,length);
    }
    static void hevcConfiguration(harvester::BoxData config,bool completeArrays) {
        harvester::HEVCConfiguration(config.data,config.size,completeArrays,supported);
    }

    static void av1Configuration(harvester::BoxData config) {
        harvester::AV1Configuration(config.data,config.size,supported);
    }
    static void vp9Configuration(harvester::BoxData config) {
        // VP Codec ISO BMFF binding: FullBox v1, fixed record, no codec init data.
        supported(config.size==12 && config.U32(0)==0x01000000,"Invalid VP9 configuration length/version/flags");
        const auto* b=config.data;const unsigned profile=b[4],depth=b[6]>>4,chroma=(b[6]>>1)&7;
        supported((profile==0 && depth==8) || (profile==2 && depth==10),"Only VP9 Profile 0/8-bit and Profile 2/10-bit are enabled");
        supported(chroma<=1,"Only VP9 4:2:0 is enabled");
        const auto level=b[5];
        supported(level==0 || level==10 || level==11 || level==20 || level==21 || level==30 || level==31 || level==40 || level==41 || level==50 || level==51 || level==52 || level==60 || level==61 || level==62,"Invalid VP9 level");
        supported(b[7]==1 || b[7]==2 || (b[7]>=4 && b[7]<=12) || b[7]==22,"Reserved VP9 colour primaries");
        supported(b[8]==1 || b[8]==2 || (b[8]>=4 && b[8]<=18),"Reserved VP9 transfer characteristics");
        supported(b[9]==1 || b[9]==2 || (b[9]>=4 && b[9]<=14),"Invalid VP9 matrix for 4:2:0");
        supported(b[10]==0 && b[11]==0,"VP9 codec initialization data must be empty");
    }
    static void opusConfiguration(harvester::BoxData sample,harvester::BoxData config,harvester::BoxData movie) {
        supported(config.size==11 && config.data[0]==0,"Invalid Opus configuration size/version");
        const auto channels=config.data[1];
        supported((channels==1 || channels==2) && config.data[10]==0,"Only Opus mono/stereo mapping family 0 is enabled");
        supported(sample.U32(16)==(uint32_t(channels)<<16 | 16) && sample.U32(24)==(48000u<<16),"Invalid Opus sample-entry channels/size/rate");
        const auto media=movie.One("trak").One("mdia");const auto mdhd=media.One("mdhd");
        supported(mdhd.size>=4 && mdhd.data[0]<=1 && mdhd.U32(mdhd.data[0]?20:12)==48000,"Opus requires a 48 kHz media clock");
        const auto edit=movie.One("trak").One("edts").One("elst");
        supported(edit.size>=8 && edit.data[0]<=1 && !(edit.U32(0)&0xffffff) && edit.U32(4)==1,"Opus requires one media edit");
        const bool wide=edit.data[0]!=0;
        supported(edit.size==(wide?28u:20u),"Invalid Opus edit-list length");
        const auto start=wide?edit.U64(16):uint64_t(edit.U32(12));
        const auto skip=(uint32_t(config.data[2])<<8)|config.data[3];
        supported(start==skip && edit.U32(wide?24:16)==0x00010000,"Opus media edit must match pre-skip with unit rate");
    }
    static void flacConfiguration(harvester::BoxData sample,harvester::BoxData config,harvester::BoxData movie) {
        // Xiph isoflac + RFC 9639 STREAMINFO; entropy decoding stays in the backend.
        supported(config.size==42 && config.U32(0)==0 && config.U32(4)==0x80000022,"FLAC requires version-zero dfLa with one final 34-byte STREAMINFO");
        const auto info=config.Slice(8,34);const auto* b=info.data;
        const unsigned minimum=(unsigned(b[0])<<8)|b[1],maximum=(unsigned(b[2])<<8)|b[3];
        supported(minimum>=16 && minimum<=maximum,"Invalid FLAC block-size bounds");
        const unsigned minFrame=(unsigned(b[4])<<16)|(unsigned(b[5])<<8)|b[6],maxFrame=(unsigned(b[7])<<16)|(unsigned(b[8])<<8)|b[9];
        supported(!minFrame || !maxFrame || minFrame<=maxFrame,"Invalid FLAC frame-size bounds");
        const auto fields=info.U64(10);const auto rate=uint32_t(fields>>44);const auto channels=uint32_t((fields>>41)&7)+1,bits=uint32_t((fields>>36)&31)+1;
        supported((rate==44100 || rate==48000) && channels<=2 && (bits==16 || bits==24),"Only FLAC mono/stereo 44.1/48 kHz 16/24-bit is enabled");
        supported(sample.U32(16)==(channels<<16 | bits) && sample.U32(24)==(rate<<16),"FLAC sample entry disagrees with STREAMINFO");
        const auto track=movie.One("trak"),media=track.One("mdia"),mdhd=media.One("mdhd");
        supported(mdhd.size>=4 && mdhd.data[0]<=1 && mdhd.U32(mdhd.data[0]?20:12)==rate,"FLAC media clock must equal its sample rate");
        supported(!track.One("edts",true).data,"FLAC standalone edits are not enabled");
    }
    static std::string codec(int track,harvester::BoxData movie,bool quickTime=false) {
        auto media=movie.One("trak").One("mdia");auto minf=media.One("minf");
        auto dref=minf.One("dinf").One("dref");supported(dref.size>=8 && dref.U32(4)==1,"External media references are not supported");
        auto url=dref.Slice(8,dref.size-8).One("url ");supported(url.size==4 && url.U32(0)==1,"External media references are not supported");
        auto descriptions=minf.One("stbl").One("stsd");supported(descriptions.size>=8 && descriptions.U32(4)==1,"Only one codec configuration is supported");
        auto entries=descriptions.Slice(8,descriptions.size-8).Children();
        supported(entries.size()==1,"Expected exactly one sample entry");
        const auto type=entries.front().first;const auto sample=entries.front().second;
        supported(sample.size>=8 && sample.data[6]==0 && sample.data[7]==1,"Invalid media data reference index");
        if(!track) {
            if(quickTime && type==harvester::FourCC("mp4v")) {
                supported(sample.size>=78,"Truncated MPEG-4 Visual description");
                const auto children=sample.Slice(78,sample.size-78);
                supported(!children.One("sinf",true).data,"Encrypted MOV is unsupported");
                const auto esds=children.One("esds");
                auto es=descriptor(esds.Slice(4,esds.size-4),3);
                supported(esds.U32(0)==0 && es.size>=3 && es.data[2]==0,"Invalid MPEG-4 Visual ES descriptor");
                const auto config=descriptor(es.Slice(3,es.size-3),4);
                supported(config.size>=13 && config.data[0]==0x20 && (config.data[1]>>2)==4,"Expected MPEG-4 Visual stream configuration");
                const auto vol=descriptor(config.Slice(13,config.size-13),5);
                supported(vol.size>=8 && vol.size<=4096,"Invalid MPEG-4 Visual configuration size");
                bool hasVol=false;
                for(size_t i=0;i+8<=vol.size;++i){
                    if(vol.data[i] || vol.data[i+1] || vol.data[i+2]!=1)continue;
                    const auto code=vol.data[i+3];
                    supported(code!=0xb6,"Unexpected picture in MPEG-4 Visual configuration");
                    if(code>=0x20 && code<=0x2f)hasVol=true;
                }
                supported(hasVol,"Missing MPEG-4 Visual VOL configuration");
                return "mpeg4-part2";
            }
            supported(type==harvester::FourCC("avc1") || type==harvester::FourCC("hvc1") || type==harvester::FourCC("hev1") || type==harvester::FourCC("av01") || type==harvester::FourCC("vp09"),"Unsupported video sample entry");
            supported(sample.size>=78,"Truncated video sample entry");auto children=sample.Slice(78,sample.size-78);
            supported(!children.One("sinf",true).data,"Encrypted video is unsupported");
            if(type==harvester::FourCC("avc1")) {
                auto config=children.One("avcC");
                supported(config.size>=7 && config.data[0]==1,"Invalid AVC initialization");
                return "h264";
            }
            if(type==harvester::FourCC("av01")) {
                av1Configuration(children.One("av1C"));return "av1";
            }
            if(type==harvester::FourCC("vp09")) {
                vp9Configuration(children.One("vpcC"));return "vp9";
            }
            hevcConfiguration(children.One("hvcC"),type==harvester::FourCC("hvc1"));
            return "hevc";
        }else {
            supported(type==harvester::FourCC("mp4a") || type==harvester::FourCC("Opus") || type==harvester::FourCC("fLaC"),"Unsupported audio sample entry");
            supported(sample.size>=28 && sample.data[8]==0 && sample.data[9]==0,"Only version-zero audio sample entries are supported");
            auto children=sample.Slice(28,sample.size-28);supported(!children.One("sinf",true).data,"Encrypted audio is unsupported");
            if(type==harvester::FourCC("fLaC")) {
                supported(!children.Children().empty() && children.Children().front().first==harvester::FourCC("dfLa"),"FLAC requires dfLa as its first sample-entry child");
                flacConfiguration(sample,children.One("dfLa"),movie);return "flac";
            }
            if(type==harvester::FourCC("Opus")) {opusConfiguration(sample,children.One("dOps"),movie);return "opus";}
            auto esds=children.One("esds");supported(esds.size>=4,"Invalid AAC initialization");auto es=descriptor(esds.Slice(4,esds.size-4),3);
            supported(es.size>=3 && es.data[2]==0,"External/dependent AAC descriptors are unsupported");auto config=descriptor(es.Slice(3,es.size-3),4);
            supported(config.size>=13 && config.data[0]==0x40 && (config.data[1]>>2)==5,"Expected MPEG-4 AAC");
            auto asc=descriptor(config.Slice(13,config.size-13),5);supported(asc.size>=2 && (asc.data[0]>>3)==2,"Only AAC-LC is enabled in this media profile");
            if(quickTime) {
                harvester::aacconfig::Bits bits{asc.data,asc.size};
                bits.get(5); // AAC-LC was checked above.
                const auto rate=bits.rate();
                const auto channels=bits.get(4);
                const auto clock=media.One("mdhd");
                supported(rate && clock.U32(clock.data[0]?20:12)==rate && channels>0 && channels<=7,
                          "MOV AAC configuration disagrees with the sample clock or channel layout");
                supported(bits.get(3)==0,"Unsupported MOV AAC frame or core configuration");
                if(asc.size*8-bits.at>=16) {
                    const auto sync=bits.get(11);
                    if(sync==0x2b7)
                        supported(bits.get(5)==5 && bits.get(1)==0,"Implicit SBR is outside the MOV AAC-LC profile");
                    else supported(sync==0,"Unknown MOV AAC sync extension");
                }
            }
            return "aac-lc";
        }
    }
    void initializeWebm(int track) {
        Require(legacy.tracks[track].initializationReady,"initializationReady","Wait for WebM initialization","waiting_initialization");
        try {
            const auto info=harvester::WebMInitialization([&](uint64_t at,void* data,size_t count){return exact(track,at,data,count);},segmented?model.resources.at(resourceIds[track]).length:legacy.tracks[track].available,track || legacy.tracks[track].audio?1:0,segmented);
#ifdef __linux__
            if(legacy.tracks.size()==1 && !legacy.tracks[track].audio)
                supported(info.frameDuration>0,"Standalone WebM video requires DefaultDuration");
#endif
            const auto& declared=model.tracks.at(trackIds[track]);
            supported(declared.codec.empty() || declared.codec==info.codec,"Codec hint does not match WebM CodecID");
            trackCodecs[track]=info.codec;if(!track && !legacy.tracks[track].audio)videoCodecName=info.codec;else if(track==1 || legacy.tracks[track].audio)audioCodecName=info.codec;
            initOffsets[track]=0;initialization[track].resize(size_t(info.headerEnd));
            Require(exact(track,0,initialization[track].data(),initialization[track].size()),"initialization","Cannot read WebM initialization","source_not_ready");
        }catch(const harvester::WebMWaiting&){throw Error(segmented?"unsupported_media":"waiting_initialization","initialization",segmented?"Truncated completed WebM initialization":"Wait for complete WebM initialization");}
        catch(const Error&){throw;}catch(const std::exception& e){throw Error("unsupported_media","initialization",e.what());}
    }
    void initialize(int track) {
        if(isWebm(track)){initializeWebm(track);return;}
        Require(legacy.tracks[track].initializationReady,"initializationReady","Wait for MP4 initialization","waiting_initialization");
        const auto available=legacy.tracks[track].available;uint64_t at=0;
        while(harvester::RangeReady(at,8,available) && at<1048576) {
            unsigned char header[16]{};Require(exact(track,at,header,8),"initialization","Cannot read confirmed MP4 header","source_not_ready");
            uint64_t size=0;for(int i=0;i<4;++i)size=(size<<8)|header[i];uint64_t width=8;
            if(size==1) {Require(harvester::RangeReady(at,16,available) && exact(track,at+8,header+8,8),"initialization","Wait for extended MP4 header","waiting_initialization");size=0;for(int i=8;i<16;++i)size=(size<<8)|header[i];width=16;}
            supported(size>=width && size<=1048576,"MP4 initialization exceeds this profile's 1 MiB limit");
            Require(harvester::RangeReady(at,size,available),"initialization","Wait for complete MP4 initialization","waiting_initialization");
            if(!std::memcmp(header+4,"moov",4)) {
                auto& bytes=initialization[track];bytes.resize(size_t(size-width));initOffsets[track]=at+width;
                Require(exact(track,at+width,bytes.data(),bytes.size()),"initialization","Cannot read MP4 initialization","source_not_ready");
                try{
                    const auto actual=codec(track || legacy.tracks[track].audio?1:0,{reinterpret_cast<const uint8_t*>(bytes.data()),bytes.size()});
                    const auto& declared=model.tracks.at(trackIds[track]);
                    supported(declared.codec.empty() || declared.codec==actual,"Codec hint does not match the actual sample entry");
                    trackCodecs[track]=actual;if(!track && !legacy.tracks[track].audio)videoCodecName=actual;else if(track==1 || legacy.tracks[track].audio)audioCodecName=actual;
                }
                catch(const Error&){throw;}
                catch(const std::exception&){throw Error("unsupported_media","initialization","Invalid or unsupported fMP4 codec initialization");}
                return;
            }
            supported(std::memcmp(header+4,"mdat",4)!=0 && std::memcmp(header+4,"moof",4)!=0,"Expected a complete head moov before fragments");at+=size;
        }
        throw Error("waiting_initialization","initialization","Wait for complete MP4 initialization");
    }
    static void subtitleError(Subtitle& out,const std::string& code,const std::string& reason) {
        if(out.errorCode.empty()){out.errorCode=code;out.error=reason;}
    }
    void subtitleResourceErrors() {
        for(auto& item:subtitleTracks) {
            const auto error=source->resourceError(item.second.resource);
            if(!error.code.empty())subtitleError(item.second,error.code,error.reason);
        }
    }
    void prepareSubtitles(const Snapshot& next) {
        for(const auto& item:next.tracks){const auto& track=item.second;if(track.kind!="subtitle")continue;
            auto& out=subtitleTracks[track.id];out.id=track.id;out.resource=track.resource;out.label=track.label;out.language=track.language;out.defaultTrack=track.defaultTrack;out.forced=track.forced;
            if(!out.errorCode.empty())continue; // Immutable published resource: do not retry bad bytes.
            const auto& resource=next.resources.at(track.resource);
            if(track.state=="failed" || track.state=="cancelled" || resource.state=="failed" || resource.state=="cancelled" || resource.retired) {
                subtitleError(out,"resource-failed","Optional SRT failed, was cancelled or retired");continue;
            }
            if(track.state!="complete" || resource.state!="complete")continue;
            try {
                Require(track.initializationReady && resource.known && resource.length>0 && resource.length<=MaxSrtBytes && prefix(resource)==resource.length,"subtitles","SRT requires a complete bounded resource","unsupported_media");
                std::string bytes(size_t(resource.length),'\0');size_t at=0;
                while(at<bytes.size()) {
                    const auto result=source->read(resource.id,at,&bytes[at],(std::min)(size_t(65536),bytes.size()-at));
                    if(!result.data() || !result.bytes)throw Error(result.code.empty()?"source_not_ready":result.code.c_str(),"subtitles",result.reason.empty()?"Cannot read complete SRT":result.reason.c_str());
                    at+=result.bytes;
                }
                if(!out.path.empty()){Require(out.bytes==bytes,"subtitles","Published SRT bytes changed","source_rewritten");continue;}
                const auto checked=CheckedSrt(bytes,next.duration);
                if(!subtitleCache)subtitleCache=std::make_unique<SubtitleCache>(registry);
                out.path=subtitleCache->write(checked).u8string();out.bytes=std::move(bytes);
            }catch(const Error& error) {
                // Parsing, local I/O and materialization errors belong to this
                // optional track. Required A/V and snapshot validation stay strict.
                if(error.code=="cancelled")throw;
                subtitleError(out,error.code,error.what());
            }
        }
        subtitleResourceErrors();
    }
    void audioFailure(size_t i,const std::string& code,const std::string& reason) {
        if(audioErrorCodes[i].empty()){audioErrorCodes[i]=code;audioErrors[i]=reason;}
        optionalFailed[i]=true;
        legacy.tracks[i].initializationReady=false;
    }
    void markOptionalFailures() {
        for(size_t i=1;i<legacy.tracks.size();++i) {
            if(legacy.tracks[i].required || optionalFailed[i])continue;
            const auto& track=model.tracks.at(trackIds[i]);
            const auto& resource=model.resources.at(resourceIds[i]);
            if(track.state=="failed" || track.state=="cancelled" || resource.state=="failed" || resource.state=="cancelled")
                audioFailure(i,"resource-failed","Optional audio writer failed or cancelled");
            const auto error=source->resourceError(resourceIds[i]);
            if(!error.code.empty())audioFailure(i,error.code,error.reason);
        }
    }
    void prepareAudio() {
        markOptionalFailures();
        for(size_t i=1;i<legacy.tracks.size();++i) {
            auto& out=legacy.tracks[i];if(out.required)continue;
            out.initializationReady=false;
            if(optionalFailed[i] || !audioErrorCodes[i].empty())continue;
            if(!initialization[i].empty()){out.initializationReady=true;continue;}
            const auto& track=model.tracks.at(trackIds[i]);const auto& resource=model.resources.at(resourceIds[i]);
            if(!track.initializationReady)continue;
            const bool complete=track.state=="complete" && resource.state=="complete";
            try {
                Require(!complete || (resource.known && resource.length && prefix(resource)==resource.length),"optionalAudio","Complete audio needs a bounded resource","source_not_ready");
                out.initializationReady=true;initialize(int(i));
                harvester::FragmentIndex index;
                index.Update([&](uint64_t at,void* data,size_t count){return exact(int(i),at,data,count);},out.available,1,complete,legacy.timestampOffset,false,false,false,trackCodecs[i]=="opus",isWebm(int(i)));
                const auto end=harvester::ReadyEnd(index.Samples(),out.available,legacy.duration);
                if(!complete && end<50000000) {
                    initialization[i].clear();trackCodecs[i].clear();out.initializationReady=false;continue;
                }
                Require(!index.Samples().empty(),"optionalAudio","Optional audio contains no validated packets","unsupported_media");
                source->activateMedia(resourceIds[i]);
            }catch(const std::exception& error) {
                const auto* typed=dynamic_cast<const Error*>(&error);if(typed && typed->code=="cancelled")throw;
                const bool waiting=!complete && typed && (typed->code=="waiting_initialization" || typed->code=="source_not_ready");
                if(!waiting)audioFailure(i,typed?typed->code:"unsupported_media",error.what());
                initialization[i].clear();trackCodecs[i].clear();out.initializationReady=false;
            }
        }
    }
    void verifyInitialization() {
        for(size_t i=0;i<legacy.tracks.size();++i) {
            if(initialization[i].empty() || optionalFailed[i])continue;
            std::vector<char> bytes(initialization[i].size());
            if(!exact(int(i),initOffsets[i],bytes.data(),bytes.size()) || bytes!=initialization[i]) {
                if(legacy.tracks[i].required)throw Error("source_rewritten","initialization","Published codec initialization changed");
                const auto error=source->resourceError(resourceIds[i]);
                audioFailure(i,error.code.empty()?"source_rewritten":error.code,error.reason.empty()?"Published codec initialization changed":error.reason);
            }
        }
    }
public:
    const std::string& videoCodec() const {return videoCodecName;}
    const std::string& audioCodec(int track=1) const {return trackCodecs.at(legacy.tracks.size()==1 && legacy.tracks[0].audio?0:track);}
    bool isStandalone() const {return legacy.tracks.size()==1;}
    bool isStandaloneAudio() const {return isStandalone() && legacy.tracks[0].audio;}
    bool isWebm(int track=0) const {return oggVorbis || oggOpus || muxedWebm || webmMode.at(track);}
    bool nativeWebmOpusWindow(int track) const {
        return ((muxedWebm && track==1 && videoCodecName=="vp9") ||
                (track==0 && videoCodecName.empty() && webmMode[0])) && audioCodecName=="opus";
    }
    bool isMatroska() const {return bool(matroska);}
    bool isTs() const {return bool(tsBridge);}
    bool hasSeparateTsInputs() const {return tsBridge && tsBridge->hasSeparateInputs();}
    bool hasIndependentTrackEnd() const {
        return hasSeparateTsInputs() || (tailMp4 && tailMp4->extendedIndex()) ||
               (muxedWebm && videoCodecName=="vp9" && audioCodecName=="opus");
    }
    bool isSegmented() const {return segmented;}
    uint64_t completeIndexedSize() const {
        return tailMp4?tailMp4->completeIndexedSize():0;
    }
    int64_t readCompleteIndexed(uint64_t at,void* data,size_t count) {
        return tailMp4?tailMp4->readCompleteIndexed(at,data,count):-1;
    }
    bool isGrowing() const {return matroska || indexedMov || m4a || rf16 || rf24 || wavExt24 || wav24 || eac3 || ac3 || oggVorbis || oggOpus || wav || mp3Gapless || mp3Indexed || mp3 || adts || rawFlac || muxedWebm || tailMp4 || indexedMp4 || muxedMp4 || (tsBridge && tsBridge->isGrowing());}
    bool isMuxed() const {return ((matroska || indexedMov) && !isStandalone()) || muxedWebm || tailMp4 || indexedMp4 || muxedMp4 || (tsBridge && tsBridge->isMuxed());}
    bool usesCatalog() const {return tsBridge?tsBridge->usesCatalog():bool(catalog);}
    static void checkIntegrityIndexScope(const std::string& json){
        rapidjson::Document d;d.Parse(json.c_str());bool indexed=false;
        std::string cover;
        if(d.IsObject() && d.HasMember("metadata") && d["metadata"].IsObject() &&
           d["metadata"].HasMember("coverResourceId") && d["metadata"]["coverResourceId"].IsString())
            cover=d["metadata"]["coverResourceId"].GetString();
        if(!cover.empty()) {
            const auto snapshot=Parse(json);
            for(const auto& track:snapshot.tracks)
                if(track.second.resources().count(cover)){cover.clear();break;}
        }
        if(d.IsObject() && d.HasMember("resources") && d["resources"].IsArray())for(const auto& r:d["resources"].GetArray())
            indexed|=r.IsObject() && !(r.HasMember("id") && r["id"].IsString() && r["id"].GetString()==cover) &&
                r.HasMember("integrity") && r["integrity"].IsObject() && r["integrity"].HasMember("index");
        Require(!indexed || Rf64Pcm16Bridge::Declared(json) || Rf64Pcm24Bridge::Declared(json),"integrity.index","External integrity playback is verified only for RF64","unsupported_media");
    }
    static void CheckProfile(const std::string& json,bool allowMp3Gapless=false) {
        checkIntegrityIndexScope(json);
        if(Eac3Bridge::Declared(json)){Eac3Bridge::CheckProfile(json);return;}
        if(Ac3Bridge::Declared(json)){Ac3Bridge::CheckProfile(json);return;}
        if(OggVorbisBridge::Declared(json)){OggVorbisBridge::CheckProfile(json);return;}
        if(OggOpusBridge::Declared(json)){OggOpusBridge::CheckProfile(json);return;}
        if(Rf64Pcm16Bridge::Declared(json)){Rf64Pcm16Bridge::CheckProfile(json);return;}
        if(Rf64Pcm24Bridge::Declared(json)){Rf64Pcm24Bridge::CheckProfile(json);return;}
        if(WavExt24Bridge::Declared(json)){WavExt24Bridge::CheckProfile(json);return;}
        if(Wav24Bridge::Declared(json)){Wav24Bridge::CheckProfile(json);return;}
        if(WavBridge::Declared(json)){WavBridge::CheckProfile(json);return;}
        if(Mp3GaplessBridge::Declared(json)){Require(allowMp3Gapless,"mp3Gapless","This backend has no verified PCM output adapter","unsupported_media");Mp3GaplessBridge::CheckProfile(json);return;}
        if(Mp3IndexedBridge::Declared(json)){Mp3IndexedBridge::CheckProfile(json);return;}
        if(Mp3Bridge::Declared(json)){Mp3Bridge::CheckProfile(json);return;}
        if(M4ABridge::Declared(json)){M4ABridge::CheckProfile(json);return;}
        if(AdtsBridge::Declared(json)){AdtsBridge::CheckProfile(json);return;}
        if(RawFlacBridge::Declared(json)){RawFlacBridge::CheckProfile(json);return;}
        if(MuxedWebmBridge::Declared(json)){MuxedWebmBridge::CheckProfile(json);return;}
        if(MatroskaBridge::Declared(json)){MatroskaBridge::CheckProfile(json);return;}
        if(IndexedMovBridge::Declared(json)){IndexedMovBridge::CheckProfile(json);return;}
        if(TailMp4Bridge::Declared(json)){TailMp4Bridge::CheckProfile(json);return;}
        if(IndexedMp4Bridge::Declared(json)){IndexedMp4Bridge::CheckProfile(json);return;}
        if(MuxedMp4Bridge::Declared(json)){MuxedMp4Bridge::CheckProfile(json);return;}
        if(TsPlaybackInput::Declared(json)){TsPlaybackInput::CheckProfile(json);return;}
        if(!catalogDeclared(json)){map(Parse(json));return;}
        // Metadata-only admission on UI: reuse the decoder's complete envelope
        // checks, stopping exactly at its first page request. Worker preparation
        // subsequently validates every page and the actual media profile.
        struct PagesDeferred {};
        try {
            auto value=DecodeSegmentCatalog(json,[](const SegmentCatalogPage&)->std::string{throw PagesDeferred{};});
            map(value.snapshot); // Empty catalog has no external pages to defer.
        }catch(const PagesDeferred&){}
    }
    enum class MuxedWebmIndex { Default, ReuseVerifiedClusters };
    Fmp4V2Bridge(const std::filesystem::path& root,const std::filesystem::path& receipts,const std::string& json,
                 bool allowMp3Gapless=false,GrowingTsStorage tsStorage=GrowingTsStorage::Default,
                 MuxedWebmIndex webmIndex=MuxedWebmIndex::Default)
        :catalog(openCatalog(root,json)),model(catalog?catalog->catalog().snapshot:TsPlaybackInput::Declared(json)?TsResourceStream::RootModel(json):Parse(json)),identityGeneration(model.generation),identityWriter(model.writer),detailsRevision(model.revision),registry(receipts) {
        checkIntegrityIndexScope(json);
        if(Eac3Bridge::Declared(json)){eac3=std::make_unique<Eac3Bridge>(root,receipts,json);legacy=eac3->snapshot();audioCodecName="eac3";trackCodecs[0]="eac3";return;}
        if(Ac3Bridge::Declared(json)){ac3=std::make_unique<Ac3Bridge>(root,receipts,json);legacy=ac3->snapshot();audioCodecName="ac3";trackCodecs[0]="ac3";return;}
        if(OggVorbisBridge::Declared(json)){oggVorbis=std::make_unique<OggVorbisBridge>(root,receipts,json);legacy=oggVorbis->snapshot();audioCodecName="vorbis";trackCodecs[0]="vorbis";return;}
        if(OggOpusBridge::Declared(json)){oggOpus=std::make_unique<OggOpusBridge>(root,receipts,json);legacy=oggOpus->snapshot();audioCodecName="opus";trackCodecs[0]="opus";return;}
        if(Rf64Pcm16Bridge::Declared(json)){rf16=std::make_unique<Rf64Pcm16Bridge>(root,receipts,json);legacy=rf16->snapshot();audioCodecName="pcm-s16le";trackCodecs[0]="pcm-s16le";return;}
        if(Rf64Pcm24Bridge::Declared(json)){rf24=std::make_unique<Rf64Pcm24Bridge>(root,receipts,json);legacy=rf24->snapshot();audioCodecName="pcm-s24le";trackCodecs[0]="pcm-s24le";return;}
        if(WavExt24Bridge::Declared(json)){wavExt24=std::make_unique<WavExt24Bridge>(root,receipts,json);legacy=wavExt24->snapshot();audioCodecName="pcm-s24le";trackCodecs[0]="pcm-s24le";return;}
        if(Wav24Bridge::Declared(json)){wav24=std::make_unique<Wav24Bridge>(root,receipts,json);legacy=wav24->snapshot();audioCodecName="pcm-s24le";trackCodecs[0]="pcm-s24le";return;}
        if(WavBridge::Declared(json)){wav=std::make_unique<WavBridge>(root,receipts,json);legacy=wav->snapshot();audioCodecName="pcm-s16le";trackCodecs[0]="pcm-s16le";return;}
        if(Mp3GaplessBridge::Declared(json)){Require(allowMp3Gapless,"mp3Gapless","This backend has no verified PCM output adapter","unsupported_media");mp3Gapless=std::make_unique<Mp3GaplessBridge>(root,receipts,json);legacy=mp3Gapless->snapshot();audioCodecName="mp3";trackCodecs[0]="mp3";return;}
        if(Mp3IndexedBridge::Declared(json)){mp3Indexed=std::make_unique<Mp3IndexedBridge>(root,receipts,json);legacy=mp3Indexed->snapshot();audioCodecName="mp3";trackCodecs[0]="mp3";return;}
        if(Mp3Bridge::Declared(json)){mp3=std::make_unique<Mp3Bridge>(root,receipts,json);legacy=mp3->snapshot();audioCodecName="mp3";trackCodecs[0]="mp3";return;}
        if(M4ABridge::Declared(json)){m4a=std::make_unique<M4ABridge>(root,receipts,json);legacy=m4a->snapshot();audioCodecName=m4a->codec();trackCodecs[0]=audioCodecName;return;}
        if(AdtsBridge::Declared(json)){adts=std::make_unique<AdtsBridge>(root,receipts,json);legacy=adts->snapshot();audioCodecName="aac-lc";trackCodecs[0]="aac-lc";return;}
        if(RawFlacBridge::Declared(json)){rawFlac=std::make_unique<RawFlacBridge>(root,receipts,json);legacy=rawFlac->snapshot();audioCodecName="flac";trackCodecs[0]="flac";return;}
        if(TsPlaybackInput::Declared(json)){tsBridge=std::make_unique<TsMp4Bridge>(root,receipts,json,tsStorage);segmented=!tsBridge->isGrowing();videoCodecName=tsBridge->videoCodec();audioCodecName=tsBridge->audioCodec();trackCodecs[0]=videoCodecName;trackCodecs[1]=audioCodecName;return;}
        if(MuxedWebmBridge::Declared(json)){
            harvester::muxwebm::Layout layout;
            if(webmIndex==MuxedWebmIndex::ReuseVerifiedClusters)layout.ReuseVerifiedClustersForIndex();
            muxedWebm=std::make_unique<MuxedWebmBridge>(root,receipts,json,[](unsigned,const harvester::WebMInfo&){},std::move(layout));
            videoCodecName=muxedWebm->videoCodec();audioCodecName=muxedWebm->audioCodec();trackCodecs[0]=videoCodecName;trackCodecs[1]=audioCodecName;return;
        }
        if(MatroskaBridge::Declared(json)){
            matroska=std::make_unique<MatroskaBridge>(root,receipts,json,[](unsigned,const harvester::WebMInfo&){});
            legacy=matroska->snapshot();videoCodecName=matroska->videoCodec();audioCodecName=matroska->audioCodec();
            trackCodecs[0]=videoCodecName;trackCodecs[1]=audioCodecName;return;
        }
        if(IndexedMovBridge::Declared(json)){
            indexedMov=std::make_unique<IndexedMovBridge>(root,receipts,json,[](unsigned k,harvester::BoxData movie){
                const auto actual=codec(int(k),movie,true);
                supported(k?actual=="aac-lc":IndexedMovProfile::AcceptsVideo(actual),"Unsupported MOV codec configuration");
            });
            legacy=indexedMov->snapshot();videoCodecName=indexedMov->videoCodec();audioCodecName=indexedMov->audioCodec();
            trackCodecs[0]=videoCodecName;trackCodecs[1]=audioCodecName;return;
        }
        if(TailMp4Bridge::Declared(json)){
            std::string expected="h264";
            if(TailMp4Bridge::ExtendedDeclared(json))
                for(const auto& track:model.tracks)if(track.second.kind=="video")expected=track.second.codec;
            tailMp4=std::make_unique<TailMp4Bridge>(root,receipts,json,[expected](unsigned k,harvester::BoxData movie){
                supported(codec(int(k),movie)==(k?"aac-lc":expected),"Indexed MP4 codec differs from declared profile");
            });
            videoCodecName=tailMp4->videoCodec();audioCodecName=tailMp4->audioCodec();trackCodecs[0]=videoCodecName;trackCodecs[1]=audioCodecName;return;
        }
        if(IndexedMp4Bridge::Declared(json)){
            indexedMp4=std::make_unique<IndexedMp4Bridge>(root,receipts,json,[](unsigned k,harvester::BoxData movie){supported(codec(int(k),movie)==(k?"aac-lc":"h264"),"Ordinary MP4 actual codec differs from AVC/AAC profile");});
            videoCodecName="h264";audioCodecName="aac-lc";trackCodecs[0]=videoCodecName;trackCodecs[1]=audioCodecName;return;
        }
        if(MuxedMp4Bridge::Declared(json)){
            std::string expectedVideo="h264",expectedAudio="aac-lc";
            for(const auto& track:model.tracks)if(!track.second.codec.empty()){if(track.second.kind=="video")expectedVideo=track.second.codec;else if(track.second.kind=="audio")expectedAudio=track.second.codec;}
            muxedMp4=std::make_unique<MuxedMp4Bridge>(root,receipts,json,[expectedVideo,expectedAudio](unsigned k,harvester::BoxData movie){supported(codec(int(k),movie)==(k?expectedAudio:expectedVideo),"Muxed fMP4 codec differs from declared video/audio profile");});
            videoCodecName=muxedMp4->videoCodec();audioCodecName=muxedMp4->audioCodec();trackCodecs[0]=videoCodecName;trackCodecs[1]=audioCodecName;return;
        }
        legacy=map(model,&resourceIds,&trackIds);segmented=segmentProfile(model);
        supported(!catalog || segmented,"Catalog playback requires segmented tracks");
        for(size_t i=0;i<legacy.tracks.size();++i){webmMode[i]=legacy.tracks[i].container=="webm";if(segmented)segmentLayouts[i]=BuildSegmentLayout(model,model.tracks.at(trackIds[i]));}
        source=std::make_shared<ResourceSource>(root,receipts,WithoutOptionalCover(catalog?catalog->catalog().expandedJson:json,model),ResourceFailurePolicy::IsolateOptionalAudioAndSrt,
            catalog?ResourceMode::BoundedCatalog:ResourceMode::Inline);
        try {for(size_t i=0;i<legacy.tracks.size();++i)if(legacy.tracks[i].required)initialize(int(i));
             if(segmented)ValidateSegmentMedia(model,trackIds,segmentLayouts,source,validatedSegments);
             prepareAudio();prepareSubtitles(model);}catch(...){cleanup();throw;}
    }
    ~Fmp4V2Bridge(){cleanup();}
    void cleanup() noexcept {
        if(!source)return;
        try {
            const auto ids=source->readerIds();source.reset();
            for(const auto& id:ids)ReaderRequest(registry,"{\"version\":1,\"action\":\"readerForget\",\"readerId\":\""+id+"\"}");
        }catch(...){source.reset();} // Failed acknowledgement retains a conservative receipt.
    }
    harvester::Snapshot snapshot() const {if(eac3)return eac3->snapshot();if(ac3)return ac3->snapshot();if(oggVorbis)return oggVorbis->snapshot();if(oggOpus)return oggOpus->snapshot();if(rf16)return rf16->snapshot();if(rf24)return rf24->snapshot();if(wavExt24)return wavExt24->snapshot();if(wav24)return wav24->snapshot();if(wav)return wav->snapshot();if(mp3Gapless)return mp3Gapless->snapshot();if(mp3Indexed)return mp3Indexed->snapshot();if(mp3)return mp3->snapshot();if(m4a)return m4a->snapshot();if(adts)return adts->snapshot();if(rawFlac)return rawFlac->snapshot();if(muxedWebm)return muxedWebm->snapshot();if(matroska)return matroska->snapshot();if(indexedMov)return indexedMov->snapshot();if(tailMp4)return tailMp4->snapshot();if(indexedMp4)return indexedMp4->snapshot();if(muxedMp4)return muxedMp4->snapshot();if(tsBridge)return tsBridge->snapshot();std::lock_guard<std::mutex> lock(mutex);return legacy;}
    std::vector<BoundResource> bindings() const {if(eac3)return eac3->bindings();if(ac3)return ac3->bindings();if(oggVorbis)return oggVorbis->bindings();if(oggOpus)return oggOpus->bindings();if(rf16)return rf16->bindings();if(rf24)return rf24->bindings();if(wavExt24)return wavExt24->bindings();if(wav24)return wav24->bindings();if(wav)return wav->bindings();if(mp3Gapless)return mp3Gapless->bindings();if(mp3Indexed)return mp3Indexed->bindings();if(mp3)return mp3->bindings();if(m4a)return m4a->bindings();if(adts)return adts->bindings();if(rawFlac)return rawFlac->bindings();if(muxedWebm)return muxedWebm->bindings();if(matroska)return matroska->bindings();if(indexedMov)return indexedMov->bindings();if(tailMp4)return tailMp4->bindings();if(indexedMp4)return indexedMp4->bindings();if(muxedMp4)return muxedMp4->bindings();if(tsBridge)return tsBridge->bindings();std::lock_guard<std::mutex> lock(mutex);std::vector<BoundResource> out;for(size_t i=0;i<legacy.tracks.size();++i)if(legacy.tracks[i].initializationReady)out.push_back(source->binding(resourceIds[i]));return out;}
    bool optionalTrackFailed(int track) const {std::lock_guard<std::mutex> lock(mutex);return track>=0 && size_t(track)<legacy.tracks.size() && optionalFailed[track];}
    void rejectOptionalIndex(int track,const std::string& reason) {
        std::lock_guard<std::mutex> lock(mutex);
        Require(track>0 && size_t(track)<legacy.tracks.size() && !legacy.tracks[track].required,"audio","Cannot isolate a required track","unsupported_media");
        audioFailure(size_t(track),"invalid-media-index",reason);
    }
    bool sparseRf64()const{return rf16 && rf16->sparse() || rf24 && rf24->sparse();}
    int64_t sparseReadyEnd(int64_t at)const{return rf16?rf16->sparseReadyEnd(at):rf24?rf24->sparseReadyEnd(at):-1;}
    bool payloadReady(int track,uint64_t offset,uint64_t count)const{return rf16?rf16->payloadReady(unsigned(track),offset,count):rf24?rf24->payloadReady(unsigned(track),offset,count):true;}
    bool readIndex(int track,uint64_t offset,void* buffer,size_t count) {
        if(eac3)return eac3->readIndex(unsigned(track),offset,buffer,count);if(ac3)return ac3->readIndex(unsigned(track),offset,buffer,count);if(oggVorbis)return oggVorbis->readIndex(unsigned(track),offset,buffer,count);if(oggOpus)return oggOpus->readIndex(unsigned(track),offset,buffer,count);if(rf16)return rf16->readIndex(unsigned(track),offset,buffer,count);if(rf24)return rf24->readIndex(unsigned(track),offset,buffer,count);if(wavExt24)return wavExt24->readIndex(unsigned(track),offset,buffer,count);if(wav24)return wav24->readIndex(unsigned(track),offset,buffer,count);if(wav)return wav->readIndex(unsigned(track),offset,buffer,count);if(mp3Gapless)return mp3Gapless->readIndex(unsigned(track),offset,buffer,count);if(mp3Indexed)return mp3Indexed->readIndex(unsigned(track),offset,buffer,count);if(mp3)return mp3->readIndex(unsigned(track),offset,buffer,count);if(m4a)return m4a->readIndex(unsigned(track),offset,buffer,count);if(adts)return adts->readIndex(unsigned(track),offset,buffer,count);if(rawFlac)return rawFlac->readIndex(unsigned(track),offset,buffer,count);
        if(muxedWebm)return muxedWebm->readIndex(unsigned(track),offset,buffer,count);
        if(matroska)return matroska->readIndex(unsigned(track),offset,buffer,count);if(indexedMov)return indexedMov->readIndex(unsigned(track),offset,buffer,count);if(tailMp4)return tailMp4->readIndex(unsigned(track),offset,buffer,count);if(indexedMp4)return indexedMp4->readIndex(unsigned(track),offset,buffer,count);
        if(muxedMp4)return muxedMp4->readIndex(unsigned(track),offset,buffer,count);
        if(tsBridge)return tsBridge->readIndex(unsigned(track),offset,buffer,count);
        std::lock_guard<std::mutex> lock(mutex);
        if(!failure.empty() || !legacy.tracks.at(track).initializationReady || optionalFailed[track])return false;
        const bool result=exact(track,offset,buffer,count);markOptionalFailures();return result;
    }
    int64_t readPayload(int track,uint64_t offset,void* buffer,size_t count) {
        if(eac3)return eac3->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(ac3)return ac3->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(oggVorbis)return oggVorbis->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(oggOpus)return oggOpus->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(rf16)return rf16->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(rf24)return rf24->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(wavExt24)return wavExt24->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(wav24)return wav24->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(wav)return wav->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(mp3Gapless)return mp3Gapless->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(mp3Indexed)return mp3Indexed->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(mp3)return mp3->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(m4a)return m4a->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(adts)return adts->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(rawFlac)return rawFlac->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));
        if(muxedWebm)return muxedWebm->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));
        if(matroska)return matroska->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(indexedMov)return indexedMov->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(tailMp4)return tailMp4->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));if(indexedMp4)return indexedMp4->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));
        if(muxedMp4)return muxedMp4->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)));
        if(tsBridge)return tsBridge->readPayload(unsigned(track),offset,buffer,count);
        std::lock_guard<std::mutex> lock(mutex);
        if(!failure.empty() || !legacy.tracks.at(track).initializationReady || optionalFailed[track])return -1;
        const auto read=resourceRead(track,offset,buffer,(std::min)(count,size_t(65536)));
        if(read.data()){const auto size=uint64_t(read.bytes);const auto previous=decoderBytes[track].load();decoderBytes[track].store(size<=UINT64_MAX-previous?previous+size:UINT64_MAX);return int64_t(size);}
        if(!legacy.tracks[track].required && read.code!="cancelled" && read.code!="eof" && read.code!="waiting-range" && read.code!="waiting-resource")
            audioFailure(size_t(track),read.code.empty()?"resource-io-error":read.code,read.reason.empty()?"Optional audio resource failed":read.reason);
        return read.code=="eof"?0:-1;
    }
    int64_t readDecoderPayload(int track,uint64_t offset,void* buffer,size_t count) {
        if(m4a)return m4a->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)),true);
        if(matroska)return matroska->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)),true);if(indexedMov)return indexedMov->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)),true);if(tailMp4)return tailMp4->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)),true);if(indexedMp4)return indexedMp4->readPayload(unsigned(track),offset,buffer,(std::min)(count,size_t(65536)),true);
        return readPayload(track,offset,buffer,count);
    }
    void publish(const std::string& json) {
        if(eac3){eac3->publish(json);return;}if(ac3){ac3->publish(json);return;}if(oggVorbis){oggVorbis->publish(json);return;}if(oggOpus){oggOpus->publish(json);return;}if(rf16){rf16->publish(json);return;}if(rf24){rf24->publish(json);return;}if(wavExt24){wavExt24->publish(json);return;}if(wav24){wav24->publish(json);return;}if(wav){wav->publish(json);return;}if(mp3Gapless){mp3Gapless->publish(json);return;}if(mp3Indexed){mp3Indexed->publish(json);return;}
        if(mp3){mp3->publish(json);return;}
        if(m4a){m4a->publish(json);return;}if(adts){adts->publish(json);return;}
        if(rawFlac){rawFlac->publish(json);return;}
        if(muxedWebm){muxedWebm->publish(json);return;}
        if(matroska){matroska->publish(json);return;}if(indexedMov){indexedMov->publish(json);return;}if(tailMp4){tailMp4->publish(json);return;}if(indexedMp4){indexedMp4->publish(json);return;}if(muxedMp4){muxedMp4->publish(json);return;}
        if(tsBridge){tsBridge->publish(json);return;}
        std::lock_guard<std::mutex> publication(publicationMutex);
        supported(bool(catalog)==catalogDeclared(json),"Catalog/inline mode cannot change within a session");
        LocalSegmentCatalog::Prepared prepared;
        if(catalog)prepared=catalog->prepare(json); // Filesystem work outside the status/backend mutex.
        const auto next=catalog?prepared.value->snapshot:Parse(json);
        std::array<std::string,harvester::MaxMediaTracks> nextIds;const auto mapped=map(next,nullptr,&nextIds);std::lock_guard<std::mutex> lock(mutex);
        supported(nextIds==trackIds,"Media track set/default ordering cannot change; reopen playback");Advance(model,next);
        Require(failure.empty(),"mediaProfile","Media resource source previously failed","session_closed");
        try{
            if(!segmented && mapped.tracks.size()>1){
                for(const auto& item:next.tracks){
                    const auto& track=item.second;
                    if(!track.required)continue;
                    const auto& resource=next.resources.at(track.resource);
                    Require(track.state!="failed" && track.state!="cancelled" &&
                            resource.state!="failed" && resource.state!="cancelled",
                            "mediaProfile","Required separate media input failed or was cancelled","resource-failed");
                }
            }
            verifyInitialization();source->publish(WithoutOptionalCover(catalog?prepared.value->expandedJson:json,next));
            if(segmented) {
                auto layouts=segmentLayouts;for(size_t i=0;i<2;++i) {
                    layouts[i]=BuildSegmentLayout(next,next.tracks.at(trackIds[i]));
                    supported(layouts[i].initialization==segmentLayouts[i].initialization,"Segment initialization cannot change during playback");
                }
                ValidateSegmentMedia(next,trackIds,layouts,source,validatedSegments);segmentLayouts=std::move(layouts);
            }
            model=next;legacy=mapped;prepareAudio();prepareSubtitles(next);
            if(catalog)catalog->commit(std::move(prepared));}catch(const Error& error){failure=error.code;throw;}
        detailsRevision.store(next.revision);
    }
    void verify(){if(eac3){eac3->verify();return;}if(ac3){ac3->verify();return;}if(oggVorbis){oggVorbis->verify();return;}if(oggOpus){oggOpus->verify();return;}if(rf16){rf16->verify();return;}if(rf24){rf24->verify();return;}if(wavExt24){wavExt24->verify();return;}if(wav24){wav24->verify();return;}if(wav){wav->verify();return;}if(mp3Gapless){mp3Gapless->verify();return;}if(mp3Indexed){mp3Indexed->verify();return;}if(mp3){mp3->verify();return;}if(m4a){m4a->verify();return;}if(adts){adts->verify();return;}if(rawFlac){rawFlac->verify();return;}if(muxedWebm){muxedWebm->verify();return;}if(matroska){matroska->verify();return;}if(indexedMov){indexedMov->verify();return;}if(tailMp4){tailMp4->verify();return;}if(indexedMp4){indexedMp4->verify();return;}if(muxedMp4){muxedMp4->verify();return;}if(tsBridge){tsBridge->verify();return;}std::lock_guard<std::mutex> lock(mutex);Require(failure.empty(),"mediaProfile","Media resource source previously failed","session_closed");source->verifyPinned();markOptionalFailures();subtitleResourceErrors();}
    void cancel(){if(eac3)eac3->cancel();if(ac3)ac3->cancel();if(oggVorbis)oggVorbis->cancel();if(oggOpus)oggOpus->cancel();if(rf16)rf16->cancel();if(rf24)rf24->cancel();if(wavExt24)wavExt24->cancel();if(wav24)wav24->cancel();if(wav)wav->cancel();if(mp3Gapless)mp3Gapless->cancel();if(mp3Indexed)mp3Indexed->cancel();if(mp3)mp3->cancel();if(m4a)m4a->cancel();if(adts)adts->cancel();if(rawFlac)rawFlac->cancel();if(muxedWebm)muxedWebm->cancel();if(matroska)matroska->cancel();if(indexedMov)indexedMov->cancel();if(tailMp4)tailMp4->cancel();if(indexedMp4)indexedMp4->cancel();if(muxedMp4)muxedMp4->cancel();if(tsBridge)tsBridge->cancel();if(catalog)catalog->cancel();if(source)source->cancel();}
    std::string details() const {
        if(eac3)return eac3->details();if(ac3)return ac3->details();if(oggVorbis)return oggVorbis->details();if(oggOpus)return oggOpus->details();if(rf16)return rf16->details();if(rf24)return rf24->details();if(wavExt24)return wavExt24->details();if(wav24)return wav24->details();if(wav)return wav->details();if(mp3Gapless)return mp3Gapless->details();if(mp3Indexed)return mp3Indexed->details();if(mp3)return mp3->details();if(m4a)return m4a->details();if(adts)return adts->details();if(rawFlac)return rawFlac->details();
        if(muxedWebm)return muxedWebm->details();
        if(matroska)return matroska->details();if(indexedMov)return indexedMov->details();if(tailMp4)return tailMp4->details();if(indexedMp4)return indexedMp4->details();
        if(muxedMp4)return muxedMp4->details();
        if(tsBridge)return tsBridge->details();
        std::lock_guard<std::mutex> lock(mutex);
        rapidjson::Document d;d.SetObject();auto& a=d.GetAllocator();d.AddMember("schemaVersion",2,a);
        d.AddMember("generation",Value(std::to_string(identityGeneration).c_str(),a),a);d.AddMember("revision",Value(std::to_string(detailsRevision.load()).c_str(),a),a);
        d.AddMember("writerInstanceId",Value(identityWriter.c_str(),a),a);
        if(catalog) {
            Value info(rapidjson::kObjectType);info.AddMember("mode",Value(isWebm()?"paged-webm-v1":"paged-fmp4-v1",a),a);
            info.AddMember("pageCount",unsigned(catalog->catalog().pages.size()),a);
            info.AddMember("resourceCount",unsigned(model.resources.size()),a);
            info.AddMember("maxOpenResources",unsigned(MaxCatalogOpenResources),a);
            info.AddMember("integrityRequired",true,a);d.AddMember("segmentCatalog",info,a);
        }
        if(!model.metadata.empty()) {
            rapidjson::Document metadata;
            metadata.Parse(model.metadata.c_str());
            if(!metadata.HasParseError() && metadata.IsObject()) {
                rapidjson::Value copy(metadata, a);
                d.AddMember("metadata", copy, a);
            }
        }
        DescribeOptionalCover(d,model);
        const bool solo=legacy.tracks.size()==1,audioOnly=solo && legacy.tracks[0].audio;
        const std::string videoContainer=audioOnly?"":isWebm(0)?"webm":"fmp4",audioContainer=solo?(audioOnly?(isWebm(0)?"webm":"fmp4"):""):isWebm(1)?"webm":"fmp4";
        const auto mode=solo?std::string("standalone-")+(isWebm(0)?"webm-":"fmp4-")+(audioOnly?audioCodecName:videoCodecName):(segmented?"segmented-":"separate-")+videoContainer+(videoContainer==audioContainer?"":"-"+audioContainer)+"-"+videoCodecName+"-"+audioCodecName;
        if(solo){d.AddMember("singleTrack",true,a);d.AddMember("physicalResources",1,a);}
        d.AddMember("segments",segmented,a);
        d.AddMember("videoContainer",Value(videoContainer.c_str(),a),a);d.AddMember("audioContainer",Value(audioContainer.c_str(),a),a);
        d.AddMember("mediaMode",Value(mode.c_str(),a),a);d.AddMember("videoCodec",Value(videoCodecName.c_str(),a),a);d.AddMember("audioCodec",Value(audioCodecName.c_str(),a),a);Value bytes(rapidjson::kObjectType);
        bytes.AddMember("video",Value(std::to_string(audioOnly?0:decoderBytes[0].load()).c_str(),a),a);bytes.AddMember("audio",Value(std::to_string(audioOnly?decoderBytes[0].load():solo?0:decoderBytes[1].load()).c_str(),a),a);d.AddMember("decoderIoBytes",bytes,a);
        Value tracks(rapidjson::kArrayType);
        for(size_t i=0;i<legacy.tracks.size();++i){const auto& t=model.tracks.at(trackIds[i]);Value item(rapidjson::kObjectType);
            item.AddMember("index",unsigned(i),a);item.AddMember("id",Value(t.id.c_str(),a),a);item.AddMember("kind",Value(t.kind.c_str(),a),a);item.AddMember("label",Value(t.label.c_str(),a),a);item.AddMember("language",Value(t.language.c_str(),a),a);item.AddMember("codec",Value(trackCodecs[i].c_str(),a),a);item.AddMember("container",Value(t.container.c_str(),a),a);item.AddMember("default",t.defaultTrack,a);item.AddMember("required",t.required,a);item.AddMember("ready",legacy.tracks[i].initializationReady,a);
            item.AddMember("state",Value(audioErrorCodes[i].empty()?(legacy.tracks[i].initializationReady?"ready":"waiting"):"error",a),a);
            item.AddMember("errorCode",Value(audioErrorCodes[i].c_str(),a),a);item.AddMember("error",Value(audioErrors[i].c_str(),a),a);item.AddMember("decoderIoBytes",Value(std::to_string(decoderBytes[i].load()).c_str(),a),a);tracks.PushBack(item,a);
        }
        d.AddMember("mediaTracks",tracks,a);Value subtitles(rapidjson::kArrayType);
        for(const auto& entry:subtitleTracks){const auto& t=entry.second;Value item(rapidjson::kObjectType);item.AddMember("id",Value(t.id.c_str(),a),a);item.AddMember("label",Value(t.label.c_str(),a),a);item.AddMember("language",Value(t.language.c_str(),a),a);item.AddMember("path",Value(t.path.c_str(),a),a);item.AddMember("ready",!t.path.empty(),a);item.AddMember("state",Value(t.errorCode.empty()?(t.path.empty()?"waiting":"ready"):(t.path.empty()?"error":"cached"),a),a);item.AddMember("errorCode",Value(t.errorCode.c_str(),a),a);item.AddMember("error",Value(t.error.c_str(),a),a);item.AddMember("default",t.defaultTrack,a);item.AddMember("forced",t.forced,a);subtitles.PushBack(item,a);}d.AddMember("subtitleTracks",subtitles,a);return lease_detail::Encode(d);
    }
};
}} // namespace foxicmp::progressive
