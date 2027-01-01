-- Flight rules for a reversible interpretation of the unfinished kit.
-- The machine still advances the mission, wave, fuel counter and laserdisc.
-- The logbook and hit decisions below belong to the add-on alone.
return function(c,F,T)
 local clamp=function(x,a,b) return math.min(b,math.max(a,x)) end
 local floor,abs,min,max=math.floor,math.abs,math.min,math.max
 local game={best={[0]=0,0,0,0},names={[0]="VPR","VPR","VPR","VPR"},menu=0,seq=0}
 local g=game
 local function note(kind,...)
   if g.onEvent then g.onEvent(kind,...) end
 end
 local function message(text,tone,duration)
   g.flash=text;g.tone=tone;g.untilFrame=g.frames+(duration or 38)
 end
 local function refresh()
   g.seq=g.seq+1;g.frames=0;g.mode="menu";g.input={};g.last={};g.cool=0
   g.x=352;g.y=240;g.hits=0;g.chances=0;g.score=0;g.misses=0;g.pulses=0
   g.combo=0;g.longest=0;g.boost=0;g.wait=0;g.boosts=0
   g.course=g.menu;g.total=1;g.wave=0;g.fuel=160;g.earned=0
   g.secured=0;g.gates=0;g.acquired=0;g.progress=0;g.rolls=0
   g.events={};g.burn=0;g.flash=nil;g.beam=nil;g.lock=nil;g.target=nil
   g.k="hold";g.f=0;g.age=0;g.shake=0;g.debrief=nil;g.help=false;g.restart=0
   g.busy=false;g.low=false;c.low=false;g.armed=nil;g.results={};g.trace=nil
   g.cal=0;g.ready=false;g.cursor=false;g.dist=0;g.ended=nil;g.docked=false
   g.hand=false;g.pending=nil;g.routeBonus=0;g.won=false;g.roll=0
   g.initials=nil;g.letter=0;g.scores=false;g.idle=0;g.saved=false;g.mouseRow=0
 end
 refresh()
 function g.home(localOnly)
   refresh()
   c.reset(localOnly)
 end
 function g.start(course)
   if c.launch(course) then
     g.course=course;g.menu=course;g.total=min(course+1,3);g.mode="boot";g.help=false
     note("COURSE",course);return true
   end
 end
 function g.finish(won,why)
   if g.ended then return end
   g.ended=g.frames;g.mode="record";g.won=won;g.reason=why;g.target=nil
   g.prior=g.best[g.course] or 0
   g.best[g.course]=max(g.prior,g.score)
   if g.score>g.prior then g.names[g.course]="VPR" end
   note("RESULT",won,why,g.score,g.hits,g.misses,g.gates,g.secured,c.fuel(),c.wave,c.q)
 end
 local function changes(amount)
   local old=c.fuel()
   if old>0 and not g.ended then
     local new=c.fuel(old+amount)
     g.earned=g.earned+max(0,new-old)
     g.fuel=new
   end
 end
 local function near(x,y,rx,ry)
   local a=(g.x-x)/rx;local b=(g.y-y)/ry
   return a*a+b*b<=1
 end
 local function sight(x,y,rx,ry,typ,pre,progress)
   local target={x=x,y=y,rx=rx,ry=ry,kind=typ,early=pre,progress=progress}
   target.touch=near(x,y,rx,ry)
   g.target=target;return target
 end
 local function beam(x,y,hit)
   if g.beam and g.beam.at==g.frames then return end
   g.beam={at=g.frames,x=x,y=y,hit=hit};g.pulses=g.pulses+1
   if c.effects then c.effects("beam") end
   g.cool=10
 end
 local function hitcheck(u,a)
   if u.fire and g.cool<=0 and not a.early then
     if a.touch then beam(a.x,a.y,true);return true end
     beam(g.x,g.y,false)
   end
 end
 local function lose(tag)
   g.combo=0;g.misses=g.misses+1;g.shake=12
   changes(-8)
   message("RAIDER ESCAPED   FUEL LOST","red",37)
   note("MISS",tag,g.f,c.fuel())
 end
 local function win(tag,track,off)
   g.hits=g.hits+1;g.combo=g.combo+1;g.longest=max(g.longest,g.combo)
   local pts=1000+min(6,g.combo-1)*250
   g.score=g.score+pts;changes(8)
   g.lock={name=g.k,wave=g.wave,first=track[2]+off,last=track[3]+off,variant=g.slot,track=track,offset=off,points=pts}
   g.wait=max(0,g.wait-65)
   message("ON TARGET","sea",min(27,max(6,(track[2]+off-g.f)*2)))
   note("LOCK",tag,g.f,g.x//1,g.y//1,g.target.x//1,g.target.y//1,c.fuel())
 end
 local function activehit(k,n,v,w)
   local h=g.lock
   return h and h.name==k and h.wave==w and h.variant==v and n>=h.first and n<=h.last
 end
 function c.direct(q,s,t,w)
   local k,f,v,d,area=F.at(q,s,t,w,c.low,false)
   if not area then return d end
   -- The player needs one picture of lead at a strip boundary. Otherwise
   -- the first field can include a different take (two bays at once).
   -- Only change the seek request, never the shot clock or scoring window.
   local width=area==2611 and 30 or 10
   if (d-area)%width==width-1 then
     local nk,nf,nv,nd,narea=F.at(q,s,t+1,w,c.low,false)
     if narea==area and nf==f+1 then
       k,f,v,d=nk,nf,nv,nd
     elseif k=="belt" and f==569 then
       f=f+1;d=d+71
     else
       d=d-1
     end
   end
   if activehit(k,f,v,w) then return d+width end
   return d
 end
 local function earn(amount,points,text)
   g.score=g.score+points;changes(amount);message(text,"sea",44)
 end
 local function drill(u,f,n,x,y)
   if f<0 or f>67 then return end
   local key="drill"..g.wave.."/"..g.k.."/"..n
   if g.events[key] then return end
   x=x+math.sin(f*0.062)*27
   y=y-math.cos(f*0.062)*18
   local a=sight(x,y,55,48,"cal",false,1-f/68)
   if hitcheck(u,a) then
     g.events[key]=true;g.cal=g.cal+1;g.target=nil
     earn(2,250,"GUN CHECK    250")
     note("CAL",key,g.f)
   end
 end
 -- A software decoder can choose a take at the exact displayed picture.
 -- The physical player path above also compensates for the seek latency.
 function g.picture()
   if not g.d then return nil end
   if not g.area then return g.d end
   local f=max(0,g.f-2)
   local width=g.area==2611 and 30 or 10
   local stride=g.area==2611 and 120 or 80
   -- The space cue swaps the two approaches at picture 750. The two
   -- pictures still on the monitor must finish on the outgoing take.
   local slot=g.slot
   if g.k=="space" and g.f>=750 and f<750 then slot=4-slot end
   local hit=activehit(g.k,f,slot,g.wave)
   return g.area+stride*(f//width)+width*(slot-1+(hit and 1 or 0))+f%width
 end
 local function guns(u)
   local group,offset=T.lines(g.area,g.slot,g.f)
   if not group then return end
   local t=g.f-offset
   local seen=g.seen
   local ready=seen==g.area and abs(g.seenTime-g.f)<=6
   -- Screen captures identify a median picture age of two behind the clock.
   -- At most one odd/even transition can be pending within a matched piece.
   local onfilm=c.file and g.seenTime or (ready and clamp(g.seenTime-1,g.f-4,g.f-1) or g.f-2)
   local active=t-2
   local aim=g.lock
   if aim and aim.name==g.k and aim.wave==g.wave then
     if g.f<aim.first+2 then
       local x,y=T.aim(aim.track,onfilm,aim.offset)
       sight(x,y,29,23,"tracking",false,0)
       if u.fire and g.cool<=0 then beam(x,y,true) end
       return
     elseif not aim.impact then
       aim.impact=true
       if c.effects then c.effects("impact") end
       message(string.format("DIRECT HIT    %d",aim.points),"sea",32)
     end
   end
   local head=nil
   for id,r in ipairs(group) do
     local valid=true
     if g.k=="surface" and id==1 then valid=false end
     if g.k=="sweep" and id>5 then valid=false end
     if g.k=="flank" and id>4 then valid=false end
     if g.k=="pursuit" and id>5 then valid=false end
     if valid then
       local key=g.wave.."/"..g.k.."/"..offset.."/"..id
       local obj=g.events[key]
       if obj and obj.live and active>r[2] then
         obj.live=false;lose(key)
       end
       if active>=r[1]-27 and active<=r[2] and not (obj and not obj.live) then
         local pending=active<r[1]
         if not pending and ready and not obj then
           obj={live=true};g.events[key]=obj;g.chances=g.chances+1
           note("PASS",key,g.f,g.slot,g.seenTime)
         end
         if not pending and ready and obj and obj.live then
           local x,y=T.aim(r,onfilm,offset)
           local wide=(g.boost>0 and 1.68 or 1)*(g.course==3 and .79 or 1)
           local a=sight(x,y,(g.course==0 and 68 or 61)*wide,(g.course==0 and 55 or 50)*wide,"raider",false,clamp((r[2]-active+1)/(r[2]-r[1]+1),0,1))
           if hitcheck(u,a) then
             obj.live=false;obj.hit=true;win(key,r,offset)
             g.target=nil
           end
           return
         elseif pending and not head then
           local x,y=T.aim(r,r[1]+offset+min(9,(r[2]-r[1])//3),offset)
           head={x=clamp(x,56,648),y=clamp(y,75,400),rem=r[1]-active}
         end
       end
     end
   end
   if head then sight(head.x,head.y,30,25,"lead",true,head.rem/27) end
   if u.fire and not g.last.fire and g.cool<=0 then beam(g.x,g.y,false) end
 end
 local function docking()
   local escort=g.k=="escort"
   local path=T.gates[g.slot]
   local f=g.f-2
   local x,y=T.point(path,f)
   local n=escort and 4 or 5
   g.lockx=x;g.locky=y;g.step=nil
   for j=1,n do
     local z=T.checks[j]
     if f>=z[1] and f<=z[2] then
       g.step=j
       if not g.results[j] then
         local rx=(g.boost>0 and 103 or (g.course==0 and 72 or (g.course==3 and 55 or 65)))
         local gate=sight(x,y,rx,rx*.81,"gate",false,(z[2]-f+1)/(z[2]-z[1]+1))
         if gate.touch and g.seen==8251 and abs(g.seenTime-g.f)<=7 then
           g.progress=min(14,g.progress+1)
         else g.progress=max(0,g.progress-1) end
         if g.progress==14 then
           g.results[j]=true;g.acquired=g.acquired+1;g.gates=g.gates+1
           earn(8,500,"ON COURSE    500");g.target=nil
           note("GATE",g.k,j,g.f,g.acquired,c.fuel())
         end
       end
     elseif f>z[2] and g.results[j]==nil then
       g.results[j]=false;note("SKIP",g.k,j,g.f)
     end
   end
   if not g.step then g.progress=0 end
   if (not g.step or g.results[g.step]) and f>=154 and f<580 then
     sight(x,y,40,32,"guide",true,0)
   end
   if not escort and f>=583 and not g.docked then
     if g.acquired<3 then
       g.finish(false,"DOCKING FAILED")
     else
       g.docked=true;g.secured=g.secured+1;g.score=g.score+2500
       if c.low then g.score=g.score+2500;g.routeBonus=g.routeBonus+2500 end
       changes(24);note("DOCKED",g.wave,g.acquired,c.fuel())
     end
   end
 end
 -- A trigger press only counts once, even when held through a screen change.
 local function edge(v,last)
   if v>.45 and (last or 0)<=.45 then return 1 end
   if v<-.45 and (last or 0)>=-.45 then return -1 end
   return 0
 end
 local function enter(u,last,tapped)
   local col,row=g.letter%9,g.letter//9
   col=(col+edge(u.x,last.x))%9
   row=(row+edge(u.y,last.y))%3
   if u.mouse then
     g.ix=clamp(g.ix+u.dx,0,539)
     g.iy=clamp(g.iy+u.dy,0,149)
     if u.dx~=0 or u.dy~=0 then col=g.ix//60;row=g.iy//50 end
   end
   g.letter=row*9+col
   if u.boost and not last.boost then g.initials=g.initials:sub(1,-2) end
   if tapped then
     if g.letter==26 then g.initials=g.initials:sub(1,-2)
     else g.initials=g.initials..string.char(65+g.letter) end
     if #g.initials==3 then
       g.names[g.course]=g.initials;g.initials=nil;g.saved=true;g.ended=g.frames
     end
   end
 end
 local function tick(u)
   local s,q,t,w=c.sample()
   if c.quiet then c.quiet(g.mode=="menu" or g.mode=="record") end
   g.frames=g.frames+1
   local last=g.input
   g.last=last;g.input=u
   local choose=u.fire or u.ok
   local tapped=choose and not (last.fire or last.ok)
   if not choose then g.ready=true end
   if u.reset then g.restart=g.restart+1 else g.restart=0 end
   if g.restart>=45 then g.home();return end
   if g.ended then
     if g.initials then
       enter(u,last,tapped)
     elseif g.frames-g.ended>45 then
       if g.score>g.prior and not g.saved and (u.help or u.boost) then
         g.initials="";g.letter=0;g.ix=30;g.iy=25
       elseif tapped then g.home() end
     end
     return
   end
   if g.mode=="menu" then
     local dir=edge(u.y,last.y)
     if dir==0 then dir=edge(u.x,last.x) end
     g.mouseRow=g.mouseRow+u.dy
     if abs(g.mouseRow)>32 then dir=g.mouseRow>0 and 1 or -1;g.mouseRow=0 end
     local attract=g.idle%1400>=1060
     g.idle=g.idle+1
     if dir~=0 or u.one or u.two or u.three or u.four or u.help or u.boost or tapped then g.idle=0 end
     if u.help and not last.help then g.help=not g.help;g.scores=false end
     if u.boost and not last.boost then g.scores=not g.scores;g.help=false end
     if not g.help and not g.scores then
       g.menu=(g.menu+dir)%4
       if u.one then g.menu=0 elseif u.two then g.menu=1
       elseif u.three then g.menu=2 elseif u.four then g.menu=3 end
     end
     if tapped and g.ready then
       if g.help or g.scores or attract then g.help=false;g.scores=false else g.start(g.menu) end
     end
     return
   end
   if c.gameover or s==25 or s==27 or s==29 then
     g.finish(g.secured==g.total,g.secured==g.total and "MISSION COMPLETE" or (c.fuel()==0 and "FUEL EXHAUSTED" or "VIPER LOST"))
     return
   end
   if g.mode=="boot" and s==8 then
     if not c.file and c.r(0x76)~=g.course then g.finish(false,"UNKNOWN COURSE");return end
     g.mode="flight"
   end
   if g.mode=="boot" then return end
   local k,f,v,d,area=F.at(q,s,t,w,c.low,false)
   if k~=g.k or w~=g.wave then
     g.age=0;g.target=nil;g.burn=0;g.flash=nil;g.beam=nil;g.lock=nil
     if k=="bay" or k=="escort" then
       g.results={};g.acquired=0;g.progress=0;g.docked=false;g.step=nil
     end
     if k=="nav" or k=="nav2" or k=="test2" then
       g.x=352;g.y=g.low and 346 or 135
     end
     if k=="launch" then g.aligned=false;g.hand=(abs(g.x-352)>48 or abs(g.y-240)>42) end
     note("PHASE",w,k,q,t,c.fuel())
   else g.age=g.age+1 end
   g.k=k;g.f=f;g.slot=v;g.d=d;g.area=area;g.wave=w;g.target=nil
   g.cover=k=="test" or k=="test2" or k=="nav" or k=="nav2" or k=="align" or k=="arrival"
     or k=="turnin" or k=="turn" or k=="hold" or k=="orbit" or (k=="surface" and f<50)
   if c.file then g.returned=g.picture() or 0 else g.returned=F.readback(c) end
   g.seen,g.seenTime,g.seenSlot=F.decode(g.returned)
   g.fuel=c.fuel()
   if g.fuel==0 and s==8 then g.finish(false,"FUEL EXHAUSTED");return end
   if g.flash and g.frames>=g.untilFrame then g.flash=nil end
   if g.beam and g.frames-g.beam.at>=6 then g.beam=nil end
   g.cool=max(0,g.cool-1);g.wait=max(0,g.wait-1);g.boost=max(0,g.boost-1);g.shake=max(0,g.shake-1)
   local steerable=s==8 and k~="dock" and k~="hold"
   g.cursor=steerable
   local v0=(u.slow and 3.5 or 9)
   local move=(u.x~=0 and u.y~=0) and math.sqrt(u.x*u.x+u.y*u.y) or 1
   g.x=clamp(g.x+v0*u.x/max(1,move)+clamp(u.dx,-120,120)*0.88,22,682)
   g.y=clamp(g.y+v0*u.y/max(1,move)+clamp(u.dy,-90,90)*0.88,42,438)
   if u.x~=0 or u.y~=0 or u.dx~=0 or u.dy~=0 then g.hand=true end
   if u.boost and not last.boost and g.wait==0 and g.fuel>=14 and area and s==8 then
     changes(-6);g.boost=198;g.wait=560;g.boosts=g.boosts+1
     message("TURBO BOOST","ice",42);note("BOOST",k,f,c.fuel())
   end
   if k=="test" then
     drill(u,f-4,1,244,206);drill(u,f-87,2,464,267)
   elseif k=="launch" then
     if f>=44 and f<=211 and not g.aligned then
       local a=sight(352,240,47,40,"align",false,1-(f-44)/168)
       if a.touch and g.hand then g.burn=min(24,g.burn+1) else g.burn=max(0,g.burn-1) end
       if g.burn==24 then g.aligned=true;g.target=nil;earn(4,500,"ON COURSE    500") end
     end
   elseif k=="nav" or k=="nav2" or k=="test2" then
     if g.y<207 then g.low=false elseif g.y>273 then g.low=true end
     if k=="nav" or k=="nav2" then
       if f<(k=="nav" and 189 or 265) then c.low=g.low else g.low=c.low end
     end
     if k=="test2" then
       drill(u,f-14,1,201,153);drill(u,f-99,2,458,345);drill(u,f-184,3,554,191);drill(u,f-267,4,293,244)
       g.low=c.low
     end
   elseif area==2611 or area==13621 then
     guns(u)
   elseif k=="bay" or k=="escort" then
     docking()
   elseif k=="dock" and f>=101 and g.secured==g.total then
     g.finish(true,"MISSION COMPLETE")
   end
 end
 g.tick=tick
 return g
end
