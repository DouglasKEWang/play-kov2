// Local, user-bound practice checkpoints. No plaintext state import/export.
#define NOMINMAX
#include <windows.h>
#include <wincrypt.h>
#include <vector>
#include <cstdio>

static bool build_digest(BYTE* digest) {
    WCHAR name[32768];
    DWORD n=GetModuleFileNameW(nullptr,name,32768);
    if (!n || n>=32768) return false;
    FILE* file=_wfopen(name,L"rb");
    if (!file) return false;
    HCRYPTPROV provider=0;
    HCRYPTHASH hash=0;
    bool ok=CryptAcquireContextW(&provider,nullptr,nullptr,PROV_RSA_AES,CRYPT_VERIFYCONTEXT)
         && CryptCreateHash(provider,CALG_SHA_256,0,0,&hash);
    BYTE block[16384];
    size_t size;
    while (ok && (size=std::fread(block,1,sizeof block,file)))
        ok=CryptHashData(hash,block,(DWORD)size,0);
    DWORD length=32;
    ok=ok && !std::ferror(file) && CryptGetHashParam(hash,HP_HASHVAL,digest,&length,0) && length==32;
    if (hash) CryptDestroyHash(hash);
    if (provider) CryptReleaseContext(provider,0);
    std::fclose(file);
    return ok;
}

bool protect_practice(bool seal, std::vector<unsigned char>& bytes) {
    static BYTE digest[32];
    static const bool valid=build_digest(digest);
    if (!valid || bytes.empty()) return false;
    DATA_BLOB input={(DWORD)bytes.size(),bytes.data()}, entropy={32,digest}, output={};
    const DWORD flags=CRYPTPROTECT_UI_FORBIDDEN;
    BOOL ok=seal ? CryptProtectData(&input,L"play-kov2 China 204",&entropy,nullptr,nullptr,flags,&output)
                 : CryptUnprotectData(&input,nullptr,&entropy,nullptr,nullptr,flags,&output);
    if (!ok) return false;
    bytes.assign(output.pbData,output.pbData+output.cbData);
    LocalFree(output.pbData);
    return true;
}
