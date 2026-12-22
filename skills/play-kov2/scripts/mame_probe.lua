-- Read-only MAME Lua observer for Knights of Valour 2 Plus M204XX.
-- Usage and provenance: references/mame-probe.md. No ROM, input or file writes.
local STRIDE, LIMIT = 6, 1800
local ram, screen, p12, p34, service
local subs = {}

local function stop()
    while #subs > 0 do table.remove(subs):unsubscribe() end
end

-- Each active-low byte holds start, directions and ABC. D and coin are separate.
local function keys(pair, svc, seat)
    local mask = (~pair >> (8 * ((seat - 1) % 2))) & 0xff
    local result = ""
    for bit = 0, 7 do
        if mask & (1 << bit) ~= 0 then
            result = result .. ("SudlrABC"):sub(bit + 1, bit + 1)
        end
    end
    if svc & (0x100 << (seat - 1)) == 0 then result = result .. "D" end
    if svc & (1 << (seat - 1)) == 0 then result = result .. "K" end
    return result
end

-- Lowercase directions keep down ('d') distinct from item use ('D').
local function inputs()
    local first, second, svc = p12:read(), p34:read(), service:read()
    local seats = {}
    for seat = 1, 4 do
        seats[seat] = '"' .. keys(seat <= 2 and first or second, svc, seat) .. '"'
    end
    return table.concat(seats, ",")
end

local function signed(value, sign)
    return (value & (sign - 1)) - (value & sign)
end

-- pgm.cpp and igs023_video.cpp: 256 * 5 words in *source* RAM, before DMA.
-- Coordinates are for individual sprites. They are not actor IDs or hitboxes.
local function sprites()
    local list = {}
    for base = 0x800000, 0x8009f6, 10 do
        local size = ram:read_u16(base + 8) & 0x7fff
        if size == 0 then break end
        local x = signed(ram:read_u16(base), 0x400)
        local y = signed(ram:read_u16(base + 2), 0x200)
        local attr = ram:read_u16(base + 4)
        local shape = ((attr & 0x7f) << 16) | ram:read_u16(base + 6)
        list[#list + 1] = string.format("[%d,%d,%d,%d,%d,%d,%d]", x, y,
            (size >> 9) * 16, size & 511, (attr >> 8) & 31, (attr >> 13) & 3, shape)
    end
    return table.concat(list, ",")
end

local function pixels()
    local samples = {}
    for y = 56, 168, 56 do
        for x = 112, 336, 112 do samples[#samples + 1] = screen:pixel(x, y) end
    end
    return table.concat(samples, ",")
end

local ticks, previous, last_frame = 0
local function sample()
    if manager.machine.system.name ~= "kov2p204" then return stop() end
    local frame = screen.frame_number
    if type(frame) == "function" then frame = screen:frame_number() end
    if last_frame and frame < last_frame then return stop() end
    last_frame = frame
    local state = inputs()
    if ticks % STRIDE == 0 or state ~= previous then
        print(string.format('KOV2 {"frame":%d,"keys":[%s],"pixels":[%s],"sprites":[%s]}',
                            frame, state, pixels(), sprites()))
        previous = state
    end
    ticks = ticks + 1
    if ticks >= LIMIT then stop() end
end

-- Trap setup errors too: a top-level error in MAME's autoboot script can end emulation.
local function attach()
    local machine = assert(manager and manager.machine, "run inside MAME")
    assert(machine.system.name == "kov2p204", "only the kov2p204 driver is supported")
    assert(emu.add_machine_frame_notifier and emu.add_machine_stop_notifier
           and emu.add_machine_reset_notifier,
           "MAME frame, reset and stop notifiers are required")
    local cpu = assert(machine.devices[":maincpu"], "missing PGM main CPU")
    ram = assert(cpu.spaces["program"], "missing program space")
    assert(ram.endianness == "big" and ram.data_width == 16 and ram.shift == 0,
           "unexpected PGM address space")
    screen = assert(machine.screens[":screen"], "missing PGM screen")
    assert(screen.width == 448 and screen.height == 224, "unexpected screen geometry")
    local ports = machine.ioport.ports
    p12 = assert(ports[":P1P2"], "missing P1P2")
    p34 = assert(ports[":P3P4"], "missing P3P4")
    service = assert(ports[":Service"], "missing Service")

    subs[1] = emu.add_machine_stop_notifier(stop)
    subs[2] = emu.add_machine_reset_notifier(stop)
    subs[3] = emu.add_machine_frame_notifier(function()
        local ok, err = pcall(sample)
        if not ok then
            stop()
            print("KOV2 probe stopped: " .. tostring(err))
        end
    end)
end

local ok, err = pcall(attach)
if not ok then
    stop()
    print("KOV2 probe disabled: " .. tostring(err))
end
