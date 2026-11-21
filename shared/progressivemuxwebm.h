// Verified shared WebM VP8/VP9/AV1 + Opus/Vorbis profiles. GPL-3.0-or-later.
#pragma once
#include "DSUtil/HarvesterWebMMuxed.h"
#include "progressivemuxscalar.h"
namespace foxicmp { namespace progressive {
struct MuxedWebmProfile {
    static bool AllowsOrigin(const std::string& video,const std::string& audio){return video=="vp9" && audio=="opus";}
    static constexpr bool CanEndShortWebmTracks=true;
    using Layout=harvester::muxwebm::Layout;
    static constexpr uint64_t MaxAppend=16777216,Tolerance=10000;
    static void CheckResource(const Resource&){}
    static void Configure(Layout&,const Resource&){}
    static uint64_t Total(const Layout& l,unsigned k,bool complete){return complete?l.tracks[k].bytes:0;}
    static bool DecoderRead(const Layout& l,const harvester::FragmentIndex::Read& r,unsigned k,uint64_t at,void* p,size_t n){return l.ReadAt(r,k,at,p,n);}
    static uint64_t Prefix(const Resource& r){uint64_t end=0;for(const auto& range:r.ranges){Require(range.offset==end,"ranges","Shared media requires a contiguous confirmed prefix","unsupported_media");end+=range.length;}return end;}
    static void Update(Layout& l,const harvester::FragmentIndex::Read& r,uint64_t prefix,bool complete,Layout::Validate validate){l.Update(r,prefix,complete,validate);}
    static const char* Tag(){return "muxedWebm";}
    static const char* Hint(){return "webm-muxed";}
    static const char* Mode(const std::string& video,const std::string& audio){if(audio=="vorbis")return video=="vp8"?"growing-muxed-webm-vp8-vorbis":video=="av1"?"growing-muxed-webm-av1-vorbis":"growing-muxed-webm-vp9-vorbis";return video=="vp8"?"growing-muxed-webm-vp8-opus":video=="av1"?"growing-muxed-webm-av1-opus":"growing-muxed-webm-vp9-opus";}
    static const char* DecoderName(){return "webm";}
    static const char* Name(){return "webm";}
    static const char* Video(){return "vp9";}
    static bool AcceptsVideo(const std::string& codec){return codec=="vp8" || codec=="vp9" || codec=="av1";}
    static Layout::Validate Validation(Layout::Validate validate,const std::string& video,const std::string& audio){
        return [validate,video,audio](unsigned k,const harvester::WebMInfo& info){
            harvester::webm::Check(info.codec==(k?audio:video),"Shared WebM actual codec differs from declared profile");validate(k,info);
        };
    }
    static bool AcceptsAudio(const std::string& codec){return codec=="opus" || codec=="vorbis";}
    static const char* Audio(){return "opus";}
    static const char* Path(unsigned k){return k?"audio.webm":"video.webm";}
    static const char* Container(unsigned){return "webm";}
};
using MuxedWebmBridge=SharedMuxedBridge<MuxedWebmProfile>;
}}
