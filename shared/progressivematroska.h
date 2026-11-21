// Bounded Matroska projection over a single verified growing resource.
// GPL-3.0-or-later.
#pragma once
#include "progressivemuxwebm.h"

namespace foxicmp { namespace progressive {
struct MatroskaProfile : MuxedWebmProfile {
    static bool AllowsOrigin(const std::string&,const std::string&){return false;}
    static constexpr bool CanEndShortWebmTracks=false;
    struct Pair {std::string_view video,audio;const char* mode;};
    static constexpr Pair pairs[]={
        {"h264","","growing-matroska-h264-video"}, {"hevc","","growing-matroska-hevc-video"},
        {"h264","aac-lc","growing-matroska-h264-aac-lc"}, {"hevc","aac-lc","growing-matroska-hevc-aac-lc"},
        {"h264","he-aac","growing-matroska-h264-he-aac"}, {"hevc","he-aac","growing-matroska-hevc-he-aac"},
        {"h264","opus","growing-matroska-h264-opus"}, {"hevc","opus","growing-matroska-hevc-opus"},
        {"h264","vorbis","growing-matroska-h264-vorbis"}, {"hevc","vorbis","growing-matroska-hevc-vorbis"},
        {"h264","mp3","growing-matroska-h264-mp3"}, {"hevc","flac","growing-matroska-hevc-flac"},
        {"h264","pcm-s16le","growing-matroska-h264-pcm-s16le"}, {"h264","ac3","growing-matroska-h264-ac3"},
        {"hevc","eac3","growing-matroska-hevc-eac3"},
    };
    static const char* Tag(){return "indexedMatroska";}
    static const char* Hint(){return "matroska";}
    static const char* DecoderName(){return "matroska";}
    static const char* Name(){return Hint();}
    static const char* Video(){return "h264";}
    static const char* Audio(){return "aac-lc";}
    static const char* Path(unsigned k){return k?"audio.mka":"video.mkv";}
    static const char* Container(unsigned){return Hint();}
    static constexpr uint64_t Tolerance=400000; // a rounded final container tick or audio packet
    static bool AcceptsVideo(const std::string& codec){return codec=="h264" || codec=="hevc";}
    static bool AcceptsAudio(const std::string& codec){
        for(const auto& p:pairs)if(!p.audio.empty() && p.audio==codec)return true;
        return false;
    }
    static const char* Mode(const std::string& video,const std::string& audio){
        for(const auto& p:pairs)if(p.video==video && p.audio==audio)return p.mode;
        throw Error("unsupported_media",Tag(),"Unsupported Matroska codec pair");
    }
    static void CheckResource(const Resource& resource){
        Require(resource.known && resource.length && resource.length<=256*1024*1024,Tag(),
            "Matroska requires a known source length up to 256 MiB","unsupported_media");
    }
    static void Configure(Layout& layout,const Resource& resource,const std::string&,bool solo){layout.ConfigureMatroska(solo,resource.length);}
    static Layout::Validate Validation(Layout::Validate validate,const std::string& video,const std::string& audio){
        Mode(video,audio);
        return MuxedWebmProfile::Validation(std::move(validate),video,audio);
    }
};
using MatroskaBridge=SharedMuxedBridge<MatroskaProfile,true>;
inline const char* IndexedMatroskaCapabilities(){
    return R"({"ok":true,"version":1,"containerHint":"matroska","profiles":["growing-matroska-h264-video","growing-matroska-hevc-video","growing-matroska-h264-aac-lc","growing-matroska-hevc-aac-lc","growing-matroska-h264-he-aac","growing-matroska-hevc-he-aac","growing-matroska-h264-opus","growing-matroska-hevc-opus","growing-matroska-h264-vorbis","growing-matroska-hevc-vorbis","growing-matroska-h264-mp3","growing-matroska-hevc-flac","growing-matroska-h264-pcm-s16le","growing-matroska-h264-ac3","growing-matroska-hevc-eac3"],"knownLengthRequired":true,"integrityRequired":true,"contiguousPrefix":true,"finiteClusters":true,"unknownSizeClusters":true,"lacing":true,"lacingModes":["xiph","fixed","ebml"],"maxLaceFrames":256,"codecState":"same-initialization-or-video-pps-at-random-access","maxCodecStateBytes":65536,"cuePlacement":["before-media","after-media"],"maxAttachments":16,"maxAttachmentsBytes":1048576,"maxInputBytes":268435456,"maxAppendBytes":16777216,"maxClusterBytes":16777216,"maxSamplesPerTrack":250000})";
}
}}
