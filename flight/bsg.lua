-- Boot from the isolated launcher. A soft reset runs the autoboot file again.
-- Keep the single existing subscriber and its in-session bests on replay.
if BSG_FLIGHT_SESSION then
 local old=BSG_FLIGHT_SESSION
 if old.cab.resetting then old.cab.resetting=false else old.game.home(true) end
 return old
end
local base=os.getenv("BS_BASE") or "."
local function loadModule(name) return dofile(base.."/"..name..".lua") end
local c=loadModule('cabinet')(base)
local F,T=loadModule("film"),loadModule("tracks")
local g=loadModule("sortie")(c,F,T)
local printTile=c.lettering(loadModule("letters"))
local draw=loadModule("hud")(loadModule("glass")(c.screen,printTile),g,c)
local session={cab=c,game=g,read=loadModule("pilot")(c),film=F}
BSG_FLIGHT_SESSION=session
-- An optional, silent, time-limited launcher check. It records the
-- cabinet display on transitions only. Normal play makes no captures.
local check=os.getenv("FLIGHT_CHECK")=="1"
local drawn={}
local function checkpoint()
 local t=g.frames
 local id=g.seq.."-"..g.mode.."-"..g.k
 if g.mode=="menu" then id=id.."-"..g.menu..(g.help and "-help" or "") end
 if g.mode=="boot" or t<60 or drawn[id] then return end
 if g.mode=="flight" and g.age<25 then return end
 drawn[id]=true
 c.screen:snapshot("check/"..id..".png")
 print("CABINET_DISPLAY",id,t,g.input.mouse and "mouse" or "keys",g.hits,g.pulses)
 io.stdout:flush()
end
local function problem(err)
 if session.fault then return end
 session.fault=tostring(err)
 print("FLIGHT_FAIL",session.fault)
 io.stdout:flush()
end
session.pump=emu.add_machine_frame_notifier(function()
 if session.fault then return end
 local ok,err=pcall(function()
   g.tick(session.read())
   if check then checkpoint() end
 end)
 if not ok then problem(err) end
end)
emu.register_frame_done(function()
 if session.fault then
   c.screen:draw_box(0,175,704,295,0xffff7450,0xff07121f)
   c.screen:draw_text('center',201,"Flight stopped. Esc exits to the launcher.",0xffffae60,0)
   c.screen:draw_text('center',242,session.fault:sub(1,82),0xffffffff,0)
   return
 end
 local ok,err=pcall(draw)
 if not ok then problem(err) end
end,"frame")
return session
