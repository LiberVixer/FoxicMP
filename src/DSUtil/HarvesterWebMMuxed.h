// Two single-track WebM views of one growing, verified physical resource.
// GPL-3.0-or-later. Original blocks/payload stay in the source file.
#pragma once
#include "HarvesterWebM.h"
#include <array>
#include <memory>
#include <cmath>
#include <map>

namespace harvester { namespace muxwebm {
constexpr uint64_t MaxAppend=16777216,MaxInit=1048576,MaxCluster=16777216;
using Bytes=std::vector<uint8_t>;
using webm::Check;
inline Bytes Size(uint64_t n) {
    for(unsigned w=1;w<=8;++w)if(n<(uint64_t(1)<<(7*w))-1){Bytes b(w);for(unsigned i=0;i<w;++i)b[w-1-i]=uint8_t(n>>(8*i));b[0]|=uint8_t(0x80u>>(w-1));return b;}
    throw std::runtime_error("WebM projected size overflow");
}
inline Bytes Header(uint32_t id,uint64_t n) {
    Bytes out;unsigned w=1;while(w<4 && id>=(uint32_t(1)<<(8*w)))++w;
    for(unsigned i=w;i;--i)out.push_back(uint8_t(id>>((i-1)*8)));const auto size=Size(n);out.insert(out.end(),size.begin(),size.end());return out;
}
inline Bytes Element(uint32_t id,webm::Data d){auto out=Header(id,d.size);if(d.size)out.insert(out.end(),d.bytes,d.bytes+d.size);return out;}
inline void Join(Bytes& a,const Bytes& b){a.insert(a.end(),b.begin(),b.end());}
struct Span {uint64_t offset=0,length=0,physical=0;std::shared_ptr<const Bytes> memory;};
struct View {uint32_t id=0;uint64_t bytes=0;std::vector<Span> spans;WebMIndex index;};
class Layout {
public:
    using Read=WebMRead;
    using Validate=std::function<void(unsigned,const WebMInfo&)>;
    using AudioValidate=std::function<void(webm::Data,int64_t,int64_t)>;
    std::array<View,2> tracks;
    explicit Layout(bool durations=false,bool videoOnly=false):explicitVideoDuration(durations),singleVideo(videoOnly){}
private:
    bool explicitVideoDuration=false;
    bool singleVideo=false;
    bool matroskaProfile=false;
    bool reuseVerifiedCluster=false;
    Bytes ebml,info;std::array<Bytes,2> entries;
    uint64_t position=0,scanned=0,segmentData=0,segmentEnd=UINT64_MAX;
    uint64_t matroskaLength=0;
    uint64_t unknownScan=0;
    unsigned unknownChildren=0;
    size_t clusters=0,elements=0;bool started=false,hasInfo=false,hasTracks=false,initialized=false;
    struct Cue {uint64_t track,cluster,relative,state;};
    std::vector<Cue> cues;
    bool hasCues=false,hasAttachments=false;
    std::map<uint64_t,uint64_t> clusterSizes;
    std::map<uint64_t,uint32_t> codecStates;
    WebMInfo videoConfig;
    Bytes videoParameters;
    uint64_t stateInsertionBytes=0;
    static void Memory(View& view,Bytes bytes) {
        Check(bytes.size()<=uint64_t(INT64_MAX)-view.bytes,"Virtual WebM overflow");const auto n=bytes.size();view.spans.push_back({view.bytes,n,0,std::make_shared<const Bytes>(std::move(bytes))});view.bytes+=n;
    }
    void Cues(webm::Data data) {
        Check(!hasCues,"Repeated Matroska Cues");hasCues=true;
        for(const auto& point:data.Children(8192)){
            if(point.id==0xbf || point.id==0xec)continue;
            Check(point.id==0xbb && point.body.One(0xb3).Number()<=uint64_t(INT64_MAX)/1000000,
                  "Invalid Matroska CuePoint");
            std::set<uint64_t> tracksSeen;
            for(const auto& field:point.body.Children()){
                if(field.id==0xb3 || field.id==0xbf || field.id==0xec)continue;
                Check(field.id==0xb7 && tracksSeen.size()<2,"Invalid Matroska CueTrackPositions");
                const auto track=field.body.One(0xf7).Number(),cluster=field.body.One(0xf1).Number();
                const auto relative=webm::OptionalNumber(field.body,0xf0,0);
                const auto state=webm::OptionalNumber(field.body,0xea,0);
                const auto end=(std::min)(segmentEnd,matroskaLength)-segmentData;
                Check(track && track<=UINT32_MAX && tracksSeen.insert(track).second &&
                      cluster<end && relative<end-cluster && state<end,"Invalid Matroska cue identity or offset");
                cues.push_back({track,cluster,relative,state});
            }
            Check(!tracksSeen.empty(),"Matroska CuePoint lacks a track position");
        }
        Check(!cues.empty(),"Empty Matroska Cues");
        CheckCueTracks();
    }
    void CheckCueTracks() const {
        if(!hasTracks)return;
        for(const auto& cue:cues)
            Check(cue.track==tracks[0].id || (!singleVideo && cue.track==tracks[1].id),
                  "Matroska cue references an undeclared track");
    }
    void FinishCues() const {
        for(const auto& cue:cues){
            const auto cluster=clusterSizes.find(cue.cluster);
            Check(cluster!=clusterSizes.end() && cue.relative<cluster->second,
                  "Matroska cue does not reference a Cluster");
            if(cue.state){
                const auto state=codecStates.find(cue.state);
                Check(state!=codecStates.end() && state->second==cue.track,
                      "Matroska cue references an invalid CodecState");
            }
        }
    }
    void Attachments(webm::Data data) {
        Check(!hasAttachments,"Repeated Matroska Attachments");hasAttachments=true;
        std::set<uint64_t> files;
        for(const auto& file:data.Children(32)){
            if(file.id==0xbf || file.id==0xec)continue;
            Check(file.id==0x61a7 && files.size()<16,"Too many or invalid Matroska attached files");
            const auto uid=file.body.One(0x46ae).Number();
            const auto name=file.body.One(0x466e),type=file.body.One(0x4660),payload=file.body.One(0x465c);
            Check(uid && files.insert(uid).second && name.size>0 && name.size<=1024 &&
                  type.size>0 && type.size<=127 && payload.size>0,"Invalid Matroska attachment metadata");
        }
        Check(!files.empty(),"Empty Matroska Attachments");
        // Attachments are inert metadata. Never project or extract their data.
    }
    void Info(webm::Data data) {
        Check(!hasInfo && !hasTracks,"Repeated/misplaced WebM Info");
        std::set<uint32_t> unique;
        for(const auto& field:data.Children()) {
            Check(field.id==0xec || unique.insert(field.id).second,"Repeated WebM Info field");
            Check(field.id==0x2ad7b1 || field.id==0x4489 || field.id==0x4d80 || field.id==0x5741 || field.id==0x73a4 || field.id==0x4461 || field.id==0xec || field.id==0xbf,"Linked/unsupported WebM Info field");
            if(field.id==0x4489){const auto d=field.body.Float();Check(std::isfinite(d) && d>0 && d<=double(INT64_MAX)/10000.0,"Invalid WebM Duration");}
        }
        Check(webm::OptionalNumber(data,0x2ad7b1,1000000)==1000000,"Muxed WebM requires 1 ms timestamp scale");info=Element(0x1549a966,data);hasInfo=true;
    }
    void Tracks(webm::Data data) {
        Check(hasInfo && !hasTracks,"Repeated/misplaced WebM Tracks");unsigned count=0;std::array<uint64_t,2> uid{};
        for(const auto& child:data.Children()) {
            if(child.id==0xec || child.id==0xbf)continue;Check(child.id==0xae && ++count<=2,"Expected exactly two WebM TrackEntry elements");
            const auto type=child.body.One(0x83).Number();Check(type==1 || type==2,"Unsupported WebM track kind");const unsigned k=type==1?0:1;
            Check(!singleVideo || !k,"Unexpected audio in video-only WebM");
            Check(entries[k].empty(),"Duplicate WebM track kind");const auto id=child.body.One(0xd7).Number();Check(id && id<=UINT32_MAX,"Invalid WebM track number");tracks[k].id=uint32_t(id);
            uid[k]=child.body.One(0x73c5).Number();Check(uid[k],"Invalid WebM TrackUID");
            std::set<uint32_t> unique;
            for(const auto& field:child.body.Children()) {
                const auto f=field.id;
                Check(f==0xec || unique.insert(f).second,"Repeated WebM TrackEntry field");
                Check(f==0xd7 || f==0x73c5 || f==0x83 || f==0xb9 || f==0x88 || f==0x55aa || f==0x9c || f==0x55ee || f==0x23e383 || f==0x536e || f==0x22b59c || f==0x22b59d || f==0x86 || f==0x63a2 || f==0x258688 || f==0x56aa || f==0x56bb || f==0xe0 || f==0xe1 || f==0x23314f || f==0xec || f==0xbf,"External/linked/encrypted/unsupported WebM track field");
                if(f==0x55ee)Check(field.body.Number()==0,"Block additions are outside this profile");
            }
            if(!k){const auto v=child.body.One(0xe0);Check(webm::OptionalNumber(v,0x53c0,0)==0 && webm::OptionalNumber(v,0x9a,0)!=1 && webm::OptionalNumber(v,0x54b2,0)==0,"Alpha/interlaced/non-pixel video is unsupported");}
            entries[k]=Element(0xae,child.body);
        }
        Check(count==(singleVideo?1u:2u) && !entries[0].empty() &&
              (singleVideo || (!entries[1].empty() && tracks[0].id!=tracks[1].id && uid[0]!=uid[1])),
              "Unexpected WebM track count or duplicate track identity");hasTracks=true;
        if(matroskaProfile)CheckCueTracks();
    }
    void Initialize(const Validate& validate) {
        Check(hasInfo && hasTracks && !initialized,"Incomplete/repeated WebM initialization");
        for(unsigned k=0;k<(singleVideo?1u:2u);++k) {
            Bytes bytes=ebml;Join(bytes,Bytes{0x18,0x53,0x80,0x67,0x01,0xff,0xff,0xff,0xff,0xff,0xff,0xff});Join(bytes,info);Join(bytes,Element(0x1654ae6b,{entries[k].data(),entries[k].size()}));
            const auto config=WebMInitialization([&](uint64_t at,void* out,size_t n){if(!RangeReady(at,n,bytes.size()))return false;if(n)std::memcpy(out,bytes.data()+size_t(at),n);return true;},bytes.size(),int(k),true,explicitVideoDuration,matroskaProfile);
            validate(k,config);
            if(matroskaProfile && k==0)videoConfig=config;
            Memory(tracks[k],std::move(bytes));
        }
        initialized=true;
    }
    unsigned Kind(webm::Data block) const {
        Check(block.size>=4,"Truncated shared WebM block");const auto w=webm::Width(block.bytes[0],8);Check(block.size>w+3,"Empty shared WebM block");
        uint64_t id=block.bytes[0]&((0x80u>>(w-1))-1);for(unsigned i=1;i<w;++i)id=(id<<8)|block.bytes[i];
        Check(id==tracks[0].id || (!singleVideo && id==tracks[1].id),"WebM block references an undeclared track");return id==tracks[0].id?0:1;
    }
    std::vector<Span> WithParameters(webm::Element element,webm::Data body,webm::Data block) {
        const auto width=webm::Width(block.bytes[0],8);
        const auto head=width+3;
        Check(!(block.bytes[width+2]&6),"Matroska video CodecState requires unlaced random-access blocks");
        Check(videoParameters.size()<=MaxCluster-stateInsertionBytes,"Matroska decoder state projection exceeds 16 MiB");
        stateInsertionBytes+=videoParameters.size();
        std::vector<Span> out;
        const auto memory=[&](Bytes bytes){
            const auto length=bytes.size();
            out.push_back({0,length,0,std::make_shared<const Bytes>(std::move(bytes))});
        };
        const auto physical=[&](uint64_t at,uint64_t length){out.push_back({0,length,at,{}});};
        Bytes start;
        if(element.id==0xa0){
            // Keep CodecState, references and duration. A BlockGroup CRC
            // authenticates the original layout and cannot be copied here.
            Bytes fields;
            for(const auto& field:body.Children()){
                if(field.id!=0xa1 && field.id!=0xbf)Join(fields,Element(field.id,field.body));
            }
            auto inner=Header(0xa1,block.size+videoParameters.size());
            start=Header(0xa0,fields.size()+inner.size()+block.size+videoParameters.size());
            Join(start,fields);Join(start,inner);
        }else start=Header(0xa3,block.size+videoParameters.size());
        start.insert(start.end(),block.bytes,block.bytes+head);
        Join(start,videoParameters);memory(std::move(start));
        physical(block.base+head,block.size-head);
        return out;
    }
    void Cluster(const Read& read,const webm::Element& e,uint64_t prefix,const AudioValidate& audioValidate) {
        using namespace webm;
        Check(++clusters<=8192,"Too many shared WebM clusters");
        if(matroskaProfile)clusterSizes.emplace(e.start-segmentData,e.size);
        const auto raw=Body(read,e,prefix,MaxCluster);
        uint64_t stamp=0;
        Bytes clock;
        std::array<std::vector<Span>,2> selected;
        std::array<uint64_t,2> sizes{};
        unsigned children=0;
        for(size_t at=0;at<raw.size();){
            webm::Element child;
            Check(Header(raw.data()+at,raw.size()-at,child) && !child.unknown && child.end<=raw.size()-at &&
                  ++children<=65536,"Invalid Cluster child envelope");
            const Data body{raw.data()+at+size_t(child.data),size_t(child.size),e.data+at+child.data};
            if(child.id==0xe7){
                Check(clock.empty(),"Repeated Cluster timestamp");stamp=body.Number();clock=muxwebm::Element(child.id,body);
            }else if(child.id==0xa3 || child.id==0xa0){
                Check(!clock.empty(),"Block before Cluster timestamp");
                const auto group=child.id==0xa0?ReadBlockGroup(body,matroskaProfile):webm::BlockGroup{body};
                const auto k=Kind(group.block);
                const auto w=Width(group.block.bytes[0],8);
                const bool sync=child.id==0xa0?group.sync:(group.block.bytes[w+2]&128)!=0;
                if(k==1 && audioValidate){
                    if(child.id==0xa0)
                        for(const auto& f:body.Children())
                            Check(f.id==0xa1 || f.id==0x75a2 || f.id==0x9b || f.id==0xbf,"Unsupported audio BlockGroup");
                    Check(!(group.block.bytes[w+2]&0x7f) && stamp<=3600000,"Invalid audio block clock/flags");
                    audioValidate({group.block.bytes+w+3,group.block.size-w-3,group.block.base+w+3},
                        AddTime(int64_t(stamp),int16_t(uint16_t(group.block.bytes[w])<<8|group.block.bytes[w+1])),group.padding);
                }
                if(group.codecState.bytes){
                    Check(codecStates.size()<8192,"Too many Matroska codec states");
                    for(size_t pos=0;pos<body.size;){
                        webm::Element field;
                        Check(Header(body.bytes+pos,body.size-pos,field),"Invalid Matroska CodecState framing");
                        if(field.id==0xa4)codecStates.emplace(body.base+pos-segmentData,tracks[k].id);
                        pos+=size_t(field.end);
                    }
                    if(!k && MatroskaCodecState(videoConfig,group.codecState,true,sync))
                        videoParameters=videoConfig.matroskaVideo.LengthPrefixedParameters();
                }
                if(!k && sync && !videoParameters.empty()){
                    auto pieces=WithParameters(child,body,group.block);
                    for(auto& span:pieces){
                        sizes[k]+=span.length;
                        selected[k].push_back(std::move(span));
                    }
                }else{
                    selected[k].push_back({0,child.end,e.data+at,{}});
                    sizes[k]+=child.end;
                }
            }else Check(child.id==0xa7 || child.id==0xab || child.id==0xec || child.id==0xbf,"Unsupported/encrypted Cluster field");
            at+=size_t(child.end);
        }
        Check(!clock.empty() && (!selected[0].empty() || !selected[1].empty()),"Cluster lacks timestamp/media blocks");
        // Both projected indexes parse this cluster before publication. Use
        // the bytes already read and verified above. The decoder still reads
        // through the integrity-checked source after the index is committed.
        const Read indexRead=[&](uint64_t at,void* out,size_t count) {
            if(reuseVerifiedCluster && at>=e.data && RangeReady(at-e.data,count,raw.size())){
                std::memcpy(out,raw.data()+size_t(at-e.data),count);
                return true;
            }
            return read(at,out,count);
        };
        for(unsigned k=0;k<2;++k){
            if(selected[k].empty())continue;
            Check(clock.size()+sizes[k]<=MaxCluster,"Projected Cluster exceeds 16 MiB");
            auto& view=tracks[k];
            auto header=Header(0x1f43b675,clock.size()+sizes[k]);Join(header,clock);Memory(view,std::move(header));
            for(auto& span:selected[k]){
                Check(span.length<=uint64_t(INT64_MAX)-view.bytes,"Virtual EBML overflow");
                span.offset=view.bytes;view.bytes+=span.length;view.spans.push_back(std::move(span));
            }
            view.index.Update([&](uint64_t at,void* out,size_t n){return ReadAt(indexRead,k,at,out,n);},
                view.bytes,int(k),false,0,explicitVideoDuration,matroskaProfile);
        }
    }
    bool SealCluster(const Read& read,webm::Element& cluster,uint64_t prefix,bool complete){
        if(!unknownScan)unknownScan=cluster.data;
        const uint64_t limit=(std::min)(prefix,segmentEnd);
        while(unknownScan<limit){
            webm::Element child;
            if(!webm::Header(read,unknownScan,limit,child))break;
            if(child.id==0x1f43b675 || child.id==0x1c53bb6b || child.id==0x1254c367 || child.id==0x114d9b74 || child.id==0x1941a469)break;
            Check(!child.unknown && child.end<=segmentEnd && child.end-cluster.data<=MaxCluster,"Invalid child of unknown-sized Matroska Cluster");
            if(child.end>limit)return false;
            Check(++unknownChildren<=65536,"Too many Matroska Cluster children");
            unknownScan=child.end;
        }
        if(unknownScan==limit && limit!=segmentEnd && !complete)return false;
        if(unknownScan<limit){
            webm::Element boundary;
            if(!webm::Header(read,unknownScan,limit,boundary))return false;
        }
        cluster.end=unknownScan;cluster.size=cluster.end-cluster.data;cluster.unknown=false;
        unknownScan=0;unknownChildren=0;return true;
    }
public:
    void ReuseVerifiedClustersForIndex(){reuseVerifiedCluster=true;}
    void ConfigureMatroska(bool videoOnly,uint64_t length){
        Check(!started || (matroskaProfile && singleVideo==videoOnly),"Matroska track layout changed");
        matroskaProfile=true;singleVideo=videoOnly;matroskaLength=length;
    }
    bool Initialized() const{return initialized;}
    uint64_t Position() const{return position;}
    size_t Fragments() const{return clusters;}
    bool ReadAt(const Read& read,unsigned k,uint64_t at,void* out,size_t count) const {
        Check(k<2 && (out || !count),"Invalid WebM virtual read");const auto& view=tracks[k];if(!RangeReady(at,count,view.bytes))return false;if(!count)return true;
        auto* bytes=static_cast<uint8_t*>(out);size_t copied=0;auto i=std::upper_bound(view.spans.begin(),view.spans.end(),at,[](uint64_t p,const Span& s){return p<s.offset;});if(i!=view.spans.begin())--i;
        for(;copied<count && i!=view.spans.end();++i){if(at>=i->offset+i->length)continue;Check(at>=i->offset,"WebM virtual layout gap");const auto n=size_t((std::min)(uint64_t(count-copied),i->length-(at-i->offset)));if(i->memory)std::memcpy(bytes+copied,i->memory->data()+size_t(at-i->offset),n);else if(!read(i->physical+at-i->offset,bytes+copied,n))return false;at+=n;copied+=n;}return copied==count;
    }
    void Update(const Read& read,uint64_t prefix,bool complete,const Validate& validate,const AudioValidate& audioValidate={}) {
        Check(prefix>=scanned && prefix-scanned<=MaxAppend && prefix<=uint64_t(INT64_MAX),"Shared WebM prefix regressed or append exceeds 16 MiB");scanned=prefix;
        if(!started) {
            webm::Element h;if(!webm::Header(read,0,prefix,h)){Check(!complete,"Truncated final EBML header");return;}Check(h.id==0x1a45dfa3 && !h.unknown && h.size<=4096,"Expected bounded EBML header");if(h.end>prefix){Check(!complete,"Truncated final EBML body");return;}
            const auto body=webm::Body(read,h,prefix,4096);auto head=Element(h.id,{body.data(),body.size(),h.data});webm::Element s;if(!webm::Header(read,h.end,prefix,s)){Check(!complete,"Truncated final Segment header");return;}Check(s.id==0x18538067,"Expected a single WebM Segment");
            ebml=std::move(head);segmentEnd=s.end;segmentData=position=s.data;started=true;
            if(matroskaProfile)Check(segmentData<matroskaLength && (s.unknown || s.end==matroskaLength),"Matroska Segment disagrees with source length");
        }
        while(position<prefix) {
            webm::Element e;if(!webm::Header(read,position,prefix,e))break;
            if(e.unknown && matroskaProfile && e.id==0x1f43b675){if(!SealCluster(read,e,prefix,complete))break;}
            Check(!e.unknown && e.end<=segmentEnd,"Unknown-size/oversized Segment child");
            Check(e.size<=(e.id==0x1f43b675?MaxCluster:MaxInit),"Shared WebM element exceeds bound");if(e.end>prefix)break;Check(++elements<=32768,"Too many WebM top-level elements");
            if(e.id==0x1f43b675){Check(initialized,"Cluster before Info/Tracks");Cluster(read,e,prefix,audioValidate);}
            else if(e.id==0x1549a966 || e.id==0x1654ae6b) {
                Check(!initialized && e.end<=MaxInit,"Repeated/oversized WebM initialization");const auto bytes=webm::Body(read,e,prefix,MaxInit);const webm::Data data{bytes.data(),bytes.size(),e.data};if(e.id==0x1549a966)Info(data);else Tracks(data);if(hasInfo && hasTracks)Initialize(validate);
            }else if(matroskaProfile && e.id==0x1c53bb6b){
                const auto bytes=webm::Body(read,e,prefix,MaxInit);Cues({bytes.data(),bytes.size(),e.data});
            }else if(matroskaProfile && e.id==0x1941a469){
                const auto bytes=webm::Body(read,e,prefix,MaxInit);Attachments({bytes.data(),bytes.size(),e.data});
            }else Check(e.id==0x114d9b74 || e.id==0x1c53bb6b || e.id==0x1254c367 || e.id==0xec || e.id==0xbf,"Unsupported shared WebM top-level element");
            position=e.end;
        }
        if(complete){
            Check(initialized && clusters && position==prefix && (segmentEnd==UINT64_MAX || segmentEnd==prefix),"Truncated/incomplete final shared EBML");
            if(matroskaProfile)FinishCues();
        }
    }
};
}} // namespace harvester::muxwebm
