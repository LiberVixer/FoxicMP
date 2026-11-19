// Explicit ordinary AAC M4A -> confirmed single audio view. GPL-3.0-or-later.
#pragma once
#include "HarvesterMP4IndexedMux.h"
#include "HarvesterAacWindow.h"
#include "HarvesterAACConfig.h"
namespace harvester { namespace m4a {
inline void Check(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
struct Waiting {};
inline BoxData Descriptor(BoxData bytes,unsigned tag){
    Check(bytes.size>=2 && bytes.data[0]==tag,"Invalid M4A ES descriptor");size_t at=1,n=0;bool end=false;
    for(unsigned i=0;i<4;++i){Check(at<bytes.size,"Truncated M4A ES length");const auto b=bytes.data[at++];n=(n<<7)|(b&127);if(!(b&128)){end=true;break;}}
    Check(end && n<=bytes.size-at,"Invalid M4A ES descriptor length");return bytes.Slice(at,n);
}
struct Info {
    unsigned rate=0,channels=0,frame=1024,skip=0;uint64_t total=0,packets=0;
    std::string codec;
    void Parse(BoxData movie){
        const auto track=movie.One("trak"),media=track.One("mdia"),mdhd=media.One("mdhd");
        const auto entry=media.One("minf").One("stbl").One("stsd").Slice(8,media.One("minf").One("stbl").One("stsd").size-8).One("mp4a");
        Check(entry.size>=28 && entry.U32(8)==0,"M4A requires a version-zero AAC sample entry");
        const auto extra=entry.Slice(28,entry.size-28);Check(!extra.One("sinf",true).data,"Encrypted M4A is not supported");
        const auto esds=extra.One("esds");Check(esds.U32(0)==0,"Invalid M4A ESDS version");
        const auto es=Descriptor(esds.Slice(4,esds.size-4),3);Check(es.size>=3 && es.data[2]==0,"External/dependent M4A descriptors forbidden");
        const auto dec=Descriptor(es.Slice(3,es.size-3),4);Check(dec.size>=13 && dec.data[0]==0x40 && (dec.data[1]>>2)==5,"Expected MPEG4 AAC");
        const auto asc=Descriptor(dec.Slice(13,dec.size-13),5);
        const auto config=aacconfig::Parse(asc.data,asc.size);
        rate=config.rate;channels=config.channels;frame=config.frame;codec=config.codec;
        const auto scale=mdhd.U32(mdhd.data[0]?20:12);Check(scale==rate,"M4A media clock must equal decoded sample rate");
        const uint64_t duration=mdhd.data[0]?mdhd.U64(24):mdhd.U32(16);uint64_t end=duration;
        const auto edits=track.One("edts",true);
        if(edits.data){const auto e=edits.One("elst");Check(e.U32(0)==0 && e.U32(4)==1 && e.size==20 && e.U32(16)==0x10000,"M4A requires one unit-rate edit");skip=e.U32(12);
            const auto mvhd=movie.One("mvhd");const auto movieScale=mvhd.U32(mvhd.data[0]?20:12);Check(movieScale && e.U32(8)>0,"Invalid M4A edit duration");
            end=(std::min)(duration,uint64_t(skip)+(uint64_t(e.U32(8))*rate+movieScale-1)/movieScale);
        }
        Check(skip<=16384 && end>skip && end-skip<=uint64_t(rate)*3600,"Invalid M4A presentation window");total=end-skip;
        const auto table=media.One("minf").One("stbl");Check(!table.One("ctts",true).data,"M4A audio composition offsets are not enabled");
        const auto times=table.One("stts");const auto runs=times.U32(4);packets=0;
        Check(times.U32(0)==0 && runs && times.size==8+size_t(runs)*8,"Invalid M4A packet clock");
        for(uint32_t i=0;i<runs;++i){const auto count=times.U32(8+i*8),duration=times.U32(12+i*8);Check(count && duration && duration<=frame && (duration==frame || (i+1==runs && count==1)),"M4A requires a consecutive decoded AAC packet clock");packets+=count;}
        const auto minimum=(uint64_t(skip)+total+frame-1)/frame;
        Check(packets>=minimum && packets<=minimum+4,"M4A packet count disagrees with presentation window");
    }
};
class Layout {
    indexedmux::Layout indexed{true};
public:
    Info info;indexedmux::View view;
    void Configure(uint64_t total,const std::vector<std::pair<uint64_t,uint64_t>>& ranges){indexed.SetLength(total);indexed.SetTailRanges(ranges);}
    bool Initialized()const{return indexed.Initialized();}
    uint64_t Frames()const{return view.index.Samples().size();}
    uint64_t Samples()const{if(!Initialized() || view.index.Samples().empty())return 0;const auto t=view.index.Samples().back().end;return t>0?(std::min)(info.total,(uint64_t(t)*info.rate+9999999)/10000000):0;}
    uint64_t DecoderBytes()const{return indexed.Total(1,false);}
    void Update(const FragmentIndex::Read& read,uint64_t prefix,bool complete){
        try{indexed.Update(read,prefix,complete,[&](unsigned k,BoxData movie){Check(k==1,"M4A must not create a video track");info.Parse(movie);});}
        catch(const mp4index::NeedRange&){if(complete)throw std::runtime_error("Complete M4A lacks confirmed index");throw Waiting{};}
        Check(!complete || indexed.Initialized(),"Complete M4A lacks initialization");
        if(!Initialized())throw Waiting{};
        view=indexed.tracks[1];
    }
    bool ReadAt(const FragmentIndex::Read& read,uint64_t at,void* out,size_t n)const{return indexed.ReadAt(read,1,at,out,n);}
    bool ReadDecoderAt(const FragmentIndex::Read& read,uint64_t at,void* out,size_t n)const{return indexed.ReadDecoderAt(read,1,at,out,n);}
};
}}
