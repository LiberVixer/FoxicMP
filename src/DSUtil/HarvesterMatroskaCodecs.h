// Bounded Matroska codec initialization and block admission.
// GPL-3.0-or-later.
#pragma once
#include "HarvesterAACConfig.h"
#include "HarvesterHevc.h"
#include <algorithm>
#include <cstring>
#include <string_view>
#include <vector>

namespace harvester { namespace matroska {
inline void Check(bool ok,const char* reason){if(!ok)throw std::runtime_error(reason);}
inline constexpr const char* CodecId(std::string_view codec){
    if(codec=="h264")return "V_MPEG4/ISO/AVC";
    if(codec=="hevc")return "V_MPEGH/ISO/HEVC";
    if(codec=="aac-lc" || codec=="he-aac")return "A_AAC";
    if(codec=="opus")return "A_OPUS";
    if(codec=="vorbis")return "A_VORBIS";
    if(codec=="mp3")return "A_MPEG/L3";
    if(codec=="flac")return "A_FLAC";
    if(codec=="pcm-s16le")return "A_PCM/INT/LIT";
    if(codec=="ac3")return "A_AC3";
    if(codec=="eac3")return "A_EAC3";
    return "";
}
inline unsigned U16(const uint8_t* p){return unsigned(p[0])<<8|p[1];}
inline uint16_t Crc(const uint8_t* bytes,size_t length){
    uint16_t crc=0;
    for(size_t i=0;i<length;++i){
        crc^=uint16_t(bytes[i])<<8;
        for(unsigned bit=0;bit<8;++bit)crc=uint16_t((crc<<1)^(crc&0x8000?0x8005:0));
    }
    return crc;
}
struct VideoConfig {
    HevcParameterSets parameters;
    std::vector<uint8_t> LengthPrefixedParameters() const {
        std::vector<uint8_t> bytes;
        for(const auto& nal:parameters){
            const auto length=uint32_t(nal.size());
            for(unsigned shift:{24,16,8,0})bytes.push_back(uint8_t(length>>shift));
            bytes.insert(bytes.end(),nal.begin(),nal.end());
        }
        return bytes;
    }
    void ParseAvc(const uint8_t* bytes,size_t size) {
        Check(bytes && size>=7 && bytes[0]==1 && bytes[4]==0xff && (bytes[5]&0xe0)==0xe0,
              "Invalid Matroska AVC configuration or NAL length");
        size_t at=6;
        const auto arrays=[&](unsigned count,unsigned type){
            Check(count && count<=32,"Missing/bad Matroska AVC parameter sets");
            for(unsigned i=0;i<count;++i){
                Check(size-at>=2,"Truncated Matroska AVC parameter set");
                const auto length=U16(bytes+at);at+=2;
                Check(length>=2 && length<=size-at && !(bytes[at]&0x80) && (bytes[at]&31)==type,
                      "Invalid Matroska AVC parameter set");
                parameters.emplace_back(bytes+at,bytes+at+length);at+=length;
            }
        };
        arrays(bytes[5]&31,7);
        Check(at<size,"Missing Matroska AVC PPS");
        const auto pps=bytes[at++];arrays(pps,8);
        if(at<size){
            Check(size-at>=4 && bytes[at]==0xfd && bytes[at+1]==0xf8 &&
                  bytes[at+2]==0xf8 && bytes[at+3]==0,"Unsupported Matroska AVC extension");
            at+=4;
        }
        Check(at==size,"Unexpected Matroska AVC configuration bytes");
    }
    void Packet(const std::string& codec,const uint8_t* bytes,size_t size,bool sync,bool first)const{
        Check(!first || sync,"Matroska video requires an initial keyframe");
        if(codec=="hevc")HEVCPacket(bytes,size,parameters,Check,sync);
        unsigned nals=0;bool picture=false,key=false;
        for(size_t at=0;at<size;){
            Check(size-at>=4 && ++nals<=4096,"Invalid Matroska NAL envelope");
            const auto length=uint32_t(U16(bytes+at))<<16|U16(bytes+at+2);at+=4;
            Check(length && length<=size-at,"Matroska NAL exceeds the packet");
            const auto* nal=bytes+at;
            if(codec=="hevc"){
                const auto type=(nal[0]>>1)&63;
                key|=type>=16 && type<=21;
                picture|=type<=21;
            }else{
                const auto type=nal[0]&31;
                Check(!(nal[0]&0x80) && (type==1 || (type>=5 && type<=12)),"Unsupported Matroska AVC NAL");
                key|=type==5;picture|=type==1 || type==5;
                if(type==7 || type==8){
                    const auto same=[&](const auto& original){return original.size()==length && std::equal(original.begin(),original.end(),nal);};
                    Check(std::any_of(parameters.begin(),parameters.end(),same),"Matroska AVC configuration changed");
                }
            }
            at+=length;
        }
        Check(picture && key==sync,"Matroska keyframe flag disagrees with video");
    }
};
struct AudioConfig {
    unsigned rate=0,channels=0,depth=0,block=0,bits=0;
    unsigned Frames(const std::string& codec,const uint8_t* b,size_t size)const{
        if(codec=="pcm-s16le"){
            Check(size && size%(channels*2)==0 && size<=rate*channels*2,"Invalid Matroska PCM block size");
            return unsigned(size/(channels*2));
        }
        if(codec=="mp3"){
            Check(size>4 && b[0]==255 && b[1]==0xfb,"Invalid Matroska MPEG-1 Layer III header");
            static constexpr unsigned bitrates[]={0,32,40,48,56,64,80,96,112,128,160,192,224,256,320,0};
            const unsigned bitrate=bitrates[b[2]>>4],r=(b[2]>>2)&3;
            Check(r<=1 && (r?48000u:44100u)==rate && bitrate && ((b[3]>>6)==3?1u:2u)==channels &&
                  size==144000*bitrate/rate+((b[2]>>1)&1),"Matroska MP3 frame/configuration mismatch");
            return 1152;
        }
        if(codec=="ac3" || codec=="eac3"){
            Check(size>=8 && b[0]==0x0b && b[1]==0x77 && !(b[4]>>6) && rate==48000,"Invalid Matroska Dolby frame");
            if(codec=="eac3"){
                const unsigned acmod=(b[4]>>1)&7;
                Check(!(b[2]&0xf8) && ((b[4]>>4)&3)==3 && (b[5]>>3)==16 && !(b[4]&1) && acmod==channels &&
                      size==2u*((unsigned(b[2]&7)<<8)|b[3])+2 && Crc(b+2,size-2)==0,"Matroska E-AC-3 frame/configuration mismatch");
            }else{
                static constexpr unsigned kbps[]={32,40,48,56,64,80,96,112,128,160,192,224,256,320,384,448,512,576,640};
                const unsigned acmod=b[6]>>5,br=(b[4]&63)>>1;
                Check((b[5]>>3)==8 && acmod==channels && !(b[6]&(acmod==2?4:16)) && br<19 && size==4u*kbps[br],
                      "Matroska AC-3 frame/configuration mismatch");
                const auto words=size/2,split=2*((words>>1)+(words>>3));
                Check(!Crc(b+2,split-2) && !Crc(b+split,size-split),"Matroska AC-3 CRC mismatch");
            }
            return 1536;
        }
        if(codec=="flac"){
            Check(size>=8 && size<=1048576 && b[0]==255 && b[1]==248 && !(b[3]&1) &&
                  Crc(b,size)==0,"Invalid Matroska FLAC frame");
            const unsigned code=b[2]>>4,channel=b[3]>>4,precision=(b[3]>>1)&7;
            Check(code && (channel+1==channels || (channels==2 && channel>=8 && channel<=10)) &&
                  (!precision || (precision==4 && depth==16) || (precision==6 && depth==24)),"Matroska FLAC frame/configuration mismatch");
            size_t at=4;
            if(b[at]&128){
                unsigned count=0;for(unsigned mask=128;b[at]&mask;mask>>=1)++count;
                Check(count>=2 && count<=6 && size-at>=count+2,"Invalid Matroska FLAC frame number");
                for(unsigned i=1;i<count;++i)Check((b[at+i]&192)==128,"Invalid Matroska FLAC frame number");
                at+=count;
            }else ++at;
            Check(size-at>=4,"Truncated Matroska FLAC frame");
            const unsigned samples=code==1?192:code<=5?(576u<<(code-2)):code==6?b[at]+1u:code==7?U16(b+at)+1u:256u<<(code-8);
            Check(samples<=block,"Matroska FLAC frame exceeds STREAMINFO block size");
            return samples;
        }
        Check(bits>0 && size>0 && size<=65536,"Invalid Matroska AAC block");
        return bits;
    }
};
}}
