-- Direct recording playback. This is a new clock, not a CPU emulator.
-- Each row gives the corresponding cue in film.lua, its starting picture
-- within that cue and its length in whole NTSC pictures. Navigation and
-- intermission holds leave enough time to read the original-size lettering.
return function()
 local c={file=true,low=false,s=0,q=0,wave=0}
 local script={}
 local part,age,fuel,drain,spin
 local function cue(number,offset,length,w,state)
   script[#script+1]={number,offset,length,w,state or 8}
 end
 function c.reset()
   script={}
   c.s=0;c.q=0;c.wave=0;c.t=0;c.active=false;c.gameover=false
   c.low=false;c.course=0
   part=1;age=0;fuel=160;drain=0;spin=0
 end
 c.reset()
 function c.launch(course)
   if c.active then return false end
   c.course=course;c.active=true
   spin=84
   cue(14,0,105,0)
   cue(30,0,570,0)       -- gun check, tube, first altitude choice
   cue(32,0,1411,0)      -- two flights, then a turn towards the planet
   cue(34,0,901,0)
   cue(42,0,660,0)       -- steady approach
   if course>0 then
     cue(50,0,138,0,50)
     cue(59,0,345,1)
     cue(77,0,570,1)
     cue(79,0,600,1)
     cue(81,0,540,1)
     cue(83,0,502,1)
     cue(84,0,67,1,44)   -- cut to the rolling approach
     cue(93,0,660,1)
   end
   if course>=2 then
     cue(97,0,138,1,50)
     cue(12,0,345,2)
     cue(30,0,525,2)
     cue(31,0,66,2,44)
     cue(36,0,901,2)
     cue(38,0,602,2)     -- escort and turn
     cue(40,0,660,2)
   end
   cue(51,0,48,math.min(course,2))
   return true
 end
 function c.fuel(raw)
   if raw then fuel=math.max(0,math.min(199,raw//1)) end
   return fuel
 end
 function c.sample()
   if c.active then
     if spin>0 then
       spin=spin-1
     else
       local row=script[part]
       if not row then
         c.gameover=true;c.active=false
       else
         c.q,c.t,c.wave,c.s=row[1],row[2]+age//2,row[4],row[5]
         -- Half-units. Approximate the observed burn intervals, leaving
         -- intermission panels, gun checks and final touchdown unmetered.
         if c.s==8 and c.q~=14 and c.q~=51 and not (c.q==30 and c.wave==0 and c.t<62) then
           local rate=(c.q==30 and c.wave==0) and 54 or (c.low and 45 or 62)
           drain=drain+1
           if drain>=rate then c.fuel(fuel-1);drain=0 end
         end
         age=age+1
         if age>=row[3]*2 then age=0;part=part+1 end
       end
     end
   end
   return c.s,c.q,c.t,c.wave
 end
 return c
end
