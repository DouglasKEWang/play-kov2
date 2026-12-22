-- FBA-RR v007 / kov2p VM204XX. Lua 5.1, observer only.
-- Run in the Lua window, or use assert(loadfile("fbarr_probe.lua"))("module").
local P, api = {}, emu or fba
local floor, fmt = math.floor, string.format
local digits = {[0x564EDA]=0, [0x564EE6]=1, [0x564EFE]=3}
local icons = {[0x562982]="0x022A", [0x5629CA]="0x022C"}

local function supported()
    if not (api and api.romname and api.gamename and api.framecount
            and memory and memory.readword and joypad and joypad.get) then
        return nil, "FBA-RR v007 Lua APIs missing"
    end
    if api.romname() ~= "kov2p" or not (api.gamename() or ""):find("VM204XX", 1, true) then
        return nil, "Expected FBA-RR v007 kov2p VM204XX"
    end
    return true
end

-- PGM 68000 logical addresses. readword uses big endian by default.
local function word(offset)
    return memory.readword(0x800000 + offset)
end

local function entry(offset)
    return {word(offset), word(offset+2), word(offset+4), word(offset+6), word(offset+8)}
end

local function signature(e)
    return table.concat(e, "/")
end

local function sprite(e)
    return {x=(e[1]+1024)%2048-1024, y=(e[2]+512)%1024-512,
            w=floor(e[5]%32768/512)*16, h=e[5]%512}
end

local function glyph(queue, offset, icon)
    local e = entry(offset)
    if not queue[signature(e)] then return end
    local s = sprite(e)
    if s.x < 0 or s.x >= 448 or s.y < 0 or s.y >= 224 then return end
    if s.w ~= (icon and 32 or 16) or s.h ~= (icon and 16 or 8)
       or floor(e[3]/256)%32 ~= (icon and 7 or 5) or floor(e[3]/8192)%4 ~= 0 then return end
    return (icon and icons or digits)[(e[3]%128)*65536 + e[4]]
end

local function player(n, body, queue, index)
    local base, bag = 0x13DD4 + 0x406*n, 0x114D4 + 0x12E*n
    local icon = 0x115DA + 0x12E*n
    local id, count = glyph(queue, icon, true), glyph(queue, icon+10)
    local p = {body=body, sprite_index=index, score=word(base+10)*65536 + word(base+12),
               lives_with_current=word(base+4)%256, gauge_full=glyph(queue, 0x15CB8 + n*10),
               hud_item_count=count, item_candidates={}}
    for slot=1,8 do
        local a = bag + 4*(slot-1)
        local kind, qty = word(a), floor(word(a+2)/256)
        if floor(kind/256) == 2 and qty > 0 then
            local item = {slot=slot, id=fmt("0x%04X",kind), count=qty}
            table.insert(p.item_candidates, item)
            if item.id == id and qty == count then p.hud_item_id = id end
        end
    end
    return p
end

function P.sample()
    local ok, reason = supported()
    if not ok then return nil, reason end
    local s = {frame=api.framecount(), players={}, keys={}, sprite_count=0}
    for name,value in pairs(joypad.get()) do
        if type(value) == "boolean" and name:match("^P[1-4] ") then s.keys[name] = value end
    end
    local queue, bodies, copies = {}, {}, {}
    for i=0,255 do
        local e = entry(i*10)
        if e[5]%32768 == 0 then break end
        local k = signature(e)
        if queue[k] == nil then queue[k] = i else queue[k] = false end
        s.sprite_count = i+1
    end
    for seat=1,4 do
        local e = entry(0x1574E + 100*(seat-1))
        local k = signature(e)
        bodies[seat], copies[k] = e, (copies[k] or 0)+1
    end
    for seat,e in ipairs(bodies) do
        local k, b = signature(e), sprite(e)
        if copies[k] == 1 and queue[k] and b.w > 0 and b.h > 0 then
            s.players[seat] = player(seat-1, b, queue, queue[k])
        end
    end
    return s
end

function P.format(s)
    local fields, pressed = {"F"..s.frame, "N"..s.sprite_count}, {}
    for seat=1,4 do
        local p = s.players[seat]
        if p then
            local items = {}
            for _,it in ipairs(p.item_candidates) do
                table.insert(items, it.id:sub(3).."x"..it.count)
            end
            table.insert(fields, fmt("P%d %d@%d,%d L%d G%s H%sx%s [%s]",seat,p.score,
                p.body.x,p.body.y,p.lives_with_current,p.gauge_full or "?",
                p.hud_item_id or "?",p.hud_item_count or "?",table.concat(items,",")))
        end
    end
    for key,down in pairs(s.keys) do if down then table.insert(pressed,key) end end
    table.sort(pressed)
    if #pressed > 0 then table.insert(fields, table.concat(pressed,"+")) end
    return table.concat(fields," ")
end

if ... == "module" then return P end

local ok, reason = supported()
if not ok or not api.registerafter then
    print(reason or "Missing emu.registerafter")
    return
end
-- One result every 60 emulated frames, max 60. Leave existing observers alone.
local ticks, left = 0, 60
local function observe()
    ticks = ticks+1
    if (ticks-1)%60 ~= 0 then return end
    local good,s,why = pcall(P.sample)
    if good and s then print(P.format(s)) else print(why or s or "probe stopped") end
    left = left-1
    if not good or not s or left == 0 then api.registerafter(nil) end
end
local previous = api.registerafter(observe)
if previous then
    api.registerafter(previous)
    print("Existing after callback kept. Use module mode.")
else
    print("kov2p VM204XX observer ready (60 samples max)")
end
