// Bounded, single-track WebM index for explicitly validated schema-2 sources.
// GPL-3.0-or-later. Decoder bytes remain in the pinned ResourceSource.
#pragma once
#include "HarvesterState.h"
#include "HarvesterAV1.h"
#include "HarvesterVorbis.h"
#include "HarvesterMatroskaCodecs.h"
#include <array>
#include <functional>
#include <cstring>
#include <set>

namespace harvester {
struct WebMWaiting:std::runtime_error {WebMWaiting():std::runtime_error("Wait for complete WebM initialization") {}};
using WebMRead=std::function<bool(uint64_t,void*,size_t)>;
namespace webm {
inline void Check(bool ok,const char* why) {if(!ok)throw std::runtime_error(why);}
struct Element {uint32_t id=0;uint64_t start=0,data=0,end=0,size=0;bool unknown=false;};
inline unsigned Width(uint8_t first,unsigned maximum) {
    for(unsigned n=1;n<=maximum;++n)if(first&(0x80u>>(n-1)))return n;
    throw std::runtime_error("Invalid EBML variable integer");
}
inline bool Header(const uint8_t* bytes,size_t size,Element& e) {
    if(!size)return false;const auto ids=Width(bytes[0],4);
    if(size<=ids)return false;const auto sizes=Width(bytes[ids],8);
    if(size<ids+sizes)return false;
    e.id=0;for(unsigned i=0;i<ids;++i)e.id=(e.id<<8)|bytes[i];
    e.size=bytes[ids]&((0x80u>>(sizes-1))-1);
    for(unsigned i=1;i<sizes;++i)e.size=(e.size<<8)|bytes[ids+i];
    e.unknown=e.size==((uint64_t(1)<<(7*sizes))-1);e.data=ids+sizes;
    Check(e.unknown || e.size<=uint64_t(INT64_MAX)-e.data,"EBML element size overflow");
    e.end=e.unknown?UINT64_MAX:e.data+e.size;return true;
}
inline bool Header(const WebMRead& read,uint64_t at,uint64_t prefix,Element& e) {
    if(at>=prefix)return false;uint8_t bytes[12]{};const auto size=size_t((std::min)(prefix-at,uint64_t(12)));
    Check(read(at,bytes,size),"WebM header I/O failed");if(!Header(bytes,size,e))return false;
    Check(e.unknown || e.end<=uint64_t(INT64_MAX)-at,"EBML offset overflow");
    e.start=at;e.data+=at;if(!e.unknown)e.end+=at;return true;
}
struct Data {
    const uint8_t* bytes=nullptr;size_t size=0;uint64_t base=0;
    uint64_t Number() const {Check(size>0 && size<=8,"Invalid EBML integer width");uint64_t n=0;for(size_t i=0;i<size;++i)n=(n<<8)|bytes[i];return n;}
    int64_t Signed() const {auto n=Number();if(size<8 && (bytes[0]&128))n|=UINT64_MAX<<(size*8);return int64_t(n);}
    double Float() const {
        Check(size==4 || size==8,"Invalid EBML float width");const auto n=Number();
        if(size==4){const uint32_t bits32=static_cast<uint32_t>(n);float f=0.0f;std::memcpy(&f,&bits32,4);return f;}
        double d=0.0;std::memcpy(&d,&n,8);return d;
    }
    std::string Text() const {return std::string(reinterpret_cast<const char*>(bytes),size);}
    struct Item;
    std::vector<Item> Children(size_t limit=128) const;
    Data One(uint32_t id,bool optional=false) const;
};
struct Data::Item {uint32_t id;Data body;};
inline std::vector<Data::Item> Data::Children(size_t limit) const {
    std::vector<Item> items;
    for(size_t at=0;at<size;) {
        Element e;Check(Header(bytes+at,size-at,e) && !e.unknown && e.end<=size-at,"Truncated/unknown-size nested EBML element");
        Check(items.size()<limit,"Too many EBML elements");items.push_back({e.id,{bytes+at+size_t(e.data),size_t(e.size),base+at+e.data}});at+=size_t(e.end);
    }
    return items;
}
inline Data Data::One(uint32_t id,bool optional) const {
    Data found;unsigned count=0;for(const auto& e:Children())if(e.id==id){found=e.body;++count;}
    Check(count<=1 && (count || optional),"Missing/duplicate EBML field");return found;
}
inline std::vector<uint8_t> Body(const WebMRead& read,const Element& e,uint64_t prefix,uint64_t limit) {
    Check(!e.unknown && e.size<=limit,"Oversized/unknown-size WebM metadata or cluster");
    if(e.end>prefix)throw WebMWaiting();std::vector<uint8_t> bytes(size_t(e.size));
    Check(bytes.empty() || read(e.data,bytes.data(),bytes.size()),"WebM body I/O failed");return bytes;
}
inline uint64_t OptionalNumber(Data parent,uint32_t id,uint64_t fallback) {const auto d=parent.One(id,true);return d.bytes?d.Number():fallback;}

// Return payload spans in coded order. The lace header never becomes a sample.
inline std::vector<Data> MatroskaLace(Data block,size_t at,unsigned mode) {
    Check(at<block.size,"Missing Matroska lace count");
    const unsigned count=1u+block.bytes[at++];
    Check(count>=2,"Lacing requires two or more frames");
    std::vector<size_t> lengths(count);
    if(mode==2){
        const auto bytes=block.size-at;
        Check(bytes>=count && bytes%count==0,"Invalid fixed Matroska lace");
        std::fill(lengths.begin(),lengths.end(),bytes/count);
    }else{
        size_t total=0;
        int64_t previous=0;
        for(unsigned i=0;i+1<count;++i){
            int64_t length=0;
            if(mode==1){
                uint8_t part;
                do{
                    Check(at<block.size,"Truncated Xiph lace size");
                    part=block.bytes[at++];length+=part;
                }while(part==255);
            }else{
                Check(at<block.size,"Truncated EBML lace size");
                const auto width=Width(block.bytes[at],8);
                Check(width<=block.size-at,"Truncated EBML lace VINT");
                uint64_t value=block.bytes[at++]&((0x80u>>(width-1))-1);
                for(unsigned j=1;j<width;++j)value=(value<<8)|block.bytes[at++];
                length=int64_t(value);
                if(i)length=previous+length-int64_t((uint64_t(1)<<(width*7-1))-1);
            }
            Check(total<block.size-at && length>0 && uint64_t(length)<block.size-at-total,
                  "Matroska lace exceeds block payload");
            lengths[i]=size_t(length);total+=lengths[i];previous=length;
        }
        lengths.back()=block.size-at-total;
    }
    std::vector<Data> packets;
    packets.reserve(count);
    for(const auto length:lengths){
        packets.push_back({block.bytes+at,length,block.base+at});
        at+=length;
    }
    return packets;
}

struct BlockGroup {
    Data block,codecState;
    uint64_t duration=0;
    int64_t padding=0;
    bool sync=true;
};
inline BlockGroup ReadBlockGroup(Data data,bool matroska) {
    BlockGroup result;
    result.block=data.One(0xa1);
    unsigned references=0;
    std::set<uint32_t> fields;
    for(const auto& field:data.Children()){
        if(field.id==0xfb){
            Check(++references<=2,"Too many block references");
            field.body.Signed();result.sync=false;
        }else if(field.id!=0xa1 && field.id!=0xec && field.id!=0xbf){
            Check(fields.insert(field.id).second,"Duplicate BlockGroup field");
            if(field.id==0x9b){
                result.duration=field.body.Number();Check(result.duration>0,"Zero BlockDuration");
            }else if(field.id==0x75a2)result.padding=field.body.Signed();
            else if(matroska && field.id==0xa4)result.codecState=field.body;
            else Check(false,"Unsupported EBML BlockGroup field");
        }
    }
    return result;
}
} // namespace webm
struct WebMInfo {
    uint64_t headerEnd=0,segmentEnd=UINT64_MAX,track=0,scale=1000000,frameDuration=0,delay=0;
    bool explicitVideoDuration=false,lacing=true;
    unsigned channels=0,width=0,height=0,opusPreSkip=0;VorbisInfo vorbis;int vp9Profile=-1,vp9Depth=-1;
    std::string codec;
    std::vector<uint8_t> av1Sequence;
    std::vector<uint8_t> codecPrivate;
    matroska::VideoConfig matroskaVideo;
    matroska::AudioConfig matroskaAudio;
};
inline bool MatroskaCodecState(WebMInfo& info,webm::Data next,bool video,bool sync) {
    using namespace webm;
    Check(next.size>0 && next.size<=65536 && !info.codecPrivate.empty(),"Invalid Matroska CodecState size or missing CodecPrivate");
    if(next.size==info.codecPrivate.size() && std::equal(info.codecPrivate.begin(),info.codecPrivate.end(),next.bytes))
        return false;
    Check(video && sync,"Changed Matroska CodecState requires a video random-access block");
    matroska::VideoConfig config;
    const bool hevc=info.codec=="hevc";
    if(hevc)HEVCConfiguration(next.bytes,next.size,false,Check,&config.parameters);
    else config.ParseAvc(next.bytes,next.size);
    // The existing DirectShow media type and libmpv decoder stay valid across
    // PPS changes. Sequence or layer changes need a decoder reconfiguration.
    const auto sequence=[hevc](const auto& sets){
        HevcParameterSets result;
        for(const auto& nal:sets)if(hevc?((nal[0]>>1)&63)!=34:(nal[0]&31)!=8)result.push_back(nal);
        return result;
    };
    Check(sequence(config.parameters)==sequence(info.matroskaVideo.parameters),"Matroska CodecState changes the video sequence");
    info.matroskaVideo=std::move(config);
    info.codecPrivate.assign(next.bytes,next.bytes+next.size);
    return true;
}
inline void MatroskaAudioInitialization(WebMInfo& info,webm::Data entry,const std::string& id){
    using namespace webm;
    const auto audio=entry.One(0xe1),extra=entry.One(0x63a2,true);
    const auto rate=audio.One(0xb5).Float();
    const auto channels=OptionalNumber(audio,0x9f,1);
    auto& cfg=info.matroskaAudio;
    Check(channels>=1 && channels<=2 && !OptionalNumber(entry,0x56bb,0),"Unsupported Matroska audio layout or preroll");
    cfg.channels=unsigned(channels);info.channels=cfg.channels;
    if(id=="A_AAC"){
        Check(extra.size<=64,"Oversized Matroska AAC initialization");
        const auto aac=aacconfig::Parse(extra.bytes,extra.size);
        const auto output=audio.One(0x78b5,true);
        Check((rate==aac.coreRate || rate==aac.rate) && (!output.bytes || output.Float()==aac.rate)
            && (channels==aac.coreChannels || channels==aac.channels),"Matroska AAC header disagrees with AudioSpecificConfig");
        info.codec=aac.codec;cfg.rate=aac.rate;cfg.bits=aac.frame;
    }else{
        Check(rate==44100 || rate==48000,"Unsupported Matroska audio frequency");
        cfg.rate=unsigned(rate);
        if(id=="A_FLAC"){
            Check(extra.size>=42 && !std::memcmp(extra.bytes,"fLaC",4) && (extra.bytes[4]&127)==0
                && extra.bytes[5]==0 && extra.bytes[6]==0 && extra.bytes[7]==34,"Invalid Matroska FLAC STREAMINFO");
            const auto* data=extra.bytes+8;
            cfg.block=matroska::U16(data+2);
            cfg.depth=1+((unsigned(data[12]&1)<<4)|(data[13]>>4));
            const auto flacRate=unsigned(data[10])<<12|unsigned(data[11])<<4|unsigned(data[12]>>4);
            Check(cfg.block && (cfg.depth==16 || cfg.depth==24) && flacRate==cfg.rate &&
                  cfg.channels==1u+((data[12]>>1)&7),"Matroska FLAC configuration mismatch");
            info.codec="flac";
        }else{
            Check(!extra.bytes,"Unexpected Matroska audio CodecPrivate");
            if(id=="A_MPEG/L3")info.codec="mp3";
            else if(id=="A_AC3")info.codec="ac3";
            else if(id=="A_EAC3")info.codec="eac3";
            else{
                Check(id=="A_PCM/INT/LIT" && OptionalNumber(audio,0x6264,0)==16 && !info.delay,
                      "Unsupported Matroska PCM depth or delay");
                info.codec="pcm-s16le";
            }
        }
    }
    Check(info.delay<=100000000,"Oversized Matroska audio delay");
}
inline WebMInfo WebMInitialization(const WebMRead& read,uint64_t prefix,int kind,bool headerOnly=false,bool explicitVideoDuration=false,bool matroskaProfile=false) {
    using namespace webm;WebMInfo result;result.explicitVideoDuration=!kind && explicitVideoDuration;Element e;
    if(!Header(read,0,prefix,e))throw WebMWaiting();Check(e.id==0x1a45dfa3,"Expected EBML header");
    auto bytes=Body(read,e,prefix,4096);Data header{bytes.data(),bytes.size(),e.data};
    Check(header.One(0x4282).Text()==(matroskaProfile?"matroska":"webm"),"Unexpected EBML DocType");
    Check(OptionalNumber(header,0x4286,1)==1 && OptionalNumber(header,0x42f7,1)==1
          && OptionalNumber(header,0x42f2,4)>=1 && OptionalNumber(header,0x42f2,4)<=4
          && OptionalNumber(header,0x42f3,8)>=1 && OptionalNumber(header,0x42f3,8)<=8
          && OptionalNumber(header,0x4285,1)>=1 && OptionalNumber(header,0x4285,1)<=4,"Unsupported EBML/WebM reader version");
    const auto next=e.end;if(!Header(read,next,prefix,e))throw WebMWaiting();Check(e.id==0x18538067,"Expected one WebM Segment");
    result.segmentEnd=e.end;uint64_t at=e.data;bool info=false,tracks=false;
    while(at<1048576) {
        if(headerOnly && at==prefix && info && tracks){result.headerEnd=at;return result;}
        if(!Header(read,at,prefix,e))throw WebMWaiting();
        Check(e.end<=result.segmentEnd,"WebM element exceeds Segment");
        if(e.id==0x1f43b675){Check(info && tracks,"WebM Info/Tracks must precede clusters");result.headerEnd=at;return result;}
        bytes=Body(read,e,prefix,1048576);Data data{bytes.data(),bytes.size(),e.data};
        if(e.id==0x1549a966) {
            Check(!info,"Repeated WebM Info");info=true;result.scale=OptionalNumber(data,0x2ad7b1,1000000);
            Check(result.scale>0 && result.scale<=1000000000 && result.scale%100==0,"Unsupported WebM timestamp scale");
        }else if(e.id==0x1654ae6b) {
            Check(!headerOnly || info,"Segmented WebM requires Info before Tracks");
            Check(!tracks,"Repeated WebM Tracks");tracks=true;const auto entry=data.One(0xae);
            result.track=entry.One(0xd7).Number();Check(result.track>0 && result.track<=UINT32_MAX,"Invalid WebM track number");
            Check(entry.One(0x83).Number()==uint64_t(kind?2:1),"Wrong WebM track kind");
            Check(!entry.One(0x6d80,true).bytes,"Compressed/encrypted WebM tracks are unsupported");
            auto factor=entry.One(0x23314f,true);Check(!factor.bytes || factor.Float()==1.0,"Unsupported WebM track timestamp scale");
            if(matroskaProfile){
                const auto lacing=OptionalNumber(entry,0x9c,1);
                Check(lacing<=1,"Invalid Matroska FlagLacing");result.lacing=lacing!=0;
                const auto config=entry.One(0x63a2,true);
                if(config.bytes)result.codecPrivate.assign(config.bytes,config.bytes+config.size);
            }
            const auto id=entry.One(0x86).Text();
            result.delay=OptionalNumber(entry,0x56aa,0);result.frameDuration=OptionalNumber(entry,0x23e383,0);
            if(!kind) {
                const bool avc=id==matroska::CodecId("h264"),hevc=id==matroska::CodecId("hevc");
                Check((matroskaProfile?(avc || hevc):(id=="V_VP8" || id=="V_VP9" || id=="V_AV1")) && result.delay==0,"Unsupported EBML video CodecID or delay");
                result.codec=avc?"h264":hevc?"hevc":id=="V_AV1"?"av1":id=="V_VP8"?"vp8":"vp9";
                if(result.codec=="vp9" && result.frameDuration==0)result.explicitVideoDuration=true;
                const auto video=entry.One(0xe0);const auto width=video.One(0xb0).Number(),height=video.One(0xba).Number();
                Check(width>0 && width<=16384 && height>0 && height<=16384,"Invalid WebM dimensions");result.width=unsigned(width);result.height=unsigned(height);
                // Preserve nanosecond DefaultDuration (e.g. 30000/1001 fps).
                // Each sample end is independently rounded down to 100 ns;
                // block timestamps remain authoritative, so drift cannot add.
                Check((result.explicitVideoDuration && result.frameDuration==0) || (result.frameDuration>=100 && result.frameDuration<=1000000000),"WebM video requires a bounded DefaultDuration");
                const auto config=entry.One(0x63a2,true);std::set<uint8_t> features;
                if(avc)result.matroskaVideo.ParseAvc(config.bytes,config.size);
                else if(hevc)HEVCConfiguration(config.bytes,config.size,false,Check,&result.matroskaVideo.parameters);
                else if(result.codec=="av1")result.av1Sequence=AV1Configuration(config.bytes,config.size,Check);
                else if(result.codec=="vp8")Check(!config.bytes,"VP8 CodecPrivate is unsupported");
                else for(size_t i=0;i<config.size;) {
                    Check(config.size-i>=3 && config.bytes[i+1]==1 && features.insert(config.bytes[i]).second,"Invalid VP9 CodecPrivate feature framing");
                    const auto field=config.bytes[i],value=config.bytes[i+2];
                    Check(field>=1 && field<=4,"Unsupported VP9 CodecPrivate feature");
                    if(field==1){Check(value==0 || value==2,"Unsupported VP9 profile");result.vp9Profile=value;}
                    if(field==3){Check(value==8 || value==10,"Unsupported VP9 depth");result.vp9Depth=value;}
                    if(field==4)Check(value<=1,"Only VP9 4:2:0 is enabled");i+=3;
                }
            }else {
                if(matroskaProfile && id!="A_OPUS" && id!="A_VORBIS"){MatroskaAudioInitialization(result,entry,id);at=e.end;continue;}
                Check(id=="A_OPUS" || id=="A_VORBIS","Only Opus/Vorbis audio is enabled in this WebM profile");result.codec=id=="A_OPUS"?"opus":"vorbis";
                if(result.codec=="vorbis"){
                    const auto config=entry.One(0x63a2);result.vorbis=VorbisConfiguration(config.bytes,config.size);result.channels=result.vorbis.channels;
                    const auto audio=entry.One(0xe1);Check(OptionalNumber(audio,0x9f,1)==result.channels && audio.One(0xb5).Float()==result.vorbis.rate,"Vorbis channels/rate mismatch");
                    // Preserve a muxer's initial sample discard, bounded by the
                    // largest half-window and aligned to floor/ceil nanoseconds
                    // of a whole-sample count. Decoder headers keep this value.
                    const auto maxDelay=(uint64_t(result.vorbis.blocks[1])*1000000000+2*result.vorbis.rate-1)/(2*result.vorbis.rate);
                    Check(result.delay<=maxDelay && OptionalNumber(entry,0x56bb,0)==0,"Vorbis delay/preroll exceeds the bounded profile");
                    const auto delaySamples=(result.delay*result.vorbis.rate+500000000)/1000000000;
                    const auto lower=delaySamples*1000000000/result.vorbis.rate,upper=(delaySamples*1000000000+result.vorbis.rate-1)/result.vorbis.rate;
                    Check(result.delay==lower || result.delay==upper,"Vorbis CodecDelay must describe whole samples");
                }else {
                const auto config=entry.One(0x63a2);
                Check(config.size==19 && !std::memcmp(config.bytes,"OpusHead",8) && config.bytes[8]==1 && config.bytes[18]==0,"Invalid/unsupported OpusHead");
                result.channels=config.bytes[9];Check(result.channels==1 || result.channels==2,"Only Opus mono/stereo is enabled");
                const auto skip=uint64_t(config.bytes[10])|(uint64_t(config.bytes[11])<<8);
                const auto delay=skip*1000000000;
                Check(result.delay==delay/48000 || result.delay==(delay+47999)/48000,"Opus CodecDelay/pre-skip mismatch");
                result.opusPreSkip=unsigned(skip);
                Check(OptionalNumber(entry,0x56bb,0)==80000000,"Opus requires the 80 ms seek preroll profile");
                const auto audio=entry.One(0xe1);Check(OptionalNumber(audio,0x9f,1)==result.channels && audio.One(0xb5).Float()==48000.0,"Opus channels/rate mismatch");
                }
            }
        }else Check(e.id==0x114d9b74 || e.id==0x1254c367 || e.id==0xec || e.id==0xbf,"Unsupported WebM initialization element");
        at=e.end;
    }
    throw std::runtime_error("WebM initialization exceeds 1 MiB");
}
class WebMIndex {
    WebMInfo info;uint64_t position=0,scannedPrefix=0;bool initialized=false;int kind=0;int64_t origin=0;
    std::vector<Sample> samples;
    bool matroskaProfile=false;
    struct OpusPacket {uint64_t rawStart,rawEnd;};
    std::vector<OpusPacket> opusPackets;
    uint64_t opusRawEnd=0;
    bool opusPadded=false;
    int64_t maximumVideoPts=0;
    void InitialAv1(webm::Data packet,bool sync) const {
        using namespace webm;Check(sync,"Expected an initial AV1 keyframe");
        bool sequence=false,frame=false;unsigned units=0;
        for(size_t at=0;at<packet.size;) {
            Check(++units<=128,"Too many initial AV1 packet OBUs");
            const auto header=packet.bytes[at++];const unsigned type=(header>>3)&15;
            Check(!(header&0x81),"Invalid initial AV1 OBU header");
            Check(type==1 || type==2 || type==5 || type==6 || type==15,"Unsupported initial AV1 OBU type");
            if(header&4)Check(at<packet.size && packet.bytes[at++]==0,"Unsupported initial AV1 OBU layer");
            uint64_t length=packet.size-at;
            if(header&2) {
                length=0;bool ended=false;
                for(unsigned i=0;i<8;++i) {
                    Check(at<packet.size,"Truncated initial AV1 OBU size");const auto part=packet.bytes[at++];
                    length|=uint64_t(part&127)<<(7*i);if(!(part&128)){ended=true;break;}
                }
                Check(ended,"Invalid initial AV1 OBU size");
            }
            Check(length<=packet.size-at,"Initial AV1 OBU exceeds packet");
            if(type==1) {
                Check(!sequence && !frame && length==info.av1Sequence.size()
                    && !std::memcmp(packet.bytes+at,info.av1Sequence.data(),size_t(length)),"AV1 packet/configuration sequence mismatch");sequence=true;
            }else if(type==6) {
                Check(sequence && !frame && length>0,"Initial AV1 frame lacks sequence or payload");
                const bool reduced=(info.av1Sequence[0]&8)!=0;
                Check(reduced || !(packet.bytes[at]&0xe0),"Initial AV1 frame is not a keyframe");frame=true;
            }else if(type==2)Check(length==0 && !sequence && !frame,"Invalid initial AV1 temporal delimiter");
            at+=size_t(length);
        }
        Check(sequence && frame,"Initial AV1 packet requires sequence and frame OBUs");
    }
    static int64_t OpusDuration(webm::Data packet) {
        using namespace webm;Check(packet.size>0,"Empty Opus packet");const auto toc=packet.bytes[0];const unsigned config=toc>>3;
        const int64_t durations[]={10000000,20000000,40000000,60000000};
        const auto frame=config>=16?int64_t(2500000)<<(config&3):config>=12?int64_t(10000000)<<(config&1):durations[config&3];
        unsigned count=(toc&3)==0?1:(toc&3)==3?0:2;
        if(!count){Check(packet.size>=2,"Truncated Opus frame count");count=packet.bytes[1]&63;}
        Check(count>0 && count<=48 && frame*count<=120000000,"Invalid Opus packet duration");return frame*count;
    }
    int64_t PacketDuration(webm::Data packet) {
        if(!kind)return int64_t(info.frameDuration);
        if(info.codec=="vorbis")return info.vorbis.Duration(packet.bytes,packet.size);
        if(info.codec=="opus")return OpusDuration(packet);
        return int64_t(info.matroskaAudio.Frames(info.codec,packet.bytes,packet.size))*1000000000/info.matroskaAudio.rate;
    }
    void AddPacket(webm::Data packet,int64_t start,int64_t length,bool sync,std::vector<Sample>& append) {
        using namespace webm;
        if(!kind && matroskaProfile)info.matroskaVideo.Packet(info.codec,packet.bytes,packet.size,sync,samples.empty() && append.empty());
        else if(!kind && samples.empty() && append.empty() && info.codec=="av1")InitialAv1(packet,sync);
        else if(!kind && samples.empty() && append.empty() && info.codec=="vp8"){
            Check(sync && packet.size>=10 && !(packet.bytes[0]&1) && ((packet.bytes[0]>>1)&7)<=3 && (packet.bytes[0]&16)
                && packet.bytes[3]==0x9d && packet.bytes[4]==1 && packet.bytes[5]==0x2a,"Expected an initial displayed VP8 keyframe");
            const auto partition=(uint32_t(packet.bytes[0])|(uint32_t(packet.bytes[1])<<8)|(uint32_t(packet.bytes[2])<<16))>>5;
            Check(partition>0 && partition<=packet.size-10,"Invalid VP8 first partition size");
            Check((unsigned(packet.bytes[6])|(unsigned(packet.bytes[7]&63)<<8))==info.width
                && (unsigned(packet.bytes[8])|(unsigned(packet.bytes[9]&63)<<8))==info.height
                && !(packet.bytes[7]&192) && !(packet.bytes[9]&192),"VP8 dimensions/scaling mismatch");
        }else if(!kind && samples.empty() && append.empty()) {
            Check(sync && packet.size>=5 && (packet.bytes[0]>>6)==2 && !(packet.bytes[0]&12)
                && packet.bytes[1]==0x49 && packet.bytes[2]==0x83 && packet.bytes[3]==0x42,"Expected an initial VP9 keyframe");
            const int profile=((packet.bytes[0]>>5)&1)|(((packet.bytes[0]>>4)&1)<<1);
            Check(profile==0 || (profile==2 && !(packet.bytes[4]&128)),"Only VP9 Profile 0/8-bit or 2/10-bit is enabled");
            const int depth=profile==2?10:8;
            Check((info.vp9Profile<0 || info.vp9Profile==profile) && (info.vp9Depth<0 || info.vp9Depth==depth),"VP9 header/CodecPrivate mismatch");
        }
        Sample sample;sample.offset=packet.base;sample.size=packet.size;sample.start=sample.decode=start;
        sample.end=AddTime(start,length/100);sample.sync=kind || sync;
        const auto previous=!append.empty()?append.back().decode:!samples.empty()?samples.back().decode:INT64_MIN;
        if(matroskaProfile && !kind){
            Check(start>=0 && start>=maximumVideoPts-2000000 && (!sync || start>=maximumVideoPts),"Matroska video timestamps exceed bounded reorder");
            maximumVideoPts=(std::max)(maximumVideoPts,start);
            // Block order is decode order. Preserve its presentation timestamp
            // and use a monotonic lower bound for the readiness index.
            sample.decode=(std::max)(previous,start-2000000);
        }else Check(start>=previous,"WebM timestamps regressed");
        Check(samples.size()+append.size()<(matroskaProfile?250000u:2000000u),"Too many EBML packets");append.push_back(sample);
    }
    void Block(webm::Data data,uint64_t cluster,bool sync,uint64_t duration,int64_t padding,std::vector<Sample>& append) {
        using namespace webm;
        Check(data.size>=4,"Truncated WebM block");
        const auto width=Width(data.bytes[0],8);
        Check(data.size>width+3,"Empty/truncated WebM packet");
        uint64_t track=data.bytes[0]&((0x80u>>(width-1))-1);
        for(unsigned i=1;i<width;++i)track=(track<<8)|data.bytes[i];
        Check(track==info.track,"WebM block references another track");
        const auto relative=int16_t(uint16_t(data.bytes[width])<<8|data.bytes[width+1]);
        const auto flags=data.bytes[width+2];
        const auto mode=(flags>>1)&3u;
        Check(!(flags&0x70) && (!mode || (matroskaProfile && info.lacing && !(flags&8))),
              "Lacing/reserved EBML block flags are unsupported");
        const auto skip=width+3;
        const Data packet{data.bytes+skip,data.size-skip,data.base+skip};
        const auto laces=mode?MatroskaLace(data,skip,mode):std::vector<Data>();
        const auto* frames=mode?laces.data():&packet;
        const auto count=mode?laces.size():size_t(1);
        Check(cluster<=uint64_t(INT64_MAX),"WebM clock overflow");
        const auto ticks=AddTime(int64_t(cluster),relative);
        Check(ticks>=0 && uint64_t(ticks)<=uint64_t(INT64_MAX)/info.scale,"WebM timestamp overflow");
        const auto start=AddTime(AddTime(int64_t(uint64_t(ticks)*info.scale/100),-int64_t(info.delay/100)),-origin);
        if(!kind && info.explicitVideoDuration)Check(duration>0,"VFR requires explicit video BlockDuration");
        std::array<int64_t,256> lengths;
        int64_t total=0;
        for(size_t i=0;i<count;++i){
            const auto length=PacketDuration(frames[i]);
            if(mode && kind && info.frameDuration)
                Check(info.frameDuration<=1000000000 && std::abs(int64_t(info.frameDuration)-length)<=1,
                      "Laced DefaultDuration disagrees with audio samples");
            lengths[i]=length;total+=length;
        }
        if(duration){
            Check(duration<=uint64_t(INT64_MAX)/info.scale,"WebM duration overflow");
            const auto ns=duration*info.scale;
            Check(ns>0 && ns<=1000000000ULL*count,"Unsupported WebM block duration");
            if(kind){
                const auto rounded=[&](int64_t target){
                    const auto lower=uint64_t(target)/info.scale*info.scale;
                    return ns==uint64_t(target) ||
                           (info.codec=="vorbis" && info.scale>1000000 && std::abs(int64_t(ns)-target)<=int64_t(info.scale)) ||
                           (info.scale<=1000000 && (ns==lower || (uint64_t(target)%info.scale && ns==lower+info.scale)));
                };
                Check(padding>=0 && padding<=lengths[count-1] && (rounded(total) || (padding && rounded(total-padding))),
                      "Audio BlockDuration mismatch");
            }else if(mode){
                Check(std::abs(int64_t(ns)-total)<=int64_t(info.scale),"Laced video BlockDuration disagrees with DefaultDuration");
            }else lengths[0]=int64_t(ns);
        }
        Check(padding>=0 && padding<=lengths[count-1],"Unsupported EBML discard padding");
        if(kind && info.codec=="opus"){
            Check(!opusPadded,"Opus packet follows terminal DiscardPadding");
            const auto product=uint64_t(padding)*48000;
            const auto discard=(product+500000000)/1000000000;
            const auto ns=discard*1000000000;
            Check(uint64_t(padding)==ns/48000 || uint64_t(padding)==(ns+47999)/48000,
                  "Opus padding must describe whole samples");
            for(size_t i=0;i<count;++i){
                const auto raw=uint64_t(lengths[i])*48000/1000000000;
                const auto trim=i+1==count?discard:0;
                opusPackets.push_back({opusRawEnd,opusRawEnd+raw-trim});
                opusRawEnd+=raw;
            }
            opusPadded=padding!=0;
        }
        lengths[count-1]-=padding;
        int64_t elapsed=0;
        for(size_t i=0;i<count;++i){
            const auto position=AddTime(start,elapsed/100);
            // Carry sub-tick remainder across the lace instead of rounding
            // each frame's duration before advancing the next timestamp.
            const auto length=lengths[i]+elapsed%100;
            AddPacket(frames[i],position,length,sync,append);
            elapsed+=lengths[i];
        }
    }
    void Cluster(webm::Data data) {
        using namespace webm;const auto children=data.Children(65536);bool clock=false;uint64_t timestamp=0;std::vector<Sample> append;
        for(const auto& child:children) {
            if(child.id==0xe7){Check(!clock,"Repeated Cluster timestamp");clock=true;timestamp=child.body.Number();}
            else if(child.id==0xa3){Check(clock,"Block before Cluster timestamp");Check(child.body.size>0,"Empty SimpleBlock");const auto w=Width(child.body.bytes[0],8);Check(child.body.size>w+2,"Truncated SimpleBlock");Block(child.body,timestamp,(child.body.bytes[w+2]&128)!=0,0,0,append);}
            else if(child.id==0xa0) {
                Check(clock,"BlockGroup before Cluster timestamp");
                const auto group=ReadBlockGroup(child.body,matroskaProfile);
                if(group.codecState.bytes)MatroskaCodecState(info,group.codecState,!kind,group.sync);
                Block(group.block,timestamp,group.sync,group.duration,group.padding,append);
            }else Check(child.id==0xa7 || child.id==0xab || child.id==0xec || child.id==0xbf,"Unsupported/encrypted WebM Cluster field");
        }
        Check(clock && !append.empty(),"WebM Cluster lacks timestamp/packets");samples.insert(samples.end(),append.begin(),append.end());
    }
public:
    uint64_t Position() const {return position;}
    bool Initialized() const {return initialized;}
    const std::vector<Sample>& Samples() const {return samples;}
    bool OpusEndTrimObserved() const{return opusPadded;}
    bool OpusWindow(size_t packet,int64_t position,uint64_t& begin,uint64_t& end,uint64_t& first) const {
        if(info.codec!="opus" || matroskaProfile || packet>=opusPackets.size())return false;
        const auto lead=Time100ns(info.opusPreSkip,48000);
        const auto origin=AddTime(samples.front().start,lead);
        const auto seek=(std::max)(int64_t(0),AddTime(position,-origin));
        const auto target=uint64_t(seek/10000000)*48000+(uint64_t(seek%10000000)*48000+5000000)/10000000;
        first=opusPackets[packet].rawStart;
        end=opusPackets.back().rawEnd;
        begin=info.opusPreSkip+target;
        return true;
    }
    void Update(const WebMRead& read,uint64_t prefix,int trackKind,bool complete=false,int64_t timestampOffset=0,bool explicitVideoDuration=false,bool allowMatroska=false) {
        using namespace webm;Check(prefix>=scannedPrefix,"WebM prefix regressed");scannedPrefix=prefix;kind=trackKind;origin=timestampOffset;
        if(!initialized){try{info=WebMInitialization(read,prefix,kind,false,explicitVideoDuration,allowMatroska);}catch(const WebMWaiting&){if(complete)throw;return;}position=info.headerEnd;matroskaProfile=allowMatroska;initialized=true;}
        Check(matroskaProfile==allowMatroska,"EBML profile changed");
        while(position<prefix) {
            Element e;if(!Header(read,position,prefix,e))break;
            Check(e.end<=info.segmentEnd,"Element exceeds WebM Segment");
            Check(!e.unknown && e.size<=16777216,"Unsupported/oversized WebM cluster or metadata");
            if(e.end>prefix)break;
            if(e.id==0x1f43b675){auto bytes=Body(read,e,prefix,16777216);Cluster({bytes.data(),bytes.size(),e.data});}
            else Check(e.id==0x1c53bb6b || e.id==0x1254c367 || e.id==0xec || e.id==0xbf,"Repeated/unsupported WebM top-level element");
            position=e.end;
        }
        if(complete)Check(position==prefix && (info.segmentEnd==UINT64_MAX || info.segmentEnd==prefix),"Truncated/invalid final WebM Segment");
    }
};
} // namespace harvester
