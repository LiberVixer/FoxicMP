// Optional schema-2 cover admission. GPL-3.0-or-later.
// Covers are metadata, never decoder inputs. No image/file is opened here.
#pragma once
#include "progressivesession.h"

namespace foxicmp { namespace progressive {
constexpr uint64_t MaxOptionalCoverBytes=4*1024*1024;

inline void CheckSeparateCover(const Snapshot& snapshot,const std::set<std::string>& used) {
    if(!snapshot.coverResource.empty())
        Require(!used.count(snapshot.coverResource),"metadata.coverResourceId",
                "A cover cannot also be a media or subtitle resource","unsupported_media");
    Require(snapshot.resources.size()==used.size()+(snapshot.coverResource.empty()?0:1),
            "mediaProfile","Only track resources and one declared optional cover are supported","unsupported_media");
}

// Keep the full snapshot in the bridge for Advance/metadata validation. The
// media reader receives only its own resources, so even an unavailable cover
// integrity sidecar cannot poison required A/V. JSON/path/role validation has
// already run before this projection. Never project required media out.
inline std::string WithoutOptionalCover(const std::string& json,const Snapshot& snapshot) {
    if(snapshot.coverResource.empty())return json;
    rapidjson::Document d;d.Parse(json.data(),json.size());
    Require(!d.HasParseError() && d.IsObject(),"$","Invalid cover projection");
    auto& resources=d["resources"];
    for(auto it=resources.Begin();it!=resources.End();++it)
        if(snapshot.coverResource==(*it)["id"].GetString()){resources.Erase(it);break;}
    d["metadata"].RemoveMember("coverResourceId");
    rapidjson::StringBuffer out;rapidjson::Writer<rapidjson::StringBuffer> writer(out);
    d.Accept(writer);return {out.GetString(),out.GetSize()};
}

inline void DescribeOptionalCover(rapidjson::Document& d,const Snapshot& snapshot) {
    if(snapshot.coverResource.empty())return;
    const auto& r=snapshot.resources.at(snapshot.coverResource);auto& a=d.GetAllocator();
    const bool failed=r.retired || r.state=="failed" || r.state=="cancelled";
    const bool oversized=(r.known && r.length>MaxOptionalCoverBytes) ||
        (!r.ranges.empty() && r.ranges.back().offset+r.ranges.back().length>MaxOptionalCoverBytes);
    const bool pending=r.state!="complete";
    const char* code=failed?"cover-resource-failed":oversized?"cover-size-limit":pending?"":"cover-display-unavailable";
    const char* why=failed?"Optional cover failed, was cancelled or retired":oversized?"Optional cover exceeds the 4 MiB preview limit":
        pending?"Waiting for the optional cover; media playback is independent":"Cover metadata accepted; image rendering is not enabled for this profile";
    Value cover(rapidjson::kObjectType);
    cover.AddMember("resourceId",Value(r.id.c_str(),a),a);
    cover.AddMember("required",false,a);cover.AddMember("rendered",false,a);
    cover.AddMember("fileOpened",false,a);
    cover.AddMember("state",Value(failed || oversized?"warning":pending?"waiting":"ignored",a),a);
    cover.AddMember("warningCode",Value(code,a),a);cover.AddMember("warning",Value(why,a),a);
    d.AddMember("cover",cover,a);
}
}} // namespace foxicmp::progressive
