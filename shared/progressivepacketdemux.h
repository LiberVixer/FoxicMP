// Bounded production packet source, shared by Qt and Classic. GPL-3.0-or-later.
// Consumers run on a worker thread. No player capability or decoder is implied.
#pragma once
#include "progressiveresourceio.h"
#include "progressiveprocess.h"
#include <functional>
namespace foxicmp { namespace progressive {
inline const char* BackendPacketDemuxCapabilities(){return R"({"version":1,"mode":"packet-demux-v1","productionDemux":true,"availability":"checked-per-request","adjacentWorkerRequired":true,"decoderConnected":false,"playbackSupported":false,"formatHints":["mp4","fmp4","m4a","mov","webm","matroska","mpegts","adts","mp3","ogg","flac","wav","rf64","ac3","eac3","avi","flv"],"maxPackets":50000,"maxInputBytes":134217728,"maxOutputBytes":67108864,"maxMetadataBytes":16777216,"maxStreams":32,"workerDeadlineMilliseconds":10000,"confirmedLocalIoOnly":true,"externalIoAllowed":false,"sourcePathsSentToWorker":false,"sourceUrlsSentToWorker":false})";}
struct BackendDemuxEvent {
 std::string kind,metadata;std::vector<std::vector<char>> blobs;
};
struct BackendPacketArtifact {
 std::vector<BackendDemuxEvent> events;uint64_t bytes=0,metadataBytes=0;unsigned packets=0;
 void append(BackendDemuxEvent&& event){
  Require(event.metadata.size()<=16777216-metadataBytes,"packetDemux","Metadata budget exhausted","packet-metadata-limit");metadataBytes+=event.metadata.size();
  for(const auto& blob:event.blobs){Require(blob.size()<=67108864-bytes,"packetDemux","Packet buffer budget exhausted","packet-output-limit");bytes+=blob.size();}
  Require(events.size()<50032,"packetDemux","Event limit exhausted","packet-event-limit");if(event.kind=="packet")++packets;events.push_back(std::move(event));
 }
};
struct BackendDecoderArtifact {
 std::shared_ptr<const std::vector<char>> bytes;std::string container;bool sourceEof=false;
};
inline const char* BackendPacketDecoderCapabilities(){return R"({"version":1,"mode":"packet-copy-v1","decoderConnected":true,"availability":"checked-per-request","playbackSupported":true,"boundedClip":true,"continuousPlayback":false,"sourceEofDistinct":true,"preparationAdapter":"packet-demux-v1","decoderContainers":["mp4","matroska","mp3"],"maxOutputBytes":67108864,"filesystemFallback":false,"networkFallback":false,"transcoding":false,"playAction":"previewRemux","playSource":"packet-copy-v1"})";}
struct BackendDemuxResult {
 std::string code="invalid-media",backend,decoderJson;uint64_t bytesRead=0,outputBytes=0,neededOffset=0;unsigned packets=0,neededLength=0;bool eof=false;
 std::string json()const{rapidjson::Document d;d.SetObject();auto& a=d.GetAllocator();d.AddMember("code",Value(code.c_str(),a),a);d.AddMember("mode","packet-demux-v1",a);d.AddMember("analysisOnly",false,a);d.AddMember("preparationOnly",true,a);d.AddMember("playbackSupported",false,a);d.AddMember("packets",packets,a);d.AddMember("demuxEof",eof,a);d.AddMember("bytesRead",Value(std::to_string(bytesRead).c_str(),a),a);d.AddMember("outputBytes",Value(std::to_string(outputBytes).c_str(),a),a);if(neededLength){d.AddMember("neededOffset",Value(std::to_string(neededOffset).c_str(),a),a);d.AddMember("neededLength",neededLength,a);}if(!backend.empty()){rapidjson::Document b;b.Parse(backend.c_str());d.AddMember("backend",Value(b,a),a);}if(!decoderJson.empty()){rapidjson::Document decoder;decoder.Parse(decoderJson.c_str());d.AddMember("decoder",Value(decoder,a),a);}return lease_detail::Encode(d);}
};
// The pump applies publisher revisions while a blocked AVIO read remains pending.
// It never fabricates EOF or asks libavformat to recover from arbitrary EAGAIN.
inline BackendDemuxResult DemuxBackendPackets(ResourceSource& source,const std::string& resource,const std::string& format,unsigned packetLimit,std::atomic<bool>& cancelled,const std::function<void(BackendDemuxEvent&&)>& consume,const std::function<void()>& pump={},std::vector<char>* decoderArtifact=nullptr){
 BackendDemuxResult result;if(decoderArtifact)decoderArtifact->clear();std::vector<char> decoderBytes;uint64_t metadataBytes=0;std::set<unsigned> streams;
 try{
  Require(packetLimit>0 && packetLimit<=50000 && bool(consume),"packetDemux","Invalid bounded packet consumer","invalid_request");
  Require(std::set<std::string>{"mp4","fmp4","m4a","mov","webm","matroska","mpegts","adts","mp3","ogg","flac","wav","rf64","ac3","eac3","avi","flv"}.count(format),"packetDemux","Unsupported demux hint","invalid_request");
  const auto initial=source.describe(resource);Require(initial.integrity,"packetDemux","Packet demux requires SHA-256","integrity-required");
  auto executable=process_detail::ExecutableDirectory()/
#ifdef _WIN32
   "foxicmp-demux-worker.exe";
#else
   "foxicmp-demux-worker";
#endif
  process_detail::Limits limits;limits.lifetime=limits.operation=std::chrono::milliseconds(10000);process_detail::Process process(executable,cancelled,limits);
  rapidjson::Document start;start.SetObject();auto& a=start.GetAllocator();start.AddMember("mode","packet-demux-v1",a);start.AddMember("formatHint",Value(format.c_str(),a),a);start.AddMember("complete",initial.state=="complete",a);Value length;if(initial.known)length.SetString(std::to_string(initial.length).c_str(),a);else length.SetNull();start.AddMember("length",length,a);start.AddMember("packetLimit",packetLimit,a);if(decoderArtifact)start.AddMember("decoderAdapter","packet-copy-v1",a);process.send(lease_detail::Encode(start));
  const auto waitingDeadline=std::chrono::steady_clock::now()+std::chrono::milliseconds(9500);
  for(;;){if(pump)pump();auto line=process.receive();rapidjson::Document d;d.Parse<rapidjson::kParseValidateEncodingFlag|rapidjson::kParseIterativeFlag>(line.data(),line.size());Require(!d.HasParseError() && d.IsObject(),"packetDemux","Invalid worker frame","backend-protocol-error");InlineKeys(d);
   if(d.HasMember("result")){
    Keys(d,"packetDemux",{"result"});const auto& v=d["result"];Require(v.IsObject() && v.HasMember("code"),"packetDemux","Missing terminal result","backend-protocol-error");result.code=Text(v["code"],"packetDemux.code",64);
    if(result.code=="data"){
     Require(v.HasMember("mode") && Text(v["mode"],"mode")=="packet-demux-v1" && v.HasMember("packets") && v["packets"].IsUint() && v["packets"].GetUint()==result.packets && result.packets>0 && !streams.empty() && v.HasMember("outputBytes") && Unsigned(v["outputBytes"],"outputBytes",67108864)==result.outputBytes && v.HasMember("demuxEof") && v["demuxEof"].IsBool(),"packetDemux","Inconsistent terminal result","backend-protocol-error");
     result.eof=v["demuxEof"].GetBool();Require(!result.eof || source.describe(resource).state=="complete","packetDemux","Unconfirmed EOF","backend-protocol-error");source.verifyPinned();
     if(v.HasMember("backend"))result.backend=lease_detail::Encode(v["backend"]);
     if(decoderArtifact){Require(v.HasMember("decoder") && v["decoder"].IsObject(),"packetDecoder","Missing decoder artifact","backend-protocol-error");const auto& adapter=v["decoder"];Keys(adapter,"decoder",{"mode","container","bytes","sha256","transcoded","sourceEof"});Require(Text(adapter["mode"],"mode")=="packet-copy-v1" && std::set<std::string>{"mp4","matroska","mp3"}.count(Text(adapter["container"],"container")) && !Flag(adapter["transcoded"],"transcoded") && Flag(adapter["sourceEof"],"sourceEof")==result.eof && Unsigned(adapter["bytes"],"bytes",67108864)==decoderBytes.size() && !decoderBytes.empty(),"packetDecoder","Invalid decoder artifact","backend-protocol-error");Sha256 digest;digest.update(decoderBytes.data(),decoderBytes.size());Require(Text(adapter["sha256"],"sha256",64)==digest.hex(),"packetDecoder","Decoder artifact hash mismatch","backend-protocol-error");result.decoderJson=lease_detail::Encode(adapter);}

    }
    Require(process.finish()==0 || result.code!="data","packetDemux","Worker failed after result","backend-worker-exited");if(result.code=="data" && decoderArtifact)decoderArtifact->swap(decoderBytes);return result;
   }
   if(d.HasMember("event")){
    Keys(d,"packetDemux.event",{"event","metadata","blobs"});BackendDemuxEvent event;event.kind=Text(d["event"],"event",16);Require((event.kind=="stream" || event.kind=="packet") && d["metadata"].IsObject() && d["blobs"].IsArray() && d["blobs"].Size()>0 && d["blobs"].Size()<=33,"packetDemux","Invalid event","backend-protocol-error");
    event.metadata=lease_detail::Encode(d["metadata"]);Require(event.metadata.size()<=16777216-metadataBytes,"packetDemux","Metadata budget exhausted","packet-metadata-limit");metadataBytes+=event.metadata.size();auto& m=d["metadata"];
    if(event.kind=="stream"){Require(m.HasMember("index") && m["index"].IsUint() && m["index"].GetUint()<32 && streams.insert(m["index"].GetUint()).second && d["blobs"].Size()==1 && m.HasMember("timebaseNumerator") && m["timebaseNumerator"].IsInt() && m["timebaseNumerator"].GetInt()>0 && m.HasMember("timebaseDenominator") && m["timebaseDenominator"].IsInt() && m["timebaseDenominator"].GetInt()>0,"packetDemux","Invalid stream configuration","backend-protocol-error");}
    else{Require(result.packets<packetLimit && m.HasMember("stream") && m["stream"].IsUint() && streams.count(m["stream"].GetUint()) && m.HasMember("sideDataTypes") && m["sideDataTypes"].IsArray() && m["sideDataTypes"].Size()+1==d["blobs"].Size(),"packetDemux","Unknown packet stream or side data","backend-protocol-error");}
    uint64_t eventBytes=0;std::vector<std::string> digests;
    for(const auto& blob:d["blobs"].GetArray()){Keys(blob,"packetDemux.blob",{"bytes","sha256"});Require(blob["bytes"].IsUint64(),"packetDemux","Invalid blob size","backend-protocol-error");const auto size=blob["bytes"].GetUint64();Require(size<=16777216 && (event.kind!="stream" || size<=1048576) && size<=67108864-result.outputBytes-eventBytes,"packetDemux","Blob budget exhausted","packet-output-limit");eventBytes+=size;event.blobs.emplace_back(size_t(size));auto digest=Text(blob["sha256"],"sha256",64);Require(digest.size()==64 && digest.find_first_not_of("0123456789abcdef")==std::string::npos,"packetDemux","Invalid blob hash","backend-protocol-error");digests.push_back(std::move(digest));}

    for(size_t b=0;b<event.blobs.size();++b){auto& blob=event.blobs[b];size_t at=0;while(at<blob.size()){
      auto data=process.receive();rapidjson::Document part;part.Parse(data.c_str());Require(!part.HasParseError() && part.IsObject(),"packetDemux","Invalid packet bytes","backend-protocol-error");InlineKeys(part);Keys(part,"packetDemux.bytes",{"io","blob","offset","hex"});Require(Text(part["io"],"io")=="packet-bytes" && part["blob"].IsUint() && part["blob"].GetUint()==b && Unsigned(part["offset"],"offset",16777216)==at && part["hex"].IsString(),"packetDemux","Unexpected packet chunk","backend-protocol-error");const auto n=part["hex"].GetStringLength();Require(n>0 && n%2==0 && n<=131072 && n/2<=blob.size()-at,"packetDemux","Packet chunk limit","backend-protocol-error");const char* hex=part["hex"].GetString();auto digit=[](char c){return c>='0' && c<='9'?c-'0':c>='a' && c<='f'?c-'a'+10:-1;};for(size_t i=0;i<n;i+=2){int high=digit(hex[i]),low=digit(hex[i+1]);Require(high>=0 && low>=0,"packetDemux","Invalid packet hex","backend-protocol-error");blob[at++]=char((high<<4)|low);}}
     Sha256 hash;hash.update(blob.data(),blob.size());Require(hash.hex()==digests[b],"packetDemux","Packet blob hash mismatch","backend-protocol-error");}
    auto commit=process.receive();rapidjson::Document committed;committed.Parse(commit.c_str());Require(!committed.HasParseError() && committed.IsObject() && committed.MemberCount()==1 && committed.HasMember("event") && committed["event"].IsString() && committed["event"]=="commit","packetDemux","Uncommitted event","backend-protocol-error");source.verifyPinned();if(cancelled.load())throw Error("cancelled","packetDemux","Cancelled packet consumer");consume(std::move(event));result.outputBytes+=eventBytes;if(d["event"]=="packet")++result.packets;continue;
   }
   if(d.HasMember("io") && d["io"].IsString() && d["io"]=="decoder-bytes"){
    Require(decoderArtifact,"packetDecoder","Unexpected decoder data","backend-protocol-error");Keys(d,"decoderBytes",{"io","offset","hex"});Require(Unsigned(d["offset"],"offset",67108864)==decoderBytes.size() && d["hex"].IsString(),"packetDecoder","Invalid decoder offset","backend-protocol-error");const auto n=d["hex"].GetStringLength();Require(n>0 && n%2==0 && n<=131072 && n/2<=67108864-decoderBytes.size(),"packetDecoder","Decoder output limit","decoder-output-limit");const auto* text=d["hex"].GetString();auto digit=[](char c){return c>='0' && c<='9'?c-'0':c>='a' && c<='f'?c-'a'+10:-1;};for(size_t i=0;i<n;i+=2){const auto high=digit(text[i]),low=digit(text[i+1]);Require(high>=0 && low>=0,"packetDecoder","Invalid decoder bytes","backend-protocol-error");decoderBytes.push_back(char((high<<4)|low));}continue;
   }
   Keys(d,"packetDemux.read",{"io","offset","length"});Require(Text(d["io"],"io")=="read" && d["length"].IsUint(),"packetDemux","Invalid AVIO request","backend-protocol-error");const auto at=Unsigned(d["offset"],"offset",MaxByte);const auto count=d["length"].GetUint();Require(count>0 && count<=65536 && count<=MaxByte-at && count<=134217728-result.bytesRead,"packetDemux","AVIO byte limit","backend-byte-limit");std::vector<char> data(count);ResourceRead read;
   for(;;){if(pump)pump();read=source.read(resource,at,data.data(),count,std::chrono::milliseconds(25));if(read.code!="waiting-range" && read.code!="waiting-resource")break;if(cancelled.load()){result.code="cancelled";return result;}if(std::chrono::steady_clock::now()>=waitingDeadline){result.code=read.code;result.neededOffset=at;result.neededLength=count;return result;}}
   auto current=source.describe(resource);rapidjson::Document reply;reply.SetObject();auto& ra=reply.GetAllocator();reply.AddMember("code",Value(read.code.c_str(),ra),ra);reply.AddMember("complete",current.state=="complete",ra);Value len;if(current.known)len.SetString(std::to_string(current.length).c_str(),ra);else len.SetNull();reply.AddMember("length",len,ra);if(read.data()){Require(read.bytes>0 && read.bytes<=count,"packetDemux","Invalid resource bytes","backend-protocol-error");result.bytesRead+=read.bytes;const char* digits="0123456789abcdef";std::string hex;hex.reserve(read.bytes*2);for(size_t i=0;i<read.bytes;++i){auto c=static_cast<unsigned char>(data[i]);hex+=digits[c>>4];hex+=digits[c&15];}reply.AddMember("hex",Value(hex.c_str(),ra),ra);}process.send(lease_detail::Encode(reply));
  }
 }catch(const Error& e){result.code=e.code;}catch(const std::exception& e){result.code=e.what();}result.eof=false;return result;
}
}}
