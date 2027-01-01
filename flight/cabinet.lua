-- Cabinet interface for Red's 0.289 bsgalac driver and the July cabinet set.
-- No ROM writes. No install tree access except the game MAME has already loaded.
return function(base)
 local m=manager.machine
 assert(emu.romname()=="bsgalac","This interface is only for bsgalac")
 local cpu=m.devices[":maincpu"]
 local ram=cpu.spaces["program"]
 local screen=m.screens[":screen"]
 local function r(n) return ram:read_u8(n) end
 local function w(n) return r(n)*256+r(n+1) end
 local function put(n,v) ram:write_u8(n,v&255) end
 local function word(n,v) put(n,v>>8);put(n+1,v) end
 -- Check the loaded regions, including bytes hidden by the I/O window.
 local code=m.memory.regions[":maincpu"]
 local tiles=m.memory.regions[":tiles"]
 local function check(region,addr,len,expected)
   local value=0xffffffff
   for at=addr,addr+len-1 do
     value=value ~ region:read_u8(at)
     for _=1,8 do
       value=(value>>1) ~ ((value&1)==1 and 0xedb88320 or 0)
     end
   end
   assert((value ~ 0xffffffff)==expected,string.format("Incorrect ROM at %05X",addr))
 end
 check(code,0x4000,0x4000,0x6f074fbb)
 check(code,0x8000,0x4000,0x442e01b4)
 check(code,0xc000,0x4000,0xfa736fe3)
 check(code,0x20000,0x4000,0xbc177e38)
 check(tiles,0,0x2000,0x8a32f9f1)
 local ports=m.ioport.ports
 local fields={}
 for _,port in pairs(ports) do
   for k,f in pairs(port.fields) do fields[(k:gsub("%s"," "))]=f end
 end
 local C,X,Y=fields["Coin 1"],fields["AD Stick X"],fields["AD Stick Y"]
 assert(C and X and Y and fields["Fuel"],"Incorrect arcade driver")
 local cab={screen=screen,mc=m,base=base,r=r,w=w,ports=ports,ready=false,active=false,
   q=0,s=0,wave=0,t=0,age=0,frames=0,clock=0,taps={},credit=false,gameover=false}
 local taps=cab.taps
 local function tap(lo,hi,label,fn)
   taps[#taps+1]=ram:install_write_tap(lo,hi,"flight-"..label,fn)
 end
 local function shade(a,d) return d&0xfc end
 -- Atari stores opacity in the low two bits of the blue plane. Hide only the
 -- inherited instruments and fog, keeping the laserdisc picture unobscured.
 tap(0x2a00,0x2aff,"object-opacity",shade)
 tap(0x2e00,0x2eff,"character-opacity",shade)
 local function clear()
   for a=0,255 do
     put(0x2a00+a,r(0x2a00+a)&252)
     put(0x2e00+a,r(0x2e00+a)&252)
   end
 end
 -- The four trigger wires remain available to the Lua input reader. Keep
 -- them out of menu navigation while a pilot holds a key through a cut.
 taps[#taps+1]=ram:install_read_tap(0x4100,0x4100,"flight-button",function(a,d)
   if r(0x6f)==8 then return d end
   return (d&15)|(cab.press and 0x70 or 0xf0)
 end)
 -- The 6809 recalculates both bytes of the destination on every update.
 -- Accept original addresses unless the flight director supplies a shot.
 local picture
 tap(0xda,0xdb,"picture",function(a,d)
   if a==0xda then
     picture=nil
     if cab.direct and cab.active then
       local q,s=r(0xcb),r(0x6f)
       local t=w(0xd2)-w(0xd4)
       local p=cab.direct(q,s,t,r(0x256))
       if p and p>=60 and p<=20820 then picture=p//1 end
     end
     if picture then return picture>>8 end
   elseif picture then return picture&255 end
 end)
 -- Ignore the unconditional encounter refills that occur even with the
 -- trigger released. Native consumption, wave awards and zero-fuel logic run.
 local award=false
 tap(0xed,0xed,"encounter-fuel",function(a,d)
   -- The 6809 has advanced past the two-byte store at $8E51 in this callback.
   if not award and cab.active and r(0x6f)==8 and cpu.state["PC"].value==0x8e53 then
     local old=r(0xed)
     if d>old then return old end
   end
 end)
 function cab.fuel(raw)
   if raw and cab.s==8 then
     award=true
     put(0xed,math.max(0,math.min(199,raw//1)))
     award=false
   end
   return r(0xed)
 end
 -- Use the cabinet's 6502/POKEY board. $9908 selects one of the two
 -- projectile sounds and $631D is a collision response. $4101 bit 7
 -- is the pending flag. Never displace a request from the game.
 local fxUntil=0
 local impactUntil=nil
 local right=false
 local hush
 local function drain()
   if not impactUntil then return end
   if cab.s~=8 or cab.clock>impactUntil then
     impactUntil=nil
   elseif r(0x4101)&0x80==0 then
     put(0x4298,0x2a)
     impactUntil=nil
   end
 end
 function cab.effects(event)
   if cab.s~=8 or not cab.active then return end
   if event=="impact" then
     impactUntil=cab.clock+5
     drain()
   elseif event=="beam" and not impactUntil and cab.clock>=fxUntil and r(0x4101)&0x80==0 then
     right=not right
     put(0x4298,right and 0x32 or 0x33)
     fxUntil=cab.clock+15
   end
 end
 -- Cover any native attract or game-over audio behind the panels. This
 -- flag belongs only to this emulated machine. Never change user volume.
 function cab.quiet(wanted)
   if wanted and hush==nil then
     hush=m.sound.system_mute;m.sound.system_mute=true
   elseif not wanted and hush~=nil then
     m.sound.system_mute=hush;hush=nil
   end
 end
 function cab.launch(course)
   if cab.active or cab.gameover then return false end
   assert(course>=0 and course<=3)
   cab.request=course
   return true
 end
 local function release()
   C:clear_value();X:clear_value();Y:clear_value();cab.press=false
 end
 local function trim(count)
   if w(0x70)>count then word(0x70,count) end
 end
 function cab.reset(localOnly)
   release()
   fxUntil=0;right=false;impactUntil=nil
   cab.quiet(false)
   cab.active=false;cab.gameover=false;cab.request=nil;cab.credit=false
   cab.clock=0;cab.ready=false;cab.q=-1;cab.s=-1;cab.started=false
   cab.low=false
   cab.resetting=not localOnly
   if not localOnly then m:soft_reset() end
 end
 function cab.sample()
   local last=cab.s
   local s,q,wave=r(0x6f),r(0xcb),r(0x256)
   cab.s=s;cab.q=q;cab.wave=wave;cab.t=w(0xd2)-w(0xd4)
   cab.age=(s==last and cab.age+1 or 0)
   cab.frames=cab.frames+1;cab.clock=cab.clock+1
   drain()
   cab.press=false
   if cab.clock==1 then
     fields["Fuel"].user_value=0
     release()
   end
   if cab.clock==65 then clear() end
   local f=cab.clock
   if f==80 or f==104 then C:set_value(1) elseif f==86 or f==110 then C:clear_value() end
   if f>122 then cab.ready=true end
   if not cab.active then
     if s==22 then
       if cab.ready and cab.request~=nil then trim(4)
       elseif w(0x70)<120 then word(0x70,180) end
     elseif s==2 and cab.ready and cab.request~=nil then
       if cab.age%40>=4 and cab.age%40<=10 then cab.press=true end
     elseif s==3 or s==33 or s==34 then
       cab.active=true;cab.course=cab.request or 0
     end
   end
   if cab.active then
     local age=cab.age
     if s==34 then trim(24)
     elseif s==14 then
       if age==1 then X:set_value(({85,140,195,140})[cab.course+1]);Y:set_value(cab.course==3 and 30 or 66) end
       if age%85>=28 and age%85<=34 then cab.press=true end
     elseif s==32 then trim(20)
     elseif s==16 then trim(29)
     elseif s==8 then
       cab.started=true
       if last~=8 then release() end
       if q==59 or q==12 or q==95 or q==97 then
         Y:set_value(240)
       elseif q==42 or q==43 or q==46 or q==47 or q==89 or q==90 or q==93 or q==94 then
         Y:set_value(220)
       elseif r(0x2e)&2~=0 then
         Y:set_value(cab.low and 16 or 232)
       else
         Y:clear_value()
       end
     elseif s==24 then trim(110)
     elseif s==50 then trim(76)
     elseif s==48 then trim(66)
     elseif s==26 or s==28 or s==30 then
       cab.gameover=true
     end
     if last==14 and s~=14 then release() end
   end
   return s,q,cab.t,wave
 end
 -- Make the textures once and keep them alive until emulation stops.
 function cab.lettering(read)
   local signs=read(function(p) return code:read_u8(0xc000+p) end,
                    function(p) return tiles:read_u8(p) end)
   local letters={}
   for k,mask in pairs(signs) do
     local pair={}
     for size=1,2 do
       local bm=emu.bitmap_argb32(16,24)
       bm:fill(0)
       for i=0,383 do
         local pen=mask:byte(i+1)
         if pen==50 or (pen==49 and size==1) then
           bm:plot(i%16,i//16,0xffffffff)
         end
       end
       pair[size]={bitmap=bm,texture=m.render:texture_alloc(bm)}
     end
     letters[k]=pair
   end
   local glass=screen.container
   return function(k,x,y,w,h,color)
     local pair=assert(letters[k],"Unsupported letter "..k)
     local tx=pair[h>=22 and 2 or 1].texture
     glass:draw_quad(tx,x/704,y/480,(x+w)/704,(y+h)/480,color)
   end
 end
 return cab
end
