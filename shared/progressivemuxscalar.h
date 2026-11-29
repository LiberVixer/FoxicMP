// Common verified scalar resource for two projected track views. GPL-3.0-or-later.
#pragma once
#include "progressiveresourceio.h"
#include <array>
namespace foxicmp { namespace progressive {
template<class Profile,bool AllowVideoOnly=false,bool ExtendedIndex=false> class SharedMuxedBridge {
    using Layout=typename Profile::Layout;
    struct Published {Snapshot model;std::string resource,video=Profile::Video(),audio=Profile::Audio();std::array<std::string,2> ids;uint64_t prefix=0;bool complete=false,extended=false;Layout layout;harvester::Snapshot legacy;};
    std::shared_ptr<ResourceSource> source;std::filesystem::path registry;typename Layout::Validate validate;
    std::shared_ptr<const Published> current;std::mutex publication,errorMutex;
    std::atomic<bool> cancelled{false},failed{false};std::atomic<uint64_t> decoderBytes[2]{};
    std::string failure;
    static void supported(bool value,const char* why){Require(value,Profile::Tag(),why,"unsupported_media");}
    static std::shared_ptr<Published> Plan(const std::string& json) {
        auto out=std::make_shared<Published>();out->model=Parse(json);const auto& m=out->model;
        const bool solo=AllowVideoOnly && m.tracks.size()==1;
        if constexpr(ExtendedIndex)out->extended=ExtendedDeclared(json);
        supported(!m.live && !m.hasWindow && (m.knownDuration || out->extended) && m.numerator==1 && m.denominator==10000000 && m.offset>=0 &&
                  (solo || m.tracks.size()==2) && m.resources.size()==1,"Invalid shared media VOD timeline or track/resource count");
        Require(m.state!="failed" && m.state!="cancelled",Profile::Tag(),"Writer failed or cancelled","writer-failed");
        for(const auto& item:m.tracks) {
            const auto& t=item.second;supported((t.kind=="video" || t.kind=="audio") && t.required && t.container==(out->extended?"mp4-indexed":Profile::Hint()) && !t.resource.empty() && t.initialization.empty() && t.segments.empty(),"Shared media requires shared scalar tracks without external init");
            const unsigned k=t.kind=="video"?0:1;supported(out->ids[k].empty(),"Duplicate muxed track kind");out->ids[k]=t.id;
            bool codec=k?Profile::AcceptsAudio(t.codec):Profile::AcceptsVideo(t.codec);
            if constexpr(ExtendedIndex)if(out->extended && !k)codec=Profile::AcceptsIndexedVideo(t.codec);
            supported((!out->extended && !AllowVideoOnly && t.codec.empty()) || codec,"Unsupported muxed codec hint");if(!t.codec.empty()){if(k)out->audio=t.codec;else out->video=t.codec;}
            Require(t.state!="failed" && t.state!="cancelled",Profile::Tag(),"Track writer failed","resource-failed");
            if(out->resource.empty())out->resource=t.resource;supported(out->resource==t.resource,"Muxed views must share one resource ID");
        }
        supported(!out->ids[0].empty() && (solo || !out->ids[1].empty()),"Missing required shared media tracks");
        if(solo)out->audio.clear();
        supported(!m.offset || Profile::AllowsOrigin(out->video,out->audio),"This muxed profile requires zero timestamp offset");
        const auto& v=m.tracks.at(out->ids[0]);const auto& a=solo?v:m.tracks.at(out->ids[1]);
        supported(out->audio==Profile::Audio() || !v.codec.empty(),"A non-default audio profile requires an explicit video codec hint");
        supported(v.initializationReady==a.initializationReady && v.state==a.state,"Muxed views require equal readiness/state");const auto& r=m.resources.at(out->resource);
        if(!out->extended)Profile::CheckResource(r);
        supported(!r.retired,"Retired muxed resource");Require(r.state!="failed" && r.state!="cancelled",Profile::Tag(),"Resource writer failed","resource-failed");Require(r.integrity,Profile::Tag(),"Shared media requires SHA-256","integrity-required");
        out->prefix=Profile::Prefix(r);
        if(out->extended && !r.known)supported(r.ranges.empty() || r.ranges.back().offset+r.ranges.back().length==out->prefix,
            "An indexed MP4 without final length requires a contiguous confirmed prefix");
        out->complete=m.state=="complete" && v.state=="complete" && r.state=="complete" && r.known && out->prefix==r.length;return out;
    }
    void check() const {Require(!cancelled.load(),Profile::Tag(),"Reader cancelled","cancelled");Require(!failed.load(),Profile::Tag(),"Muxed reader failed; close and reopen","session_closed");}
    void fail(const std::string& code){std::lock_guard<std::mutex> lock(errorMutex);if(failure.empty())failure=code;failed.store(true);}
    bool exact(const std::string& id,uint64_t at,void* out,size_t count) {
        auto* bytes=static_cast<char*>(out);for(size_t n=0;n<count;){check();const auto part=(std::min)(size_t(65536),count-n);const auto r=source->read(id,at+n,bytes+n,part);Require(r.data() && r.bytes==part,Profile::Tag(),r.reason.c_str(),r.data()?"source-truncated":r.code.c_str());n+=part;}check();return true;
    }
    void materialize(Published& next,const Published* old) {
        if(old)next.layout=old->layout;
        const auto& resource=next.model.resources.at(next.resource);
        if constexpr(AllowVideoOnly)Profile::Configure(next.layout,resource,next.video,next.audio.empty());
        else if constexpr(ExtendedIndex) {
            if(next.extended)Profile::ConfigureIndexed(next.layout,resource,next.video);
            else Profile::Configure(next.layout,resource);
        } else Profile::Configure(next.layout,resource);
        if(next.model.tracks.at(next.ids[0]).initializationReady) {
            Profile::Update(next.layout,[&](uint64_t at,void* p,size_t n){return exact(next.resource,at,p,n);},next.prefix,next.complete,Profile::Validation(validate,next.video,next.audio));
        }
        auto& s=next.legacy;s.sessionId=next.model.id;s.generation=next.model.generation;s.revision=next.model.revision;s.duration=next.model.duration;s.timestampOffset=next.model.offset;s.state=state(next.model.state);s.tracks.resize(next.audio.empty()?1:2);
        if constexpr(ExtendedIndex)if(next.extended && !next.model.knownDuration)s.duration=next.layout.Duration();
        for(unsigned k=0;k<s.tracks.size();++k) {
            auto& t=s.tracks[k];const auto& view=next.layout.tracks[k];t.path=Profile::Path(k);t.container=Profile::Container(k);t.required=true;t.fragmented=true;t.initializationReady=next.layout.Initialized();t.available=view.bytes;t.total=Profile::Total(next.layout,k,next.complete);t.state=state(next.model.tracks.at(next.ids[k]).state);
            if constexpr(ExtendedIndex)if(next.extended && next.layout.TrackEnded(k)){
                t.total=t.available;t.state=harvester::State::Complete;
            }
            const auto& samples=view.index.Samples();if(!samples.empty()) {
                const auto first=harvester::AddTime(samples.front().start,-s.timestampOffset);
                supported(first>=(k?-10000000:0) && first<=10000000,"Muxed tracks must start near the presentation origin");
                const auto tolerance=next.extended?10000:Profile::Tolerance;
                for(const auto& sample:samples){
                    const auto end=harvester::AddTime(sample.end,-s.timestampOffset);
                    supported(end<=s.duration || uint64_t(end)-uint64_t(s.duration)<=tolerance,"Muxed sample exceeds VOD duration");
                }
                if constexpr(Profile::CanEndShortWebmTracks) {
                    if(samples.size()==1 && Profile::AllowsOrigin(next.video,next.audio) &&
                       ((k && view.index.OpusEndTrimObserved()) || (resource.known && next.prefix==resource.length)) &&
                       harvester::AddTime(samples.front().end,-s.timestampOffset)<s.duration-int64_t(Profile::Tolerance)) {
                        t.total=t.available;t.state=harvester::State::Complete;
                    }
                }
            }
        }
        check();
    }
    static harvester::State state(const std::string& value){return value=="complete"?harvester::State::Complete:value=="paused"?harvester::State::Paused:value=="merging"?harvester::State::Merging:harvester::State::Downloading;}
    bool read(const Published& p,unsigned k,uint64_t at,void* data,size_t count,bool decoder=false) {
        check();const auto raw=[&](uint64_t offset,void* out,size_t n){return exact(p.resource,offset,out,n);};return decoder?Profile::DecoderRead(p.layout,raw,k,at,data,count):p.layout.ReadAt(raw,k,at,data,count);
    }
    void cleanup() noexcept {if(!source)return;try{const auto ids=source->readerIds();source.reset();for(const auto& id:ids)ReaderRequest(registry,"{\"version\":1,\"action\":\"readerForget\",\"readerId\":\""+id+"\"}");}catch(...){source.reset();}}
    static bool HasHint(const std::string& json,const char* hint) {
        rapidjson::Document d;d.Parse<rapidjson::kParseValidateEncodingFlag|rapidjson::kParseIterativeFlag>(json.data(),json.size());if(!d.IsObject() || !d.HasMember("tracks") || !d["tracks"].IsArray())return false;
        for(const auto& t:d["tracks"].GetArray())if(t.IsObject() && t.HasMember("containerHint") && t["containerHint"].IsString() && std::string(t["containerHint"].GetString(),t["containerHint"].GetStringLength())==hint)return true;return false;
    }
public:
    static bool ExtendedDeclared(const std::string& json){return ExtendedIndex && HasHint(json,"mp4-indexed");}
    static bool Declared(const std::string& json){return HasHint(json,Profile::Hint()) || ExtendedDeclared(json);}
    static void CheckProfile(const std::string& json){Plan(json);}
    SharedMuxedBridge(const std::filesystem::path& root,const std::filesystem::path& receipts,const std::string& json,typename Layout::Validate validation,Layout layout=Layout()):registry(receipts),validate(std::move(validation)) {
        auto next=Plan(json);next->layout=std::move(layout);
        supported(next->prefix<=Profile::MaxAppend,"Initial muxed prefix exceeds 16 MiB");source=std::make_shared<ResourceSource>(root,receipts,json);
        try {materialize(*next,nullptr);Require(next->layout.Initialized() && !next->layout.tracks[0].index.Samples().empty() && (next->audio.empty() || !next->layout.tracks[1].index.Samples().empty()),Profile::Tag(),"Wait for initialization and complete media on required tracks","waiting_initialization");current=std::move(next);}
        catch(const Error&){cleanup();throw;}catch(const std::exception& e){cleanup();throw Error("unsupported_media",Profile::Tag(),e.what());}
    }
    ~SharedMuxedBridge(){cancel();cleanup();}
    void cancel(){cancelled.store(true);if(source)source->cancel();}
    std::string videoCodec() const{return std::atomic_load(&current)->video;}
    std::string audioCodec() const{return std::atomic_load(&current)->audio;}
    bool extendedIndex() const{return std::atomic_load(&current)->extended;}
    uint64_t completeIndexedSize() const {
        const auto p=std::atomic_load(&current);
        return p->extended && p->complete ? p->prefix : 0;
    }
    int64_t readCompleteIndexed(uint64_t at,void* data,size_t count) {
        try {
            check();
            const auto p=std::atomic_load(&current);
            if(!p->extended || !p->complete || !data || at>p->prefix)return -1;
            const auto length=size_t((std::min)({uint64_t(count),p->prefix-at,uint64_t(65536)}));
            if(!length)return 0;
            exact(p->resource,at,data,length);
            decoderBytes[0].fetch_add(length);
            return int64_t(length);
        }catch(const Error& e){if(e.code!="cancelled")fail(e.code);return -1;}
        catch(...){fail("muxed-read-error");return -1;}
    }
    harvester::Snapshot snapshot() const{return std::atomic_load(&current)->legacy;}
    bool readIndex(unsigned k,uint64_t at,void* data,size_t count){try{const auto p=std::atomic_load(&current);return read(*p,k,at,data,count);}catch(const Error& e){if(e.code!="cancelled")fail(e.code);return false;}catch(...){fail("muxed-index-error");return false;}}
    int64_t readPayload(unsigned k,uint64_t at,void* data,size_t count,bool decoder=false) {
        try{check();Require(k<2 && count<=65536 && at<=MaxByte && count<=MaxByte-at && (data || !count),Profile::Tag(),"Invalid bounded read","invalid-read");const auto p=std::atomic_load(&current);const auto size=p->layout.tracks[k].bytes;
            if(!count)return 0;
            if(at>=size)return at==size && (p->complete || (k<p->legacy.tracks.size() &&
                (p->extended || Profile::AllowsOrigin(p->video,p->audio)) && harvester::EndReady(p->legacy.tracks[k])))?0:-1;
            const auto n=size_t((std::min)(uint64_t(count),size-at));std::vector<uint8_t> bytes(n);
            Require(read(*p,k,at,bytes.data(),n,decoder),Profile::Tag(),"Virtual read exceeds confirmed bytes","source-truncated");check();std::memcpy(data,bytes.data(),n);decoderBytes[k].fetch_add(n);return int64_t(n);
        }catch(const Error& e){if(e.code!="cancelled")fail(e.code);return -1;}catch(...){fail("muxed-read-error");return -1;}
    }
    void publish(const std::string& json) {
        std::lock_guard<std::mutex> lock(publication);check();const auto old=std::atomic_load(&current);auto next=Plan(json);Advance(old->model,next->model);
        supported(next->prefix-old->prefix<=Profile::MaxAppend,"Publish at most 16 MiB of new muxed bytes");
        try{source->publish(json);materialize(*next,old.get());std::shared_ptr<const Published> accepted=std::move(next);std::atomic_store(&current,std::move(accepted));}
        catch(const Error& e){fail(e.code);throw;}catch(const std::exception& e){fail("unsupported_media");throw Error("unsupported_media",Profile::Tag(),e.what());}
    }
    void verify(){check();try{source->verifyPinned();}catch(const Error& e){fail(e.code);throw;}}
    std::vector<BoundResource> bindings() const {const auto p=std::atomic_load(&current);std::vector<BoundResource> out;for(const auto& id:p->ids){if(id.empty())continue;auto b=source->binding(p->resource);b.id=id;out.push_back(std::move(b));}return out;}
    std::string details() const {
        const auto p=std::atomic_load(&current);rapidjson::Document d;d.SetObject();auto& a=d.GetAllocator();d.AddMember("schemaVersion",2,a);d.AddMember("generation",Value(std::to_string(p->model.generation).c_str(),a),a);d.AddMember("revision",Value(std::to_string(p->model.revision).c_str(),a),a);d.AddMember("writerInstanceId",Value(p->model.writer.c_str(),a),a);
        d.AddMember("mediaMode",Value(p->extended?"growing-indexed-mp4":Profile::Mode(p->video,p->audio),a),a);d.AddMember("muxed",!p->audio.empty(),a);if(p->audio.empty())d.AddMember("singleTrack",true,a);d.AddMember("segments",false,a);d.AddMember("videoContainer",Value(Profile::Name(),a),a);d.AddMember("audioContainer",Value(p->audio.empty()?"":Profile::Name(),a),a);d.AddMember("decoderContainer",Value(Profile::DecoderName(),a),a);d.AddMember("videoCodec",Value(p->video.c_str(),a),a);d.AddMember("audioCodec",Value(p->audio.c_str(),a),a);
        Value bytes(rapidjson::kObjectType);bytes.AddMember("video",Value(std::to_string(decoderBytes[0].load()).c_str(),a),a);bytes.AddMember("audio",Value(std::to_string(decoderBytes[1].load()).c_str(),a),a);d.AddMember("decoderIoBytes",bytes,a);d.AddMember("physicalResources",1,a);d.AddMember("fragments",uint32_t(p->layout.Fragments()),a);
        if(!p->model.metadata.empty()){rapidjson::Document m;m.Parse(p->model.metadata.c_str());Value v(m,a);d.AddMember("metadata",v,a);}
        Value tracks(rapidjson::kArrayType);for(unsigned k=0;k<p->legacy.tracks.size();++k){const auto& t=p->model.tracks.at(p->ids[k]);Value v(rapidjson::kObjectType);v.AddMember("index",k,a);v.AddMember("id",Value(t.id.c_str(),a),a);v.AddMember("kind",Value(t.kind.c_str(),a),a);v.AddMember("label",Value(t.label.c_str(),a),a);v.AddMember("language",Value(t.language.c_str(),a),a);v.AddMember("default",t.defaultTrack,a);v.AddMember("required",true,a);v.AddMember("ready",true,a);v.AddMember("state","ready",a);v.AddMember("errorCode","",a);v.AddMember("error","",a);v.AddMember("codec",Value(k?p->audio.c_str():p->video.c_str(),a),a);v.AddMember("container",Value(Profile::Name(),a),a);v.AddMember("decoderIoBytes",Value(std::to_string(decoderBytes[k].load()).c_str(),a),a);tracks.PushBack(v,a);}d.AddMember("mediaTracks",tracks,a);d.AddMember("subtitleTracks",Value(rapidjson::kArrayType),a);return lease_detail::Encode(d);
    }
};
}} // namespace foxicmp::progressive
