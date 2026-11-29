// Copy-mux confirmed packets for native Qt/Classic memory readers. No codec encode.
struct DecoderMemory {
 std::vector<uint8_t> bytes;int64_t at=0;std::string failure;
 static int writeBytes(void* opaque,const uint8_t* data,int n){auto& m=*static_cast<DecoderMemory*>(opaque);try{need(n>0 && m.at>=0 && uint64_t(n)<=67108864-uint64_t(m.at),"decoder-output-limit");auto end=size_t(m.at)+size_t(n);if(end>m.bytes.size())m.bytes.resize(end);std::memcpy(m.bytes.data()+m.at,data,n);m.at+=n;return n;}catch(const std::exception& e){m.failure=e.what();return AVERROR(EIO);}}
 static int write(void* o,uint8_t* p,int n){return writeBytes(o,p,n);}
 static int write(void* o,const uint8_t* p,int n){return writeBytes(o,p,n);}
 static int64_t seek(void* opaque,int64_t offset,int whence){auto& m=*static_cast<DecoderMemory*>(opaque);if(whence==AVSEEK_SIZE)return int64_t(m.bytes.size());whence&=~AVSEEK_FORCE;const int64_t base=whence==SEEK_SET?0:whence==SEEK_CUR?m.at:whence==SEEK_END?int64_t(m.bytes.size()):-1;if(base<0 || offset< -base || offset>67108864-base)return AVERROR(EINVAL);return m.at=base+offset;}
};
class PacketDecoderMux {
 Api& api;AVFormatContext* output=nullptr;AVIOContext* io=nullptr;DecoderMemory memory;std::vector<int64_t> shifts;std::vector<AVRational> clocks;std::vector<bool> first;std::vector<AVPacket*> pending;uint64_t retainedBytes=0;int64_t origin=AV_NOPTS_VALUE;
 void cleanup(){for(auto* p:pending)if(p)api.av_packet_free(&p);pending.clear();if(output)api.avformat_free_context(output);output=nullptr;if(io){api.av_free(io->buffer);api.avio_context_free(&io);}}
public:
 std::string container="matroska";
 PacketDecoderMux(Api& a,AVFormatContext* source,Input& input):api(a){try{
  origin=source->start_time;
  need(source->nb_streams>0 && source->nb_streams<=32,"decoder-stream-limit");
  // MOV edit lists retain AAC priming; MP3 Xing retains both encoder delay
  // and end padding. Matroska is used for the remaining packet families.
  for(unsigned i=0;i<source->nb_streams;++i){auto* cp=source->streams[i]->codecpar;need(cp && (cp->codec_type==AVMEDIA_TYPE_VIDEO || cp->codec_type==AVMEDIA_TYPE_AUDIO),"decoder-non-av-track");if(cp->codec_id==AV_CODEC_ID_AAC)container="mp4";}
  if(source->nb_streams==1 && source->streams[0]->codecpar->codec_id==AV_CODEC_ID_MP3)container="mp3";
  need(api.avformat_alloc_output_context2(&output,nullptr,container.c_str(),nullptr)>=0 && output,"decoder-muxer-unavailable");
  auto* buffer=static_cast<uint8_t*>(api.av_malloc(32768));need(buffer,"out-of-memory");io=api.avio_alloc_context(buffer,32768,1,&memory,nullptr,DecoderMemory::write,DecoderMemory::seek);if(!io){api.av_free(buffer);throw std::runtime_error("out-of-memory");}io->seekable=AVIO_SEEKABLE_NORMAL;
  output->pb=io;output->flags|=AVFMT_FLAG_CUSTOM_IO;output->opaque=&input;output->io_open=Input::external;output->interrupt_callback={Input::interrupt,&input};output->avoid_negative_ts=AVFMT_AVOID_NEG_TS_DISABLED;
  for(unsigned i=0;i<source->nb_streams;++i){auto* in=source->streams[i];auto* out=api.avformat_new_stream(output,nullptr);need(out,"out-of-memory");need(api.avcodec_parameters_copy(out->codecpar,in->codecpar)>=0,"decoder-copy-config-failed");out->codecpar->codec_tag=0;out->time_base=in->time_base;out->sample_aspect_ratio=in->sample_aspect_ratio;out->disposition=in->disposition;
   shifts.push_back(0);clocks.push_back(in->time_base);first.push_back(true);}

 }catch(...){cleanup();throw;}}
 ~PacketDecoderMux(){cleanup();}
 void packet(AVPacket* packet,AVRational clock){const int index=packet->stream_index;need(index>=0 && unsigned(index)<output->nb_streams && !(packet->flags&AV_PKT_FLAG_CORRUPT),"decoder-invalid-packet");
  for(int i=0;i<packet->side_data_elems;++i)need(packet->side_data[i].type!=AV_PKT_DATA_ENCRYPTION_INFO && packet->side_data[i].type!=AV_PKT_DATA_ENCRYPTION_INIT_INFO,"decoder-encrypted-packet");
  if(first[index]){first[index]=false;if(packet->pts!=AV_NOPTS_VALUE){int64_t start=packet->pts;for(int i=0;i<packet->side_data_elems;++i)if(packet->side_data[i].type==AV_PKT_DATA_SKIP_SAMPLES){const auto& side=packet->side_data[i];need(side.size>=10 && output->streams[index]->codecpar->sample_rate>0,"decoder-invalid-trim");const uint32_t skip=uint32_t(side.data[0])|uint32_t(side.data[1])<<8|uint32_t(side.data[2])<<16|uint32_t(side.data[3])<<24;const auto delta=api.av_rescale_q(skip,AVRational{1,output->streams[index]->codecpar->sample_rate},clock);need(start<=INT64_MAX-delta,"decoder-timestamp-overflow");start+=delta;}const auto candidate=api.av_rescale_q(start,clock,AVRational{1,AV_TIME_BASE});origin=origin==AV_NOPTS_VALUE?candidate:(std::min)(origin,candidate);}}
  uint64_t bytes=packet->size;for(int i=0;i<packet->side_data_elems;++i){need(packet->side_data[i].size<=67108864-bytes,"decoder-packet-limit");bytes+=packet->side_data[i].size;}need(pending.size()<50000 && bytes<=67108864-retainedBytes,"decoder-packet-limit");auto* copy=api.av_packet_clone(packet);need(copy,"out-of-memory");try{pending.push_back(copy);}catch(...){api.av_packet_free(&copy);throw;}retainedBytes+=bytes;
 }

 Doc finish(bool eof){
  for(bool missing:first)need(!missing,"decoder-insufficient-packets");
  AVDictionary* opts=nullptr;if(container=="mp4")api.av_dict_set(&opts,"use_editlist","1",0);int rc=api.avformat_write_header(output,&opts);api.av_dict_free(&opts);need(rc>=0,"decoder-mux-header-failed");
  for(size_t i=0;i<shifts.size();++i)shifts[i]=origin==AV_NOPTS_VALUE?0:api.av_rescale_q(origin,AVRational{1,AV_TIME_BASE},clocks[i]);
  for(auto*& packet:pending){const int index=packet->stream_index;const auto shift=shifts[index];auto translate=[&](int64_t& v){if(v!=AV_NOPTS_VALUE){need((shift>=0?v>=INT64_MIN+shift:v<=INT64_MAX+shift),"decoder-timestamp-overflow");v-=shift;}};translate(packet->pts);translate(packet->dts);api.av_packet_rescale_ts(packet,clocks[index],output->streams[index]->time_base);packet->pos=-1;need(api.av_interleaved_write_frame(output,packet)>=0,"decoder-mux-packet-failed");api.av_packet_free(&packet);need(memory.failure.empty(),memory.failure.c_str());}pending.clear();
  need(api.av_write_trailer(output)>=0,"decoder-mux-trailer-failed");api.avio_flush(io);need(io->error>=0 && memory.failure.empty() && !memory.bytes.empty(),"decoder-output-failed");
  const char* digits="0123456789abcdef";for(size_t at=0;at<memory.bytes.size();){auto n=(std::min)(size_t(65536),memory.bytes.size()-at);std::string hex;hex.reserve(n*2);for(size_t i=0;i<n;++i){auto c=memory.bytes[at+i];hex+=digits[c>>4];hex+=digits[c&15];}std::cout<<"{\"io\":\"decoder-bytes\",\"offset\":\""<<at<<"\",\"hex\":\""<<hex<<"\"}"<<std::endl;at+=n;}
  Doc d;d.SetObject();put(d,"mode","packet-copy-v1");put(d,"container",container);put(d,"bytes",std::to_string(memory.bytes.size()));put(d,"sha256",hash(memory.bytes.data(),memory.bytes.size()));d.AddMember("transcoded",false,d.GetAllocator());d.AddMember("sourceEof",eof,d.GetAllocator());return d;
 }
};
