// Growing TS over confirmed, immutable SHA ranges.
// GPL-3.0-or-later. No network, extra media file or player-owned profile writes.
#pragma once
#include "progressivetsstream.h"
#include "DSUtil/HarvesterTSGrowing.h"
#include <string_view>
namespace foxicmp { namespace progressive {
enum class GrowingTsStorage { Default, SharedIndexBlocks };
struct GrowingTsProfile {
    struct Pair {const char* video;const char* audio;const char* mode;};
    static constexpr Pair profiles[]={
        {"h264","aac-lc","growing-muxed-mpegts-h264-aac-lc"},
        {"hevc","","growing-mpegts-hevc-video"},
        {"hevc","aac-lc","growing-mpegts-hevc-aac-lc"},
        {"hevc","ac3","growing-mpegts-hevc-ac3"},
        {"hevc","eac3","growing-mpegts-hevc-eac3"},
        {"h264","he-aac","growing-mpegts-h264-he-aac"},
        {"h264","ac3","growing-mpegts-h264-ac3"},
        {"h264","eac3","growing-mpegts-h264-eac3"},
        {"mpeg2","","growing-mpegts-mpeg2-video"},
        {"mpeg2","aac-lc","growing-mpegts-mpeg2-aac-lc"},
    };
    static const Pair& Find(const std::string& video,const std::string& audio) {
        for(const auto& pair:profiles)if(video==pair.video && audio==pair.audio)return pair;
        throw Error("unsupported_media","growingTs","Unsupported growing MPEG-TS codec pair");
    }
    static unsigned Type(std::string_view codec) {
        if(codec=="hevc")return 0x24;
        if(codec=="mpeg2")return 0x02;
        if(codec=="h264")return 0x1b;
        if(codec=="aac-lc" || codec=="he-aac")return 0x0f;
        if(codec=="ac3")return 0x81;
        return codec=="eac3"?0x87:0;
    }
};
inline const char* GrowingTsCodecCapabilities(){
    return R"({"ok":true,"version":1,"containerHint":"mpegts-growing","profiles":["growing-muxed-mpegts-h264-aac-lc","growing-mpegts-hevc-video","growing-mpegts-hevc-aac-lc","growing-mpegts-hevc-ac3","growing-mpegts-hevc-eac3","growing-mpegts-h264-he-aac","growing-mpegts-h264-ac3","growing-mpegts-h264-eac3","growing-mpegts-mpeg2-video","growing-mpegts-mpeg2-aac-lc","growing-separate-mpegts-h264-aac-lc"],"separateResources":true,"independentTrackEof":true,"decoderContainer":"fmp4","integrityRequired":true,"closedGopPublication":true,"singleProgram":true,"maxExtendedInputBytes":268435456,"maxAppendBytes":16777216,"heAacDeclaration":"explicit-adts-core-22050-or-24000","discontinuity":false,"clockRollover":false})";
}
class TsGrowingStream {
    // Scratch used only while building a publication. Decoder reads continue
    // to verify the pinned file on demand, including after a backwards seek.
    struct VerifiedWindow {
        static constexpr uint64_t Capacity=65536;
        std::vector<char> bytes;
        uint64_t offset=0;
    };
    using Parser=harvester::ts::GrowingTransport;
    const GrowingTsStorage storage;
    struct Parsing {
        std::array<Parser,2> transports{Parser(),Parser(true)};harvester::ts::Segment video;
        size_t videoBytes=0;std::array<std::shared_ptr<harvester::ts::AccessIndex>,2> index;
    };
    struct Published {Snapshot model;
        std::array<std::string,2> resources,ids;
        std::array<uint64_t,2> prefix{};
        std::array<bool,2> complete{};
        const GrowingTsProfile::Pair* profile=nullptr;
        bool separate=false;std::shared_ptr<const Parsing> parser;};
    std::shared_ptr<ResourceSource> source;std::filesystem::path registry;
    std::shared_ptr<const Published> current;std::mutex publication;mutable std::mutex errors;
    std::atomic<bool> cancelled{false},failed{false};std::string errorCode,errorText;
    static void supported(bool b,const char* why){Require(b,"growingTs",why,"unsupported_media");}
    static uint64_t origin(const Snapshot& m){supported(m.offset>=0,"Growing origin must be nonnegative");const auto t=uint64_t(m.offset),n=t/10000000*90000+(t%10000000*90000+9999999)/10000000;supported(n<(uint64_t(1)<<33) && harvester::Time100ns(int64_t(n),90000)==m.offset,"Growing origin must equal a rescaled 90 kHz clock");return n;}
    static std::shared_ptr<Published> plan(Snapshot snapshot) {
        auto out=std::make_shared<Published>();out->model=std::move(snapshot);const auto& m=out->model;
        supported(!m.live && !m.hasWindow && m.knownDuration && m.numerator==1 && m.denominator==10000000 &&
                  (m.tracks.size()==1 || m.tracks.size()==2) &&
                  (m.resources.size()==1 || (m.resources.size()==2 && m.tracks.size()==2)),
                  "Growing TS requires known-duration VOD with scalar resources");origin(m);
        out->separate=m.resources.size()==2;
        Require(m.state!="failed" && m.state!="cancelled","growingTs","Writer failed or cancelled","writer-failed");
        const bool solo=m.tracks.size()==1;
        std::array<std::string,2> codecs{"h264",solo?"":"aac-lc"};
        for(const auto& item:m.tracks){
            const auto& t=item.second;
            supported((t.kind=="video" || (!solo && t.kind=="audio")) && t.required &&
                      t.container=="mpegts-growing" && !t.resource.empty() && t.segments.empty() && t.initialization.empty(),
                      "Growing TS requires required scalar codec views without external init");
            const unsigned k=t.kind=="video"?0:1;
            supported(out->ids[k].empty(),"Duplicate growing track kind");
            out->ids[k]=t.id;
            if(!t.codec.empty())codecs[k]=t.codec;
            if(solo)supported(!t.codec.empty(),"Video-only growing TS needs an explicit codec hint");
            Require(t.state!="failed" && t.state!="cancelled","growingTs","Track writer failed","resource-failed");
            out->resources[k]=t.resource;
        }
        supported(!out->ids[0].empty() && (solo || !out->ids[1].empty()),"Growing TS needs a video track");
        out->profile=&GrowingTsProfile::Find(codecs[0],codecs[1]);
        const auto& v=m.tracks.at(out->ids[0]);const auto& a=solo?v:m.tracks.at(out->ids[1]);
        const bool extended=out->profile!=&GrowingTsProfile::profiles[0];
        if(out->separate)supported(!extended && out->resources[0]!=out->resources[1],
            "Separate growing TS requires distinct AVC/AAC resources");
        else supported(solo || out->resources[0]==out->resources[1],"Muxed TS views must share one resource");
        if(extended || out->separate)supported(!v.codec.empty() && (solo || !a.codec.empty()),"Extended growing TS needs explicit codec hints");
        if(!out->separate)supported(v.state==a.state && v.initializationReady==a.initializationReady,"Growing views need equal readiness/state");
        for(unsigned k=0;k<(solo?1u:2u);++k){
            const auto& r=m.resources.at(out->resources[k]);
            const auto& t=m.tracks.at(out->ids[k]);
            Require(r.integrity,"growingTs","Growing TS requires SHA-256","integrity-required");
            const uint64_t limit=extended || out->separate?256*1024*1024:uint64_t(SIZE_MAX);
            supported(!r.retired && (!r.known || r.length<=limit),"Invalid growing resource length/state");
            Require(r.state!="failed" && r.state!="cancelled","growingTs","Resource writer failed","resource-failed");
            for(const auto& range:r.ranges){
                supported(range.offset==out->prefix[k],"Growing TS needs a contiguous confirmed prefix");
                out->prefix[k]=range.offset+range.length;
            }
            supported(out->prefix[k]<=limit,"Growing TS prefix exceeds its profile limit");
            out->complete[k]=r.state=="complete" && r.known && out->prefix[k]==r.length && t.state=="complete" &&
                         (!extended || m.state=="complete");
        }
        return out;
    }
    void check() const {Require(!cancelled.load(),"growingTs","Growing reader cancelled","cancelled");if(failed.load()){std::lock_guard<std::mutex> lock(errors);throw Error(errorCode.empty()?"session_closed":errorCode.c_str(),"growingTs",errorText.empty()?"Growing reader failed":errorText.c_str());}}
    void fail(const std::string& code,const std::string& text){failed.store(true);std::lock_guard<std::mutex> lock(errors);if(errorCode.empty()){errorCode=code;errorText=text;}}
    void exact(const std::string& id,uint64_t at,void* data,size_t count) {
        auto* out=static_cast<char*>(data);for(size_t n=0;n<count;){check();const auto part=(std::min)(size_t(65536),count-n);const auto r=source->read(id,at+n,out+n,part);Require(r.data() && r.bytes==part,"growingTs",r.reason.c_str(),r.data()?"source-truncated":r.code.c_str());n+=part;}check();
    }
    void copyVerified(const std::string& id,uint64_t prefix,VerifiedWindow& window,
                      uint64_t offset,uint8_t* out,size_t size) {
        supported(offset<=prefix && size<=prefix-offset,"PES exceeds the confirmed TS prefix");
        while(size){
            check();
            const auto base=offset-offset%VerifiedWindow::Capacity;
            if(window.bytes.empty() || window.offset!=base){
                window.offset=base;
                window.bytes.resize(size_t((std::min)(VerifiedWindow::Capacity,prefix-base)));
                exact(id,base,window.bytes.data(),window.bytes.size());
            }
            const auto inside=size_t(offset-base);
            const auto count=(std::min)(size,window.bytes.size()-inside);
            std::memcpy(out,window.bytes.data()+inside,count);
            offset+=count;out+=count;size-=count;
        }
    }
    std::vector<uint8_t> gather(const std::string& id,const harvester::ts::Pes& pes,
                                VerifiedWindow* verified=nullptr,uint64_t prefix=0) {
        if(verified){
            std::vector<uint8_t> bytes(pes.size);
            size_t at=0;
            for(const auto& range:pes.payload){
                supported(range.offset>=pes.transportOffset && range.offset<=pes.transportEnd &&
                          range.size<=pes.transportEnd-range.offset && range.size<=bytes.size()-at,
                          "Growing PES ranges exceed bounds");
                copyVerified(id,prefix,*verified,range.offset,bytes.data()+at,range.size);
                at+=range.size;
            }
            supported(at==bytes.size(),"Incomplete growing payload ranges");
            return bytes;
        }
        std::vector<uint8_t> bytes(pes.size),window(65536);size_t at=0,n=0;uint64_t start=0;
        for(const auto& range:pes.payload){supported(range.offset>=pes.transportOffset && range.offset<=pes.transportEnd && range.size<=pes.transportEnd-range.offset && range.size<=bytes.size()-at,"Growing PES ranges exceed bounds");size_t copied=0;
            while(copied<range.size){const auto pos=uint64_t(range.offset)+copied;if(!n || pos<start || pos-start>=n){start=pos;n=size_t((std::min)(uint64_t(65536),uint64_t(pes.transportEnd)-pos));exact(id,pos,window.data(),n);}const auto count=(std::min)(range.size-copied,n-size_t(pos-start));std::memcpy(bytes.data()+at,window.data()+size_t(pos-start),count);at+=count;copied+=count;}}
        supported(at==bytes.size(),"Incomplete growing payload ranges");return bytes;
    }
    void accept(Parsing& p,const Parser& transport,unsigned kind,harvester::ts::Segment batch,const Published& state,
                VerifiedWindow* verified) {
        if(batch.packets.empty())return;
        const auto& program=transport.program(kind);
        const bool shareBlocks=storage==GrowingTsStorage::SharedIndexBlocks;
        if(!p.index[kind])p.index[kind]=std::make_shared<harvester::ts::AccessIndex>(
            program,size_t(transport.initEnd()),origin(state.model),shareBlocks);
        auto next=harvester::ts::AccessPes(program,batch,[&](const harvester::ts::Pes& unit){return gather(state.resources[kind],unit,verified,state.prefix[kind]);},
            origin(state.model),p.index[kind]->configuration(),kind==1 && std::string_view(state.profile->audio)=="he-aac",
            true,harvester::ts::CacheAvcPacketSize || shareBlocks);
        supported(next.start>=(kind?-10000000:0) && (!p.index[kind]->samples().empty() || next.start<=(kind?112:10000000)),"Growing track must start near timeline zero");
        supported(next.end<=state.model.duration || uint64_t(next.end)-uint64_t(state.model.duration)<=uint64_t(harvester::ts::ClockTolerance),"Growing packet exceeds declared duration");
        uint64_t end=0;for(const auto& unit:batch.packets)end=(std::max)(end,uint64_t(unit.transportEnd));
        const bool alignAacClock=kind==1 && !state.separate && next.config.type==0x0f && !next.config.heAac;
        p.index[kind]->appendParsed(std::move(next),end,alignAacClock);check();
    }
    void materialize(Published& next,const Published* old) {
        auto p=old?std::make_shared<Parsing>(*old->parser):std::make_shared<Parsing>();
        for(unsigned input=0;input<(next.separate?2u:1u);++input){
            if(!next.model.tracks.at(next.ids[input]).initializationReady)continue;
            if(old && old->prefix[input]==next.prefix[input] && old->complete[input]==next.complete[input] &&
               old->model.tracks.at(old->ids[input]).initializationReady)continue;
            auto& transport=p->transports[input];
            for(unsigned k=0;k<2;++k)
                if((!next.separate || k==input) && p->index[k])
                    p->index[k]=std::make_shared<harvester::ts::AccessIndex>(*p->index[k]);
            const auto position=transport.parsedBytes()+transport.pendingPacketBytes();
            supported(next.prefix[input]>=position && next.prefix[input]-position<=harvester::ts::MaxSegmentBytes,
                      "Publish growing bytes in increments of at most 16 MiB per resource");
            VerifiedWindow readWindow;
            auto* verified=harvester::ts::CacheAvcPacketSize || storage==GrowingTsStorage::SharedIndexBlocks
                ? &readWindow : nullptr;
            const auto flushVideo=[&]{
                if(p->video.packets.empty())return;
                supported(transport.hasClock(),"Growing video GOP needs a PCR");
                accept(*p,transport,0,std::move(p->video),next,verified);p->video={};p->videoBytes=0;
            };
            const auto verifyProgram=[&]{
                const auto video=input==1?0:GrowingTsProfile::Type(next.profile->video);
                const auto audio=next.separate && input==0?0:GrowingTsProfile::Type(next.profile->audio);
                supported(transport.program(0).streamType==video && transport.program(1).streamType==audio,
                          "Growing TS PMT disagrees with declared profiles");
            };
            const auto onPes=[&](unsigned kind,harvester::ts::Pes unit){
                verifyProgram();
                if(kind){
                    harvester::ts::Segment batch;batch.packets.push_back(std::move(unit));
                    accept(*p,transport,1,std::move(batch),next,verified);return;
                }
                const auto bytes=gather(next.resources[0],unit,verified,next.prefix[0]);
                const auto boundary=harvester::ts::VideoBoundary(transport.program(0).streamType,{bytes.data(),bytes.size()});
                if(boundary)flushVideo();
                supported(!p->video.packets.empty() || boundary,"Growing video must begin at a closed random-access point");
                supported(unit.size<=harvester::ts::MaxSegmentBytes-p->videoBytes && p->video.packets.size()<harvester::ts::MaxAccessUnits,
                          "Growing GOP exceeds bounded staging");
                p->videoBytes+=unit.size;p->video.packets.push_back(std::move(unit));
            };
            std::vector<uint8_t> bytes(65536);
            for(uint64_t at=position;at<next.prefix[input];){
                check();const auto count=size_t((std::min)(uint64_t(bytes.size()),next.prefix[input]-at));
                exact(next.resources[input],at,bytes.data(),count);transport.append({bytes.data(),count},onPes);at+=count;
            }
            if(transport.ready())verifyProgram();
            if(next.complete[input]){
                transport.finish(onPes);
                if(!input)flushVideo();
                supported(p->index[input] && (next.separate || next.ids[1].empty() || p->index[1]),
                          "Completed growing TS has no required access units");
            }
        }
        check();next.parser=std::move(p);
    }
    void cleanup() noexcept {if(!source)return;try{const auto ids=source->readerIds();source.reset();for(const auto& id:ids)ReaderRequest(registry,"{\"version\":1,\"action\":\"readerForget\",\"readerId\":\""+id+"\"}");}catch(...){source.reset();}}
public:
    using Status=TsResourceStream::Status;using Packet=TsResourceStream::Packet;
    static bool Declared(const std::string& json){const auto d=catalog_detail::Json(json,harvester::MaxManifestBytes,"$");if(d.HasMember("tracks") && d["tracks"].IsArray())for(const auto& t:d["tracks"].GetArray())if(t.IsObject() && t.HasMember("containerHint") && t["containerHint"].IsString() && std::string(t["containerHint"].GetString(),t["containerHint"].GetStringLength())=="mpegts-growing")return true;return false;}
    static void CheckProfile(const std::string& json){plan(Parse(json));}
    TsGrowingStream(const std::filesystem::path& root,const std::filesystem::path& receipts,const std::string& json,
                    GrowingTsStorage indexStorage=GrowingTsStorage::Default)
        :storage(indexStorage),registry(receipts){auto next=plan(Parse(json));source=std::make_shared<ResourceSource>(root,receipts,json);try{materialize(*next,nullptr);current=std::move(next);}catch(const harvester::ts::Error& e){cleanup();throw Error(e.code.c_str(),"growingTs",e.what());}catch(const Error&){cleanup();throw;}catch(const std::exception& e){cleanup();throw Error("unsupported_media","growingTs",e.what());}}
    ~TsGrowingStream(){cancel();cleanup();}
    void cancel(){cancelled.store(true);if(source)source->cancel();}
    void publish(const std::string& json){
        std::lock_guard<std::mutex> lock(publication);check();
        auto old=std::atomic_load(&current);
        auto snapshot=Parse(json);
        Advance(old->model,snapshot);
        if(old->separate){
            for(const auto& item:old->model.tracks){
                const auto& track=snapshot.tracks.at(item.first);
                const auto& resource=snapshot.resources.at(track.resource);
                if(track.state=="failed" || track.state=="cancelled" ||
                   resource.state=="failed" || resource.state=="cancelled"){
                    fail("resource-failed","Required MPEG-TS input failed or was cancelled");
                    check();
                }
            }
        }
        auto next=plan(std::move(snapshot));
        for(unsigned k=0;k<(next->separate?2u:1u);++k){
            const auto previous=old->model.tracks.at(old->ids[k]).initializationReady?old->prefix[k]:0;
            supported(next->prefix[k]>=previous && next->prefix[k]-previous<=harvester::ts::MaxSegmentBytes,
                      "Publish at most 16 MiB of growing bytes at a time per resource");
        }
        try{
            source->publish(json);materialize(*next,old.get());
            std::shared_ptr<const Published> accepted=std::move(next);std::atomic_store(&current,std::move(accepted));
        }catch(const harvester::ts::Error& e){fail(e.code,e.what());throw Error(e.code.c_str(),"growingTs",e.what());}
        catch(const Error& e){fail(e.code,e.what());throw;}
        catch(const std::exception& e){fail("growing-ts-error",e.what());throw;}
    }
    Snapshot model() const{return std::atomic_load(&current)->model;}
    std::shared_ptr<const harvester::ts::AccessIndex> index(unsigned kind) const{check();Require(kind<2,"track","Unknown growing track","unknown-track");return std::atomic_load(&current)->parser->index[kind];}
    size_t seekSample(unsigned kind,int64_t position) const{const auto i=index(kind);return i?i->seekSample(position):0;}
    void ensureOpen() const{check();}
    bool usesCatalog() const{return false;}
    const GrowingTsProfile::Pair& profile() const{return *std::atomic_load(&current)->profile;}
    bool separate() const{return std::atomic_load(&current)->separate;}
    bool isMuxed() const{return !separate() && *profile().audio!=0;}
    const char* mode() const{return separate()?"growing-separate-mpegts-h264-aac-lc":profile().mode;}
    Status status() const{
        const auto state=std::atomic_load(&current);
        Status out;out.revision=state->model.revision;out.resources=state->separate?2:1;
        out.complete=state->complete[0] && (state->ids[1].empty() || state->complete[1]);
        out.available=state->model.duration;
        for(unsigned k=0;k<(state->ids[1].empty()?1u:2u);++k){
            out.bytes[k]=state->prefix[k];out.trackComplete[k]=state->complete[k];
            const auto& index=state->parser->index[k];
            out.initialized[k]=index && !index->samples().empty();
            if(index){
                out.units[k]=index->samples().size();
                out.ready[k]=(std::max)(int64_t(0),(std::min)(state->model.duration,index->readyEnd()));
            }
            if(!(state->separate && out.trackComplete[k]))out.available=(std::min)(out.available,out.ready[k]);
        }
        if(cancelled.load())out.code="cancelled";
        else if(failed.load()){
            std::lock_guard<std::mutex> lock(errors);
            out.code=errorCode.empty()?"session_closed":errorCode;
        }
        if(!out.code.empty()){out.available=0;out.complete=false;}
        return out;
    }
    Packet sample(unsigned kind,size_t position,bool encoded=false){Packet out;try{check();Require(kind<2,"track","Unknown growing track","unknown-track");const auto state=std::atomic_load(&current);const auto& index=state->parser->index[kind];if(!index || position>=index->samples().size()){out.result={state->complete[kind]?"eof":"waiting-segment","Wait for complete PES/GOP",0};return out;}const auto& unit=index->samples()[position];harvester::ts::Pes pes;pes.transportOffset=size_t(unit.sample.offset);pes.transportEnd=size_t(unit.sample.offset+unit.sample.size);pes.payload=encoded?unit.encoded:unit.payload;for(const auto& r:pes.payload)pes.size+=r.size;const auto bytes=gather(state->resources[kind],pes);check();out.bytes.assign(bytes.begin(),bytes.end());out.sample=unit.sample;out.result={"data","Verified growing TS access unit",out.bytes.size()};}catch(const Error& e){if(e.code!="cancelled")fail(e.code,e.what());out.bytes.clear();out.result={e.code,e.what(),0};}return out;}
    ResourceRead read(unsigned kind,uint64_t offset,void* data,size_t count){
        try{check();if(kind>=2 || offset>MaxByte || count>65536 || count>MaxByte-offset || (!data && count))return {"invalid-read","Invalid bounded growing read",0};
            const auto state=std::atomic_load(&current);if(state->ids[kind].empty())return {"unknown-track","Unknown growing track",0};
            if(offset>state->prefix[kind])return {state->complete[kind]?"out-of-range":"waiting-range","Growing byte tail",0};
            if(!count)return {"data","Empty growing read",0};if(offset==state->prefix[kind])return {state->complete[kind]?"eof":"waiting-range","Growing byte tail",0};
            const auto result=source->read(state->resources[kind],offset,data,size_t((std::min)(uint64_t(count),state->prefix[kind]-offset)));if(!result.data())fail(result.code,result.reason);return result;
        }catch(const Error& e){return {e.code,e.what(),0};}
    }
    std::vector<BoundResource> bindings() const{const auto state=std::atomic_load(&current);std::vector<BoundResource> out;for(unsigned k=0;k<2;++k){if(state->ids[k].empty())continue;auto b=source->binding(state->resources[k]);b.id=state->ids[k];out.push_back(std::move(b));}return out;}
    void verify(){check();try{source->verifyPinned();}catch(const Error& e){fail(e.code,e.what());throw;}}
    std::vector<std::string> readerIds() const{return source->readerIds();}
    std::shared_ptr<std::atomic<bool>> releaseReceipt() const{return source->releaseReceipt();}
};

class TsPlaybackInput {
    std::unique_ptr<TsResourceStream> segments;std::unique_ptr<TsGrowingStream> growing;
public:
    using Status=TsResourceStream::Status;using Packet=TsResourceStream::Packet;
    static bool Declared(const std::string& json){return TsGrowingStream::Declared(json) || TsResourceStream::Declared(json);}
    static void CheckProfile(const std::string& json){if(TsGrowingStream::Declared(json))TsGrowingStream::CheckProfile(json);else TsResourceStream::CheckProfile(json);}
    TsPlaybackInput(const std::filesystem::path& root,const std::filesystem::path& registry,const std::string& json,
                    GrowingTsStorage storage=GrowingTsStorage::Default) {
        if(TsGrowingStream::Declared(json))growing=std::make_unique<TsGrowingStream>(root,registry,json,storage);
        else segments=std::make_unique<TsResourceStream>(root,registry,json);
    }
    bool isGrowing() const{return bool(growing);}
    bool isMuxed() const{return growing?growing->isMuxed():segments->isMuxed();}
    const GrowingTsProfile::Pair& profile() const{return growing?growing->profile():GrowingTsProfile::profiles[0];}
    const char* growingMode() const{return growing?growing->mode():nullptr;}
    size_t trackCount() const{return *profile().audio?2:1;}
    bool usesCatalog() const{return !growing && segments->usesCatalog();}
    Snapshot model() const{return growing?growing->model():segments->model();}
    Status status() const{return growing?growing->status():segments->status();}
    auto index(unsigned k) const{return growing?growing->index(k):segments->index(k);}
    size_t seekSample(unsigned k,int64_t at) const{return growing?growing->seekSample(k,at):segments->seekSample(k,at);}
    Packet sample(unsigned k,size_t i,bool encoded=false){return growing?growing->sample(k,i,encoded):segments->sample(k,i,encoded);}
    ResourceRead read(unsigned k,uint64_t at,void* p,size_t n){return growing?growing->read(k,at,p,n):segments->read(k,at,p,n);}
    void ensureOpen() const{if(growing)growing->ensureOpen();else segments->ensureOpen();}
    void verify(){if(growing)growing->verify();else segments->verify();}
    void publish(const std::string& json){if(growing)growing->publish(json);else segments->publish(json);}
    void cancel(){if(growing)growing->cancel();else segments->cancel();}
    auto bindings() const{return growing?growing->bindings():segments->bindings();}
    auto readerIds() const{return growing?growing->readerIds():segments->readerIds();}
    auto releaseReceipt() const{return growing?growing->releaseReceipt():segments->releaseReceipt();}
};
}} // namespace foxicmp::progressive
