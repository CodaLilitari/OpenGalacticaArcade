-- Disc director. All indexes in this file refer to the pilot's existing CHD.
-- Film time is in whole NTSC pictures. Extra time on long head moves is used
-- for the sensor, course and approach instruments.
local F={}
local min,max=math.min,math.max
local function battle(t,v) return 2611+120*(t//30)+30*(v-1)+t%30 end
local function planet(t,v) return 13621+80*(t//10)+10*(v-1)+t%10 end
local function landing(t,v) return 8251+80*(t//10)+10*(v-1)+t%10 end
local function bcd(v) return (v>>4)*10+(v&15) end
function F.readback(c)
 local r=c.r
 return (r(0x4a)&7)*10000+100*bcd(r(0x4b))+bcd(r(0x4c))
end
function F.decode(d)
 local at,width,ways=0,0,0
 if d>=2611 and d<=8250 then at=2611;width=30;ways=4
 elseif d>=8251 and d<=13050 then at=8251;width=10;ways=8
 elseif d>=13621 and d<=20820 then at=13621;width=10;ways=8
 else return 0,0,0 end
 local n=d-at
 return at,n//(width*ways)*width+n%width,(n//width)%ways+1
end
local function pad(t) return 13051+min(106,max(t,0)) end
-- The public interface returns the shot name, local time, slot, requested
-- picture and, for an interactive segment, the base of its interleaved area.
function F.at(q,s,t,w,low,hot)
 local v=low and 3 or 1
 if s~=8 then
   if s==33 or s==34 or s==13 or s==14 or s==5 or s==31 or s==32 or s==15 or s==16 then
     return "arm",0,0,13164
   elseif s==50 or s==49 or s==23 or s==24 or s==9 or s==10 or s==7 then
     if q==12 or q==97 then return "turn",0,0,battle(750,1) end
     return "turn",0,0,13164
   elseif s>=43 and s<=48 then
     if w==1 then return "arrival",0,0,landing(0,low and 3 or 1) end
     return "orbit",0,0,planet(0,v)
   end
   return "hold",0,0,nil
 end
 if t<0 then t=0 end
 if q==14 or q==15 then
   return "test",t,0,13164
 elseif w==0 and (q==30 or q==31 or q==18 or q==19) then
   if t<62 then return "test",105+t,0,13164 end
   if t<336 then return "launch",t-62,0,13164+t-62 end
   return "nav",t-336,0,2611
 elseif q==12 or q==59 or q==16 or q==17 or q==63 or q==64 then
   local f=t+((q==12 or q==59) and 0 or 135)
   if w==2 then return "test2",f,0,battle(750,1) end
   if f<278 then return "launch",f,0,13164+f end
   return "orbit",f-278,0,13621
 elseif q==20 or q==21 or q==32 or q==33 then
   if t>=1358 then return "orbit",t-1358,0,13621 end
   if t>=750 then v=4-v end
   return "space",t,v,battle(t,v+(hot and 1 or 0)),2611
 elseif q==22 or q==23 or q==34 or q==35 or q==24 or q==25 or q==36 or q==37 then
   if t>=816 then return "arrival",t-816,0,landing(0,(w==2 and 0 or 4)+v) end
   return "surface",t,v,planet(t,v+(hot and 1 or 0)),13621
 elseif q==65 or q==66 or q==77 or q==78 then
   return "belt",min(t,569),v,planet(min(t,569),v+(hot and 1 or 0)),13621
 elseif q==67 or q==68 or q==79 or q==80 then
   if t>=246 then return "nav2",t-246,0,2611 end
   return "belt",570+t,v,planet(570+t,v+(hot and 1 or 0)),13621
 elseif q==69 or q==70 or q==81 or q==82 then
   return "sweep",t,v,battle(t,v+(hot and 1 or 0)),2611
 elseif q==71 or q==72 or q==83 or q==84 then
   local n=t+779
   return "flank",n,4-v,battle(n,4-v+(hot and 1 or 0)),2611
 elseif w==2 and (q==30 or q==31 or q==18 or q==19) then
   local n=t+781
   return "pursuit",n,v,battle(n,v+(hot and 1 or 0)),2611
 elseif q==38 or q==39 or q==26 or q==27 then
   if t<152 then return "align",t,0,landing(152,v) end
   if t>=512 then return "turnin",t-512,0,landing(0,4+v) end
   return "escort",t,v,landing(t,v),8251
 elseif q==28 or q==29 or q==40 or q==41 or q==42 or q==43 or q==93 or q==94 or q==89 or q==90 then
   local slot=(w==1 and 0 or 4)+v
   if t<148 and w==0 then return "align",t,0,landing(148,slot) end
   if t>=600 then return "dock",t-600,0,pad(t-600) end
   return "bay",t,slot,landing(t,slot),8251
 elseif q==46 or q==47 then
   return "dock",t,0,pad(t)
 elseif q==51 or q==52 or q==98 or q==99 then
   return "dock",t+60,0,pad(t+60)
 end
 return "hold",0,0,nil
end
return F
