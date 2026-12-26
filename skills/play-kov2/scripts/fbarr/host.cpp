// Headless user-space frontend. Only local parent pipes, disabled IPS and cheats.
#include <vector>
#include <cstring>
#include <cstdlib>
#include "burnint.h"
#include "luaengine.h"
#include <cstdio>
#include <io.h>
#include <fcntl.h>
#include "zlib.h"
using Byte = unsigned char;
using Reader = int (__cdecl *)(unsigned, unsigned, unsigned, Byte *);
int BurnStateCompress(Byte**, int*, int);
int BurnStateDecompress(Byte*, int, int);

// Optional application components are not linked in this host.
bool bDoIpsPatch = false;
void IpsApplyPatches(Byte*, char*) {}
int CheatInit() { return 0; }
void CheatExit() {}
void CheatSearchExit() {}
int CheatApply() { return 0; }
void CpuCheatRegister(int, int) {}
void HiscoreInit() {}
void HiscoreExit() {}
void HiscoreReset() {}
void HiscoreApply() {}
void CallRegisteredLuaMemHook(unsigned int, int, unsigned int, LuaMemHookType) {}

static Reader reader;
static bool active, failed;
static const int width=448, height=224;
static unsigned pixels[width*height];
static short audio[2*1024];
static Byte* pads[40];
static Byte* diag1=nullptr;
static Byte* ramOut;
static bool gotRam;
static unsigned frame;
struct Slot {
    std::vector<Byte> packed;
    std::vector<unsigned> display;
    unsigned frameNo = 0;
};
static Slot slots[32];

static unsigned __cdecl colour(int r,int g,int b,int) {
    return ((r&255)<<16)|((g&255)<<8)|(b&255);
}

static int rom_info(unsigned i,unsigned* length,unsigned* crc) {
    BurnRomInfo ri={};
    if (!length||!crc||BurnDrvGetRomInfo(&ri,i)||!ri.nLen||!ri.nCrc) return 1;
    *length=ri.nLen; *crc=ri.nCrc;
    return 0;
}

static int __cdecl loadRom(Byte* dst,int* written,int index) {
    unsigned n=0,crc=0;
    if (!reader||!dst||rom_info(index,&n,&crc)||reader(index,n,crc,dst)) {
        failed=true; return 1;
    }
    if (written) *written=int(n);
    return 0;
}

static int catalog() {
    if (active || BurnLibInit() || nBurnVer != 0x700) return 1;
    nBurnDrvSelect=0;
    int w=0,h=0;
    BurnDrvGetVisibleSize(&w,&h);
    return !(w==width && h==height && !strcmp(BurnDrvGetTextA(DRV_NAME),"kov2p"));
}

static int boot(Reader callback,int region) {
    if (active || !callback || region<0 || region>5) return 1;
    reader=callback; failed=false;
    nBurnBpp=4;
    nBurnPitch=width*4;
    pBurnDraw=(Byte*)pixels;
    BurnHighCol=colour;
    nBurnSoundRate=44100;
    nBurnSoundLen=735;
    pBurnSoundOut=audio;
    BurnExtLoadRom=loadRom;
    BurnInputInfo input={};
    for (unsigned i=0;!BurnDrvGetInputInfo(&input,i);i++) {
        if (!input.pVal) return 2;
        *input.pVal=0;
        if (i<40) {
            if (input.nType!=BIT_DIGITAL) return 3;
            pads[i]=input.pVal;
        } else if (i==41) {
            if (input.nType!=BIT_DIGITAL || !input.szName || std::strcmp(input.szName,"Diagnostics 1")) return 3;
            diag1=input.pVal;
        }
    }
    BurnDIPInfo dip={};
    for (unsigned i=0;!BurnDrvGetDIPInfo(&dip,i);i++) {
        if (dip.nFlags!=0xff) continue;
        if (BurnDrvGetInputInfo(&input,dip.nInput)||input.nType!=BIT_DIPSWITCH) return 4;
        *input.pVal=(*input.pVal & ~dip.nMask) | (dip.nSetting & dip.nMask);
    }
    // Standard v007 menu choices. BIOS Older and a normal game region.
    if (BurnDrvGetInputInfo(&input,0x2f)||input.nType!=BIT_DIPSWITCH) return 5;
    *input.pVal=0;
    if (BurnDrvGetInputInfo(&input,0x2e)||input.nType!=BIT_DIPSWITCH) return 6;
    *input.pVal=Byte(region);
    for (Byte* pad : pads) if (!pad) return 7;
    if (BurnDrvInit()||failed) return 7;
    nBurnSoundLen=(nBurnSoundRate*100 + nBurnFPS/2)/nBurnFPS;
    if (nBurnSoundLen<=0||nBurnSoundLen>1024) return 8;
    BurnRecalcPal();
    nCurrentFrame=frame=0;
    active=true;
    return 0;
}

static int step(unsigned count,unsigned p1,unsigned p2,unsigned p3,unsigned p4) {
    if (!active||count>36000||frame+count<frame||((p1|p2|p3|p4)&~1023u)) return 1;
    const unsigned mask[]={p1,p2,p3,p4};
    for (int k=0;k<4;k++) {
        unsigned m=mask[k];
        if ((m&12)==12||(m&48)==48) return 2;
    }
    for (unsigned f=0;f<count;f++) {
        for (unsigned k=0;k<40;k++) *pads[k]=(mask[k/10]>>(k%10))&1;
        nCurrentFrame=++frame;
        if (BurnDrvFrame()||failed) return 3;
    }
    return 0;
}

// Pulse the driver's normal test button. No memory or DIP editing.
static int diagnostics(unsigned count) {
    if (!active || !diag1 || !count || count>30) return 1;
    *diag1=1;
    int rc=step(count,0,0,0,0);
    *diag1=0;
    return rc;
}

static int fps100() { return nBurnFPS; }
static int screen(Byte* out, unsigned len) {
    if (!active||!out||len!=sizeof pixels) return 1;
    memcpy(out,pixels,sizeof pixels);
    return 0;
}

static int __cdecl peek(BurnArea* area) {
    if (area && area->Data && area->szName && !strcmp(area->szName,"68K RAM") &&
        area->nAddress==0x800000 && area->nLen==0x20000 && ramOut) {
        // Present bytes in game CPU order. v007 uses a word-swapped 68K host buffer.
        const Byte* src=(const Byte*)area->Data;
        for (unsigned i=0;i<area->nLen;i++) ramOut[i]=src[i^1];
        gotRam=true;
    }
    return 0;
}
static int workram(Byte* out,unsigned len) {
    if (!active||!out||len!=0x20000) return 1;
    auto old=BurnAcb; ramOut=out; gotRam=false;
    BurnAcb=peek;
    BurnAreaScan(ACB_NVRAM|ACB_READ,nullptr);
    BurnAcb=old; ramOut=nullptr;
    return !gotRam;
}

// Between frames, sample the combatants through the driver's normal 68000 bus.
// Field selection and bounds are fixed. The parent cannot specify bus addresses.
static int combat(Byte* out, unsigned len) {
    if (!active || !out || len!=12*7*sizeof(unsigned) || SekGetActive()>0) return 1;
    // SekScan deselects the single CPU on a save or restore. Reattach its bus
    // just as the next frame would, without executing a guest instruction.
    const bool detached=SekGetActive()<0;
    if (detached) SekOpen(0);
    unsigned rows[12][7]={};
    for (unsigned n=0; n<12; ++n) {
        const unsigned base=0xd07000+0x400*n;
        auto role = [](unsigned at) -> unsigned {
            const unsigned pointer=SekReadLong(at);
            if (pointer<0x200000 || pointer>=0x4fffff) return 255;
            const unsigned id=SekReadByte(pointer+1);
            return id<100 ? id : 255;
        };
        const unsigned id=role(base+0x54);
        rows[n][0]=id;
        if (id==255) continue;
        rows[n][1]=role(base+0x58);
        rows[n][2]=SekReadWord(base+0x6c);
        // Only channels observed in this driver: ice, fire, lightning and the
        // explosive hit of the Wu Yu fan. Keep an actual zero and skip other bytes.
        for (unsigned i=0; i<3; ++i) rows[n][3+i]=SekReadByte(0x21605b+6*id+i);
        rows[n][6]=SekReadByte(0x21605f+6*id);
    }
    if (detached) SekClose();
    std::memcpy(out,rows,len);
    return 0;
}

// Read-only observations for the 204 team. No caller-selected addresses.
// Slots can outlive the sprites. Consumers also check the room, role and HP.
static int motion(Byte* out, unsigned len, bool party=false) {
    const unsigned count = party ? 12 : 3;
    if (!active || len!=count*5*sizeof(unsigned) || SekGetActive()>0) return 1;
    const bool detached=SekGetActive()<0;
    if (detached) SekOpen(0);
    const unsigned slots[]={28,36,37};
    unsigned rows[12][5]={};
    for (unsigned n=0; n<count; ++n) {
        const unsigned slot = party ? 28+n : slots[n];
        const unsigned base=0xd00000+slot*0x400;
        rows[n][0]=SekReadWord(base+0x20);
        rows[n][1]=SekReadWord(base+0x22);
        rows[n][2]=SekReadWord(base+0x24);
        rows[n][3]=SekReadWord(base+0x50);
        // Only export the six observed Xiahou Dun animation groups.
        if (slot < 36) {
            const unsigned labels[]={0x2490c8,0x248e88,0x249acc,0x2497c4,0x249978,0x248ec8};
            const unsigned seq=SekReadLong(base+0x2c);
            for (unsigned j=0;j<6;++j) if (seq==labels[j]) rows[n][4]=1+j;
        }
    }
    if (detached) SekClose();
    std::memcpy(out,rows,len);
    return 0;
}

// M204. Return fixed gameplay coefficients only. No caller-selected memory or writes.
// Include the keys. Combat role IDs differ from the character IDs in the HUD.
static int defense(Byte* out, unsigned& len) {
    if (!active || !out || SekGetActive()>0) return 1;
    static const Byte playable[]={0,1,2,3,4,5,6,8,9,11,12,13,14,15,16,17,19,20};
    static const Byte foes[]={29,26,32,41,30,39,31,24,22,42,45,43,35,36,38,37,9,64,44,40,46};
    const bool detached=SekGetActive()<0;
    if (detached) SekOpen(0);
    len=0;
    for (unsigned id=0x69; id<=0x7b; ++id) {
        out[len++]=Byte(id);
        for (unsigned k=0; k<3; ++k)
            out[len++]=SekReadByte(0x215db6+4*id+k);
    }
    for (Byte id:playable) out[len++]=id;
    for (Byte foe:foes) {
        out[len++]=foe;
        for (Byte id:playable) out[len++]=SekReadByte(0x211cd2+100*foe+id);
    }
    if (detached) SekClose();
    return 0;
}

// M204 initial and collectible weapons. The caller cannot choose addresses.
static int weapon_factors(Byte* out, unsigned& len) {
    if (!active || !out || SekGetActive()>0) return 1;
    static const Byte keys[]={
        0x3d,0x3e,0x3f,0x40,0x41,0x42,0x43,0x44,0x45,0x46,0x47,0x48,0x49,0x4a,0x4b,
        0x4c,0x4d,0x4e,0x4f,0x50,0x51,0x52,0x53,0x54,0x55,0x59,0x5c,0x5d,0x61,0x62
    };
    const bool detached=SekGetActive()<0;
    if (detached) SekOpen(0);
    len=0;
    for (Byte id:keys) {
        out[len++]=id;
        out[len++]=SekReadByte(0x2162ac+id);
    }
    if (detached) SekClose();
    return 0;
}

// Standard native slots stay in this process. Optional private practice files
// use the same complete slots, bound to the local user and the host build.
static int save_slot(unsigned id) {
    if (!active||id>=32) return 1;
    Byte* packed=nullptr;
    int n=0;
    auto old=BurnAcb;
    int rc=BurnStateCompress(&packed,&n,1);
    BurnAcb=old;
    if (rc||!packed||n<=0) { free(packed);return 2; }
    Slot& s=slots[id];
    s.packed.assign(packed,packed+n);
    free(packed);
    s.display.assign(pixels,pixels+width*height);
    s.frameNo=frame;
    return 0;
}
static int load_slot(unsigned id) {
    if (!active||id>=32||slots[id].packed.empty()) return 1;
    Slot& s=slots[id];
    auto old=BurnAcb;
    int rc=BurnStateDecompress(s.packed.data(),(int)s.packed.size(),1);
    BurnAcb=old;
    if (rc) return 2;
    memcpy(pixels,s.display.data(),sizeof pixels);
    nCurrentFrame=frame=s.frameNo;
    BurnRecalcPal();
    return 0;
}
static void shutdown_core() {
    if (active) BurnDrvExit();
    BurnLibExit();
    active=false; reader=nullptr;
    for(auto& slot:slots) slot=Slot();
}

bool protect_practice(bool seal, std::vector<Byte>& bytes);
static const unsigned stateLimit = 8u*1024*1024;
static int export_practice(std::vector<Byte>& packet) {
    // Slot 31 is also available to callers. Don't disturb their in-process copy.
    Slot saved;
    std::swap(saved, slots[31]);
    int rc=save_slot(31);
    std::swap(saved, slots[31]);
    if (rc || saved.packed.size()>stateLimit-sizeof pixels-4096) return 3;
    unsigned header[]={0x3150474B,frame,(unsigned)saved.packed.size()};
    packet.resize(sizeof header + sizeof pixels + saved.packed.size());
    memcpy(packet.data(),header,sizeof header);
    memcpy(packet.data()+sizeof header,pixels,sizeof pixels);
    memcpy(packet.data()+sizeof header+sizeof pixels,saved.packed.data(),saved.packed.size());
    return protect_practice(true,packet) && packet.size()<=stateLimit ? 0 : 4;
}

static int restore_practice(std::vector<Byte>& packet) {
    unsigned header[3];
    if (!protect_practice(false,packet) || packet.size()<=sizeof header+sizeof pixels) return 4;
    memcpy(header,packet.data(),sizeof header);
    if (header[0]!=0x3150474B || header[2]!=packet.size()-sizeof header-sizeof pixels) return 5;
    Slot saved;
    saved.frameNo=header[1];
    saved.display.resize(width*height);
    memcpy(saved.display.data(),packet.data()+sizeof header,sizeof pixels);
    saved.packed.assign(packet.begin()+sizeof header+sizeof pixels,packet.end());
    std::swap(saved,slots[31]);
    int rc=load_slot(31);
    std::swap(saved,slots[31]);
    return rc;
}

// Local binary pipe. All integers are little-endian 32-bit, without struct padding.
static_assert(sizeof(unsigned)==4,"Requires a 32-bit unsigned int.");
static std::vector<Byte> data[0x83];
static bool served[0x83];
static int __cdecl supply(unsigned i,unsigned n,unsigned crc,Byte* dst) {
    if (i>=0x83 || !dst || data[i].size()!=n || crc32(0,data[i].data(),n)!=crc) return 1;
    std::memcpy(dst,data[i].data(),n);
    served[i]=true;
    return 0;
}
static bool put(const void* in,size_t n) {
    return !n || std::fwrite(in,1,n,stdout)==n;
}
static bool get(void* out,size_t n) {
    return std::fread(out,1,n,stdin)==n;
}
// Responses are (status, current frame, byte count) followed by a fixed-size payload.
static bool result(unsigned rc,const void* payload=nullptr,unsigned n=0) {
    unsigned reply[]={rc,frame,rc?0:n};
    return put(reply,sizeof reply) && (rc || put(payload,n)) && !std::fflush(stdout);
}
int main() {
    if (_isatty(_fileno(stdin)) || _isatty(_fileno(stdout))) return 9;
    _setmode(_fileno(stdin),_O_BINARY);
    _setmode(_fileno(stdout),_O_BINARY);
    if (catalog()) return 10;
    const unsigned sections[]={0,1,2,3,4,5,6,7,8,9,10,11,0x80,0x81,0x82};
    if (!put("PGM007A\n",8)) return 11;
    for (unsigned i:sections) {
        unsigned entry[]={i,0,0};
        if (rom_info(i,entry+1,entry+2) || entry[1]>0x800000 || !put(entry,sizeof entry)) return 12;
    }
    if (std::fflush(stdout)) return 13;
    unsigned region=0;
    if (!get(&region,4) || region>5) return 14;
    for (unsigned i:sections) {
        unsigned len=0,crc=0;
        if (rom_info(i,&len,&crc)) return 15;
        data[i].resize(len);
        if (!get(data[i].data(),len) || crc32(0,data[i].data(),len)!=crc) return 16;
    }
    int rc=boot(supply,int(region));
    for (unsigned i:sections) {
        if (!served[i]) rc=9;
        std::vector<Byte>().swap(data[i]);
    }
    unsigned rate=fps100();
    if (!result(rc,&rate,4) || rc) return 17;
    std::vector<Byte> buf(sizeof pixels);
    unsigned cmd[6];
    while (get(cmd,sizeof cmd)) {
        unsigned n=0;
        switch (cmd[0]) {
            case 0: shutdown_core(); return 0;
            case 1: rc=step(cmd[1],cmd[2],cmd[3],cmd[4],cmd[5]);break;
            case 2: n=sizeof pixels;rc=screen(buf.data(),n);break;
            case 3: n=0x20000;rc=workram(buf.data(),n);break;
            case 4: rc=save_slot(cmd[1]);break;
            case 5: rc=load_slot(cmd[1]);break;
            case 6: rc=diagnostics(cmd[1]);break;
            case 7: {
                // One complete China 204 frame. Keep stdout binary and leave audio devices to the client.
                if (nBurnSoundLen!=735 || fps100()!=6000) {rc=8; break;}
                rc=step(1,cmd[1],cmd[2],cmd[3],cmd[4]);
                if (rc) break;
                const unsigned bytes=735*2*sizeof(short);
                unsigned header[]={0,frame,unsigned(sizeof pixels)+bytes};
                if (!put(header,sizeof header) || !put(pixels,sizeof pixels) ||
                    !put(audio,bytes) || std::fflush(stdout)) return 18;
                continue;
            }
            case 20: n=12*7*sizeof(unsigned);rc=combat(buf.data(),n);break;
            case 21: rc=defense(buf.data(),n);break;
            case 22: rc=weapon_factors(buf.data(),n);break;
            case 23: n=3*5*sizeof(unsigned);rc=motion(buf.data(),n);break;
            case 26: n=12*5*sizeof(unsigned);rc=motion(buf.data(),n,true);break;
            case 24: {
                std::vector<Byte> packet;
                rc=region ? 6 : export_practice(packet);
                if (!result(rc,packet.data(),(unsigned)packet.size())) return 19;
                continue;
            }
            case 25: {
                if (!cmd[1] || cmd[1]>stateLimit) return 20;
                std::vector<Byte> packet(cmd[1]);
                if (!get(packet.data(),packet.size())) return 21;
                rc=region ? 6 : restore_practice(packet);
                break;
            }
            default: rc=99;
        }
        if (!result(rc,buf.data(),n)) break;
    }
    shutdown_core();
    return 0;
}
