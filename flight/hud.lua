-- The art for every character comes from the running machine or local set.
-- The type on the original board uses 2 x 3 tiles per capital. The bright
-- double strokes need 24 lines. Keep the small cockpit labels solid.
return function(D,g,c)
 local box,line,word,frame=D.box,D.line,D.word,D.frame
 local ring,dia,space,crest=D.ring,D.dia,D.space,D.crest
 local ice,sun,sea,red,ink,white,grey,dim,edge=D.ice,D.sun,D.sea,D.red,D.ink,D.white,D.grey,D.dim,D.edge
 local min,max,floor=math.min,math.max,math.floor
 local fmt=string.format
 local routes={[0]="3000 MILE","6000 MILE","9000 MILE","PRO"}
 local level={[0]="EASY","MODERATE","HARD","HARDEST"}
 local legend={[0]="ONE WAVE","TWO WAVES","THREE WAVES","THREE WAVES"}
 local names={test="GUN CHECK",test2="GUN CHECK",launch="TAKE OFF",nav="ALTITUDE",nav2="ALTITUDE",
   space="RAIDERS",surface="PLANET",belt="ATMOSPHERE",sweep="PATROL",flank="PURSUIT",
   pursuit="FINAL ATTACK",arrival="GALACTICA",orbit="DESCENT",align="APPROACH",bay="DOCKING",
   escort="ESCORT",turnin="FINAL TURN",dock="TOUCHDOWN",turn="REARM"}
 local function center(y,s,color,h,p)
   word("center",y,s,color,h,p)
 end
 local function prompt(y,s,col)
   local step=min(21,620//#s)
   local w=#s*step+18
   box(352-w/2,y-4,w,26,0xd8000003)
   center(y,s,col or white,18,step)
 end
 local function flash()
   return (g.frames%76<60) and sun or 0xffca5216
 end
 local function returnLine()
   center(435,"PULL TRIGGER TO RETURN",flash(),18)
 end
 local function instruction()
   center(30,"VIPER INSTRUCTIONS",sun,24)
   center(95,"1.  SHOOT THE RAIDERS",white,20)
   center(132,"AIM AT THE YELLOW MARKS",sun)
   center(157,"FIRE WHEN THE SIGHT TURNS GREEN",sea,16,19)
   center(207,"2.  WATCH YOUR FUEL",white,20)
   center(244,"A HIT RESTORES 4 UNITS",sea)
   center(269,"TURBO BOOST COSTS 3 UNITS",sun)
   center(319,"3.  LAND ON GALACTICA",white,20)
   center(356,"KEEP YOUR SIGHT IN THE BLUE RING",ice,16,19)
   center(381,"FILL 3 RINGS TO DOCK",ice)
   returnLine()
 end
 local function scores()
   center(44,"HIGH SCORES",sun,30,40)
   word(79,136,"MISSION",white,16)
   word(319,136,"PILOT",white,16)
   word(500,136,"SCORE",white,16)
   for n=0,3 do
     local y=184+52*n
     word(70,y,routes[n],sun,20,23)
     word(325,y,g.names[n],g.best[n]>0 and sea or dim,24)
     word(455,y,fmt("%07d",g.best[n]),white,24,26)
   end
   returnLine()
 end
 local function menu()
   space(g.frames,false)
   if g.help then instruction();return end
   if g.scores then scores();return end
   if g.idle%1400>=1060 then
     if g.idle%1400<1230 then scores() else instruction() end
     return
   end
   -- Cabinet-size headings, with two short runs of engine trails.
   center(28,"BATTLESTAR",0xff9e2510,36,49)
   center(25,"BATTLESTAR",0xffff9018,36,49)
   center(70,"GALACTICA",0xffb33d0c,36,50)
   center(67,"GALACTICA",0xffffd44a,36,50)
   for k=0,3 do
     local x=22+k*10
     local y=66+k*6
     box(x,y,102-x,2,k<2 and sun or 0xffe45313)
     box(602,y,102-x,2,k<2 and sun or 0xffe45313)
   end
   center(131,"SELECT A MISSION",sun,24)
   for n=0,3 do
     local y=186+42*n
     local active=n==g.menu
     local color=active and white or sun
     if active then
       box(48,y-6,608,36,0xff721007)
       frame(47,y-6,610,36,sun,12)
     end
     word(66,y,n+1,color,24,29)
     word(122,y,level[n],color,24,28)
     word(377,y,routes[n],color,24,28)
   end
   center(360,legend[g.menu].."   HIGH "..fmt("%07d",g.best[g.menu]),ice,16,19)
   center(402,"PULL TRIGGER TO START",flash(),24,28)
   center(451,"H  INSTRUCTIONS      X  HIGH SCORES",grey,14,17)
 end
 local function initials()
   center(42,"HIGH SCORE",sun,28)
   center(98,"SHOOT YOUR INITIALS",white,24)
   center(152,g.initials..string.rep("-",3-#g.initials),sea,30,44)
   for i=0,26 do
     local x,y=94+60*(i%9),225+50*(i//9)
     local a=i==g.letter
     if a then
       box(x-11,y-8,50,40,0xff740d04)
       frame(x-11,y-8,50,40,white,8)
     end
     word(x,y,i==26 and "-" or string.char(65+i),a and white or sun,24)
   end
   center(401,"STEER TO A LETTER AND FIRE",ice,16)
   center(438,"SHOOT DASH TO ERASE",grey,14)
 end
 local function record()
   space(g.frames,false)
   if g.initials then initials();return end
   center(30,routes[g.course].." MISSION",sun,24)
   center(97,g.won and "MISSION COMPLETE" or "GAME OVER",g.won and sea or red,28,36)
   center(148,g.won and "DOCKING COMPLETE" or g.reason,white,18)
   center(205,fmt("%07d",g.score),sun,36,48)
   local best=g.score>g.prior
   center(261,best and ("HIGH SCORE   "..g.names[g.course]) or "SCORE",best and sea or white)
   local row={{"RAIDERS HIT",fmt("%2d OF %2d",g.hits,g.chances)},
              {"BEST RUN",fmt("%2d HITS",g.longest)},
              {"LANDINGS",fmt("%2d OF %2d",g.secured,g.total)}}
   for i,p in ipairs(row) do
     word(118,275+30*i,p[1],grey,16,20)
     word(424,275+30*i,p[2],ice,16,20)
   end
   if g.frames-g.ended>45 then
     if best and not g.saved then center(401,"X  ENTER YOUR INITIALS",sea) end
     center(440,"PULL TRIGGER TO PLAY AGAIN",flash(),18,22)
   end
 end
 local function status()
   local landing=g.k=="bay" or g.k=="escort"
   local roll=landing and (g.slot==1 or g.slot==3)
   -- The rolling approach crosses the edge of the tube at top or bottom.
   -- Leave that side open throughout the roll. Put the count opposite it.
   local clearTop=roll and g.slot==1
   local clearBase=roll and g.slot==3
   if clearTop then
     box(0,0,263,34,0xef000003);box(495,0,209,34,0xef000003)
   else box(0,0,704,34,0xef000003) end
   word(16,10,fmt("%07d",g.score),sun,16,18)
   word(158,11,fmt("HITS %02d",g.hits),sea,14,14)
   local title,tint=names[g.k] or "FLIGHT",white
   if g.k=="bay" then
     title=g.docked and "DOCKED" or fmt("RINGS %d OF 5",g.acquired)
     tint=g.acquired>=3 and sea or ice
   elseif g.k=="escort" then
     title=fmt("ESCORT %d OF 4",g.acquired);tint=ice
   end
   if not clearTop then word(floor(379-8*#title),10,title,tint,15,16) end
   word(505,10,"WAVE "..(g.wave+1),white,15,16)
   word(629,10,g.low and "GND" or "SKY",g.low and sun or ice,15,17)
   if clearBase then
     box(0,444,232,36,0xef000003);box(462,444,242,36,0xef000003)
   else box(0,444,704,36,0xef000003) end
   local fuel=g.fuel//2
   local col=fuel>24 and sea or (fuel>11 and sun or red)
   word(15,454,"FUEL",white,16,18)
   word(100,454,fmt("%02d",fuel),col,16,18)
   for i=1,20 do
     local step=clearBase and 4 or 8
     local x=146+(i-1)*step
     box(x,456,step-1,12,(g.fuel>=i*10-5) and (i<5 and red or col) or edge)
   end
   if landing and not clearBase then
     for i=1,g.k=="escort" and 4 or 5 do
       local tone=g.results[i] and sea or (g.results[i]==false and red or (g.step==i and white or dim))
       box(321+i*19,457,12,10,tone)
     end
   elseif not clearBase then
     word(331,455,fmt("RUN %02d",g.combo),g.combo>1 and sun or grey,14,16)
   end
   local cap=g.boost>0 and "BOOST" or "TURBO"
   word(467,454,cap,g.boost>0 and sun or (g.wait==0 and ice or grey),16,18)
   box(576,457,108,10,edge)
   box(576,457,108*(g.boost>0 and g.boost/198 or (560-g.wait)/560),10,g.boost>0 and sun or ice)
 end
 local function cue()
   local a=g.target
   if not a then return end
   local x,y=a.x,a.y
   local col=a.touch and sea or (a.kind=="raider" or a.kind=="cal") and sun or ice
   if a.kind=="tracking" then
     dia(x,y,30,22,ink);dia(x,y,29,21,sea)
     for _,side in ipairs({-1,1}) do box(x+side*30-2,y-2,5,5,sea) end
     return
   end
   if a.kind=="lead" then
     local n=14+a.progress*11
     for _,s in ipairs({-1,1}) do for _,k in ipairs({-1,1}) do
       line(x+s*n,y+k*2,x+s*(n-6),y+k*8,ink)
       line(x+s*n,y+k,x+s*(n-6),y+k*7,sun)
     end end
     box(x-2,y-2,4,4,sun);return
   end
   if a.kind=="gate" or a.kind=="align" or a.kind=="guide" then
     if a.kind=="guide" then dia(x,y,12,10,ice);return end
     ring(x,y,a.rx,a.ry,0xdd00050c,32)
     ring(x,y,a.rx-1,a.ry-1,col,32)
     local hold=a.kind=="gate" and g.progress/14 or g.burn/24
     if hold>0 then
       for rr=2,4 do ring(x,y,a.rx-rr-1,a.ry-rr-1,sea,22,-1.570796,6.283185*hold) end
     end
     for _,side in ipairs({-1,1})do
       line(x+side*(a.rx-8),y,x+side*(a.rx+8),y,col)
       line(x,y+side*(a.ry-7),x,y+side*(a.ry+7),col)
     end
     box(x-2,y-2,4,4,col)
     return
   end
   local rx,ry=a.rx*.79,a.ry*.78
   frame(x-rx-1,y-ry-1,rx*2+2,ry*2+2,ink,16)
   frame(x-rx,y-ry,rx*2,ry*2,col,15)
   local w=min(72,rx*1.6)
   box(x-w/2,y-ry-7,w,3,ink);box(x-w/2,y-ry-7,w*a.progress,3,a.progress<.25 and red or col)
   if a.kind=="cal" then
     dia(x,y,22,18,col);dia(x,y,12,10,col);box(x-2,y-2,4,4,col)
   else
     line(x-6,y,x+6,y,col);line(x,y-4,x,y+4,col)
   end
 end
 local function cursor()
   if not g.cursor then return end
   local x,y=floor(g.x),floor(g.y)
   local col=(g.target and g.target.touch and not g.target.early) and sea or white
   for _,s in ipairs({-1,1}) do
     local h=s<0 and -18 or 6
     box(x+h-1,y-2,14,5,ink);box(x+h,y-1,12,3,col)
     box(x-2,y+h-1,5,14,ink);box(x-1,y+h,3,12,col)
   end
   box(x-2,y-2,5,5,ink);box(x-1,y-1,3,3,col)
   if g.boost>0 then ring(x,y,27,24,sun,16) end
 end
 local function lasers()
   local b=g.beam
   if not b then return end
   local t=(g.frames-b.at)/6
   local x,y=b.x,b.y
   local col=b.hit and sea or sun
   for _,s in ipairs({-1,1}) do
     local a=352+300*s
     local l=t*.89
     local u=a+(x-a)*l;local v=441+(y-441)*l
     line(u-1,v,x-1,y,col);line(u+1,v,x+1,y,col);line(u,v,x,y,white)
   end
   if b.hit then ring(x,y,6+34*t,5+25*t,col,18) end
 end
 local function navigate()
   local limit=g.k=="nav" and 189 or 265
   local done=g.f>=limit
   prompt(62,done and "COURSE SET" or "SELECT ALTITUDE",ice)
   for i=1,2 do
     local y=i==1 and 134 or 307
     local chosen=(i==2)==g.low
     local color=chosen and (i==1 and ice or sun) or grey
     if chosen then
       box(101,y-15,502,85,0xe7380906)
       frame(101,y-15,502,85,color)
     end
     center(y,i==1 and "SKY" or "GROUND",color,24)
     center(y+38,i==1 and "UP   CONSERVE FUEL" or "DOWN   2500 LANDING BONUS",chosen and white or dim,16,18)
   end
   local f=min(1,g.f/limit)
   box(155,241,394,4,edge);box(155,241,394*f,4,g.low and sun or ice)
   center(398,done and "STAND BY" or "STEER UP OR DOWN",white,16)
 end
 local function flight()
   local k,f=g.k,g.f
   if g.cover then space(g.frames,k~="test" and k~="test2" and k~="turn") end
   if k=="test" or k=="test2" then
     prompt(62,"SHOOT THE DIAMONDS",sun)
     center(390,"HOLD TRIGGER DOWN TO FIRE",white,16)
   elseif k=="nav" or k=="nav2" then navigate()
   elseif k=="launch" then
     if f<47 then prompt(65,"VIPER READY",ice)
     elseif f<=211 and not g.aligned then prompt(65,"CENTER YOUR SIGHT",ice)
     elseif f>211 then prompt(65,"RAIDERS AHEAD",sun) end
   elseif k=="orbit" or (k=="surface" and f<50) then
     crest(352,160,2,ice)
     center(224,"ENTERING ORBIT",ice,24)
     center(277,"FIRE ON MARKED SHIPS ONLY",white,16)
   elseif k=="arrival" or k=="align" or k=="turnin" then
     crest(352,138,2,ice)
     local bonus=g.wave==2 and k~="turnin"
     local rolling=g.wave==1 or bonus
     local side=g.low and -1 or 1
     if rolling then side=-side end
     center(197,bonus and "FLY ESCORT" or (rolling and "FOLLOW THE ROLL" or "APPROACH BAY"),ice,24)
     center(249,bonus and "FOUR BONUS RINGS" or "HOLD SIGHT IN BLUE RING",white,16,19)
     center(287,bonus and "LAND ON THE NEXT PASS" or "FILL 3 OF 5 TO DOCK",sun,18)
     dia(352+side*296,241,26,20,ice)
   elseif k=="turn" or k=="hold" then
     crest(352,146,2.3,sea)
     center(221,"DOCKING COMPLETE",sea,24)
     center(269,g.routeBonus>0 and c.low and "2500 GROUND BONUS" or "VIPER ON FLIGHT DECK",sun,18)
     center(324,"PREPARE FOR NEXT WAVE",white,16)
   elseif k=="space" and f<49 then
     prompt(61,"AIM AT YELLOW MARKS",sun)
   elseif k=="space" and f>=634 and f<750 then
     prompt(66,"SECOND FLIGHT AHEAD",ice)
     prompt(365,"TURBO WIDENS SIGHT",white)
   end
   if not g.cover or k=="test" or k=="test2" then cue();lasers();cursor() end
   if g.flash then
     local y=g.y>327 and 87 or 405
     prompt(y,g.flash,D[g.tone] or white)
   end
   if g.shake>0 then
     box(0,34,4,410,red);box(700,34,4,410,red);box(0,441,704,3,red)
   end
   status()
 end
 return function()
   if g.mode=="menu" then menu()
   elseif g.mode=="boot" then
     space(g.frames,true);crest(352,146,2.4,sun)
     center(217,routes[g.course].." MISSION",sun,24)
     center(287,"STAND BY FOR GUN CHECK",white,18)
   elseif g.mode=="record" then record()
   else flight() end
   if g.restart>3 then
     prompt(330,"HOLD TO START OVER",sun)
     box(232,356,240*g.restart/45,4,sun)
   end
 end
end
