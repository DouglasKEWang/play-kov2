-- Standalone Lua 5.1+ regression. No emulator, saved data or game files.
local path = arg[1] or (arg[0]:match("^.*[/\\]") or "").."fbarr_probe.lua"
local bytes, output, reads, frame, after = {}, {}, 0, 7
local title, rom = "Test (VM204XX)", "kov2p"
local env = {
    math=math, string=string, table=table, pairs=pairs, ipairs=ipairs,
    type=type, pcall=pcall, print=function(line) table.insert(output,line) end,
    emu={
        romname=function() return rom end, gamename=function() return title end,
        framecount=function() return frame end,
        registerafter=function(fn) local previous=after after=fn return previous end
    },
    joypad={get=function(...)
        assert(select("#",...) == 0)
        return {["P1 Left"]=true, ["P2 Button 1"]=true, ["P1 Right"]=false, DIP=128, Reset=true}
    end},
    memory={readword=function(a,...)
        assert(select("#",...) == 0 and a%2==0 and a>=0x800000 and a<0x820000)
        reads=reads+1
        return (bytes[a] or 0)*256+(bytes[a+1] or 0)
    end}
}
local function run(mode)
    local chunk
    if setfenv then
        chunk = setfenv(assert(loadfile(path)),env)
    else
        chunk = assert(loadfile(path,"t",env))
    end
    return chunk(mode)
end

local function put(offset,...)
    local a = 0x800000+offset
    for _,v in ipairs({...}) do
        bytes[a],bytes[a+1]=math.floor(v/256),v%256
        a=a+2
    end
end

local function draw(i,offset,...)
    put(i*10,...)
    put(offset,...)
end

local p = run("module")
assert(reads == 0 and after == nil and #output == 0)
draw(0,0x1574E,2040,1022,0,9,0x0840)
draw(1,0x157B2,27,81,0,10,0x0641)
draw(2,0x15CB8,10,24,0x0556,0x4EDA,0x0208)
draw(3,0x15CC2,220,24,0x0556,0x4EE6,0x0208)
draw(4,0x115DA,40,34,0x0756,0x29CA,0x0410)
draw(5,0x115E4,72,34,0x0556,0x4EFE,0x0208)
put(68,0x8000)
put(0x13DDE,1,64)
put(0x141E4,6,0x1234)
put(0x13DD8,0xA502)
put(0x141DE,0xB401)
put(0x114D4,0x022C,0x03EF,0x022B,0x0001,0x032D,0x0100)
put(0x11602+7*4,0x022A,0x03BD)

local s = assert(p.sample())
assert(s.frame==7 and s.sprite_count==6 and not s.players[3] and not s.players[4])
assert(s.keys["P1 Left"] and s.keys["P2 Button 1"] and s.keys["P1 Right"]==false)
assert(s.keys.DIP==nil and s.keys.Reset==nil)
local a,b = s.players[1],s.players[2]
assert(a.score==65600 and a.sprite_index==0 and a.lives_with_current==2)
assert(a.body.x==-8 and a.body.y==-2 and a.body.w==64 and a.body.h==64)
assert(b.score==6*65536+0x1234 and b.body.x==27 and b.lives_with_current==1)
assert(a.gauge_full==0 and b.gauge_full==1)
assert(a.hud_item_count==3 and a.hud_item_id=="0x022C")
assert(#a.item_candidates==1 and a.item_candidates[1].count==3)
assert(b.item_candidates[1].slot==8 and b.item_candidates[1].id=="0x022A")
assert(p.format(s):find("P1 Left+P2 Button 1",1,true))

put(0x114D6,0x02EF)
draw(2,0x15CB8,10,24,0x0556,0x4EF2,0x0208)
a = p.sample().players[1]
assert(not a.hud_item_id and a.hud_item_count==3 and a.gauge_full==nil)
put(0x1574E+200,2040,1022,0,9,0x0840)
assert(not p.sample().players[1])
put(60,27,81,0,10,0x0641)
assert(not p.sample().players[2])
put(8,0x8000)
assert(not next(p.sample().players))
bytes={}
for i=0,255 do put(i*10+8,0x0201) end
assert(p.sample().sprite_count==256)

reads,rom=0,"other"
assert(p.sample()==nil and reads==0)
rom,title="kov2p","Test (VM205XX)"
run()
assert(not after and reads==0)
title="Test (VM204XX)"
local prior = function() end
after=prior
run()
assert(after==prior and reads==0)
after,output,bytes=nil,{},{}
run()
assert(after and reads==0 and #output==1)
for i=1,3541 do
    frame=i
    assert(after)()
    assert(#output==math.floor((i-1)/60)+2)
end
assert(not after and #output==61)
run()
rom,reads="other",0
after()
assert(not after and reads==0)
env.memory=nil
assert(p.sample()==nil)
print("fbarr_probe tests passed (".._VERSION..")")
