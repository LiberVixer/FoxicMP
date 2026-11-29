"""Compile the exact Classic registration implementation with private profile inputs.

The generated standalone MSVC test uses real Win32/ATL registry calls, with HKCU
redirected into a random disposable root in this process only. It is not a player.
"""
import argparse
import hashlib
import re
from pathlib import Path

PRELUDE = r'''
#include <windows.h>
#include <shlobj.h>
#include <atlbase.h>
#include <atlstr.h>
#include <algorithm>
#include <iterator>
#include <list>
#include <map>
#include <string>
#include <vector>
#include <iostream>
#include <stdexcept>
using namespace ATL;
#define IDS_R_SETTINGS L"Settings"
enum { TVideo = 1 };
static void check(bool good,const char* error){if(!good)throw std::runtime_error(error);}
struct CProfile {
 std::map<std::wstring,std::wstring> data;
 void ReadString(LPCWSTR, LPCWSTR key, CStringW& value){value=data[key].c_str();}
 void WriteString(LPCWSTR, LPCWSTR key,const CStringW& value){data[key]=value.GetString();}
 void WriteBool(LPCWSTR, LPCWSTR key,bool value){data[key]=value?L"1":L"0";}
 void DeleteValue(LPCWSTR,LPCWSTR key){data.erase(key);}
 void Flush(bool){}
};
static CProfile profile;
static CProfile& AfxGetProfile(){return profile;}
struct Format {
 CStringW backup, current;
 int GetFileType()const{return TVideo;}
 CStringW GetBackupExts()const{return backup;}
 CStringW GetExts()const{return current;}
};
struct Settings {std::vector<Format> m_Formats{{L"mkv avi",L".MKV mp4"},{L"webm",L"webm customvideo"}};};
static Settings settings;
static Settings& AfxGetAppSettings(){return settings;}
static CStringW executable=LR"(C:\Test Players\Classic original.exe)";
static CStringW GetProgramPath(){return executable;}
static void Explode(const CStringW& text,std::list<CString>& out,wchar_t separator){
 int start=0;for(int i=0;i<=text.GetLength();++i)if(i==text.GetLength()||text[i]==separator){out.push_back(text.Mid(start,i-start));start=i+1;}
}
'''
EPILOGUE = r'''
int main(){
 wchar_t name[128];swprintf_s(name,L"FoxicMP_C34503_Classic_%lu_%llu",GetCurrentProcessId(),GetTickCount64());
 HKEY hive=nullptr;bool redirected=false;int code=1;
 try{
  check(RegCreateKeyExW(HKEY_CURRENT_USER,name,0,nullptr,0,KEY_ALL_ACCESS,nullptr,&hive,nullptr)==ERROR_SUCCESS,"private hive");
  check(RegOverridePredefKey(HKEY_CURRENT_USER,hive)==ERROR_SUCCESS,"redirect");redirected=true;
  const CStringW qt=LR"(Software\Classes\SystemFileAssociations\.mkv\shell\FoxicMPq)";
  CRegKey neighbor;check(neighbor.Create(HKEY_CURRENT_USER,qt)==ERROR_SUCCESS,"seed Qt");check(neighbor.SetStringValue(L"Icon",L"qt-sentinel")==ERROR_SUCCESS,"seed Qt value");neighbor.Close();
  const auto stale=GetFoxicMPExtensionContextMenuKey(L".stalevideo");
  check(EnsureFoxicMPContextMenuKey(stale),"seed stale Classic");
  profile.data[L"ContextMenuVideoExtensions"]=L".stalevideo";
  check(SetFoxicMPVideoContextMenuEnabled(true),"install Classic");
  check(IsFoxicMPVideoContextMenuCorrect(),"all current Classic paths");
  CRegKey missing;check(missing.Open(HKEY_CURRENT_USER,stale,KEY_READ)!=ERROR_SUCCESS,"stale extension removed");
  check(SetFoxicMPVideoContextMenuEnabled(true),"idempotent Classic install");
  executable=LR"(C:\Moved Players\FoxicMP Classic.exe)";
  check(!IsFoxicMPVideoContextMenuCorrect(),"old executable detected");
  check(SetFoxicMPVideoContextMenuEnabled(true)&&IsFoxicMPVideoContextMenuCorrect(),"repair moved executable");
  check(profile.data[L"ContextMenuPrompted"]==L"1"&&profile.data[L"ContextMenuEnabled"]==L"1","profile state");
  check(SetFoxicMPVideoContextMenuEnabled(false)&&!IsFoxicMPVideoContextMenuCorrect(),"remove Classic only");
  check(neighbor.Open(HKEY_CURRENT_USER,qt,KEY_READ)==ERROR_SUCCESS,"Qt survived");wchar_t text[128]{};ULONG length=128;
  check(neighbor.QueryStringValue(L"Icon",text,&length)==ERROR_SUCCESS&&std::wstring(text)==L"qt-sentinel","Qt value unchanged");neighbor.Close();
  code=0;
 }catch(const std::exception& e){std::cerr<<e.what()<<std::endl;}
 if(redirected&&RegOverridePredefKey(HKEY_CURRENT_USER,nullptr)!=ERROR_SUCCESS)code=2;
 if(hive)RegCloseKey(hive);
 auto clean=RegDeleteTreeW(HKEY_CURRENT_USER,name);if(clean!=ERROR_SUCCESS&&clean!=ERROR_FILE_NOT_FOUND)code=3;
 HKEY remaining=nullptr;auto absent=RegOpenKeyExW(HKEY_CURRENT_USER,name,0,KEY_READ,&remaining);if(remaining)RegCloseKey(remaining);if(absent!=ERROR_FILE_NOT_FOUND)code=4;
 std::cout<<"{\"result\":\""<<(code==0?"PASS":"FAIL")<<"\",\"privateRootRemoved\":"<<(absent==ERROR_FILE_NOT_FOUND?"true":"false")<<",\"cleanupCode\":"<<clean<<",\"checks\":7,\"scope\":\"exact-classic-source-with-private-profile-format-inputs\"}"<<std::endl;return code;
}
'''

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    source = Path(__file__).resolve().parents[2]/'src/apps/mplayerc/mplayerc.cpp'
    text = source.read_text(encoding='utf-8-sig')
    start = re.search(r'namespace \{\s+constexpr LPCWSTR FOXICMP_VIDEO_CONTEXT_MENU_KEY', text).start()
    function = text.index('bool SetFoxicMPVideoContextMenuEnabled(bool enabled)', start)
    end = text.index('\n}\n', function) + 3
    fragment = text[start:end]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(PRELUDE+'\n'+fragment+'\n'+EPILOGUE, encoding='utf-8-sig')
    print(hashlib.sha256(fragment.encode()).hexdigest())

if __name__ == '__main__':
    main()
