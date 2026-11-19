// Bounded AAC AudioSpecificConfig shared by M4A and Matroska.
// GPL-3.0-or-later.
#pragma once
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <string>

namespace harvester { namespace aacconfig {
inline void Check(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
struct Bits {
    const uint8_t* bytes;
    size_t size,at=0;
    unsigned get(unsigned n){Check(n<=24 && at+n<=size*8,"Truncated AAC AudioSpecificConfig");unsigned v=0;while(n--){v=(v<<1)|((bytes[at/8]>>(7-at%8))&1);++at;}return v;}
    unsigned rate(){static const unsigned rates[]={96000,88200,64000,48000,44100,32000,24000,22050,16000,12000,11025,8000,7350};const auto i=get(4);Check(i<13 || i==15,"Reserved AAC frequency index");return i==15?get(24):rates[i];}
};
struct Config {
    unsigned rate=0,coreRate=0,channels=0,coreChannels=0,frame=0;
    std::string codec;
};
inline Config Parse(const uint8_t* bytes,size_t size){
    Check(bytes && size>=2,"Invalid AAC AudioSpecificConfig length");
    Config out;auto& rate=out.rate;auto& channels=out.channels;auto& frame=out.frame;auto& codec=out.codec;
    Bits bits{bytes,size};unsigned object=bits.get(5),core=bits.rate(),configured=bits.get(4);bool sbr=object==5 || object==29,ps=object==29,psKnown=object==29;rate=core;
    if(sbr){rate=bits.rate();object=bits.get(5);}
    Check(object==2 && configured>=1 && configured<=2,"This profile enables AAC-LC/HE-AAC mono/stereo only");
    Check(bits.get(1)==0 && bits.get(1)==0 && bits.get(1)==0,"Unsupported AAC frame/core/extension configuration");
    if(!sbr && bits.size*8-bits.at>=16){
        const auto sync=bits.get(11);if(sync==0x2b7){Check(bits.get(5)==5,"Unsupported AAC sync extension");sbr=bits.get(1)!=0;if(sbr)rate=bits.rate();
            if(bits.size*8-bits.at>=12 && bits.get(11)==0x548){ps=bits.get(1)!=0;psKnown=true;}}
        else Check(sync==0,"Unknown AAC trailing configuration");
    }
    Check((rate==44100 || rate==48000) && (sbr?core*2==rate:core==rate),"Unsupported AAC sample rate");
    // AAC decoders auto-enable PS for unspecified mono SBR. An explicit
    // sync extension with PS=false is needed to promise one output channel.
    channels=ps || (sbr && configured==1 && !psKnown)?2:configured;frame=sbr?2048:1024;codec=sbr?"he-aac":"aac-lc";
    Check(!ps || sbr,"AAC PS requires SBR");
    out.coreRate=core;out.coreChannels=configured;return out;
}
}}
