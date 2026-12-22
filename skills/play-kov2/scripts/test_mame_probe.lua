-- Standalone Lua 5.3+ simulation. No emulator or game files required.
local path = assert(arg[1], "pass the path to mame_probe.lua")
local function setup()
    local t = {lines={}, regs={0xffff,0xffff,0xffff}, words={}, reads=0, clock=0}
    local ports = {}
    for i, tag in ipairs({":P1P2", ":P3P4", ":Service"}) do
        ports[tag] = {read=function() return t.regs[i] end}
    end
    t.ram = {endianness="big", data_width=16, shift=0, read_u16=function(_, addr)
        assert(addr >= 0x800000 and addr <= 0x8009fe and addr % 2 == 0)
        t.reads = t.reads + 1
        return t.words[(addr - 0x800000) // 2 + 1] or 0
    end}
    t.screen = {width=448, height=224, frame_number=0, pixel=function(_, x, y)
        assert(x >= 0 and x < 448 and y >= 0 and y < 224)
        return x + 1000 * y
    end}
    t.machine = {system={name="kov2p204"}, devices={[":maincpu"]={spaces={program=t.ram}}},
                 screens={[":screen"]=t.screen}, ioport={ports=ports}}
    local function hook(name)
        return function(fn)
            t[name] = fn
            return {unsubscribe=function() t[name] = nil end}
        end
    end
    -- Expose only the APIs needed for this read-only probe.
    local env = {assert=assert, type=type, tostring=tostring, pcall=pcall, string=string,
                 table=table, print=function(row) t.lines[#t.lines+1] = row end,
                 manager={machine=t.machine}, emu={add_machine_frame_notifier=hook("tick"),
                 add_machine_stop_notifier=hook("close"), add_machine_reset_notifier=hook("reset")}}
    t.run = assert(loadfile(path, "t", env))
    function t:step()
        self.clock = self.clock + 1
        if type(self.screen.frame_number) == "number" then self.screen.frame_number = self.clock end
        self.tick()
    end
    return t
end

local function check(ok, ...)
    if not ok then error(tostring((...)), 2) end
end

for _, change in ipairs({
    function(t) t.machine.system.name = "kov2p" end,
    function(t) t.ram.endianness = "little" end,
    function(t) t.ram.data_width = 32 end,
    function(t) t.ram.shift = 1 end,
    function(t) t.machine.ioport.ports[":P3P4"] = nil end,
    function(t) t.screen.width = 320 end,
}) do
    local t = setup()
    change(t)
    assert(pcall(t.run) and not t.tick and t.reads == 0)
    assert(t.lines[1]:match("^KOV2 probe disabled:"))
end

local t = setup()
t.words = {0xffff,0xf200,0x3a02,3,0x8201, 1023,511,0xffff,0xffff,0xffff, 1,1,1,1,0x8000}
t.run()
t:step()
local expected = 'KOV2 {"frame":1,"keys":["","","",""],"pixels":[56112,56224,56336,112112,112224,112336,168112,168224,168336],"sprites":[[-1,-512,16,1,26,1,131075],[1023,511,1008,511,31,3,8388607]]}'
check(t.lines[1] == expected and t.reads == 11, t.lines[1])
for _ = 1,5 do t:step() end
assert(#t.lines == 1 and t.reads == 11)
t:step()
assert(#t.lines == 2 and t.reads == 22)
t.regs = {0x9fdf,0xffbf,0xfbfe}
t:step()
check(t.lines[3]:find('"keys":["AK","AB","BD",""]', 1, true), t.lines[3])
t.regs = {0xffff,0xffff,0xffff}
t:step()
assert(#t.lines == 4 and t.lines[4]:find('"keys":["","","",""]', 1, true))
t.close()
assert(not t.tick and not t.close and not t.reset)
local reset = setup()
reset.run()
reset.reset()
assert(not reset.tick and not reset.close and not reset.reset)

for seat = 1,4 do
    local u = setup()
    u.screen.frame_number = function() return u.clock end
    u.run()
    for bits = 0,1023 do
        local pair = seat <= 2 and 1 or 2
        local shift = seat % 2 == 1 and 0 or 8
        u.regs[pair] = 0xffff - ((bits % 256) << shift)
        u.regs[3] = 0xffff - (((bits // 256) % 2) << (seat+7)) - ((bits // 512) << (seat-1))
        u:step()
        local pressed = ""
        for bit, name in ipairs({"S","u","d","l","r","A","B","C","D","K"}) do
            if bits // 2^(bit-1) % 2 == 1 then pressed = pressed .. name end
        end
        local keys = {'""','""','""','""'}
        keys[seat] = '"' .. pressed .. '"'
        local match = '"keys":[' .. table.concat(keys, ",") .. ']'
        check(u.lines[bits+1]:find(match, 1, true), u.lines[bits+1])
    end
    for _ = 1025,1800 do u:step() end
    assert(not u.tick and not u.close)
end

local v = setup()
for i = 1,1280 do v.words[i] = 1 end
v.run()
v:step()
assert(v.reads == 1280 and v.tick)
v.machine.system.name = "other"
v:step()
assert(not v.tick and v.reads == 1280)
local w = setup()
w.run()
w:step()
w.clock = -1
w:step()
assert(not w.tick and #w.lines == 1)
local z = setup()
z.run()
z.ram.read_u16 = function() error("simulation fault") end
z:step()
assert(not z.tick and z.lines[1]:match("^KOV2 probe stopped:"))
print("PASS: M204 guards, 4096 seat states, concurrent P1/P2/P3, sprite bounds, pixel grid, limits and stop paths")
