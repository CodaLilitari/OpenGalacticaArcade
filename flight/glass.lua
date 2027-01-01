-- Instrument graphics. Coordinates refer to the 704 by 480 video aperture.
-- No bitmap assets, external fonts or canvas dependencies.
return function(scr,printTile)
 local box,line=scr.draw_box,scr.draw_line
 local floor,min,max,abs=math.floor,math.min,math.max,math.abs
 local sin,cos=math.sin,math.cos
 local ink,white,sea,ice,sun,red=0xff000006,0xfffff8d7,0xff58ff62,0xff49eaff,0xffffa820,0xffff4622
 local navy=0xff16080c
 local dim,grey,edge=0xff427687,0xffb3c9d2,0xff1c3746
 local D={ink=ink,white=white,sea=sea,ice=ice,sun=sun,red=red,navy=navy,dim=dim,grey=grey,edge=edge}
 local function rect(x,y,w,h,c)
   if w<=0 or h<=0 then return end
   box(scr,x,y,x+w,y+h,0,c)
 end
 local function ln(x,y,u,v,c)
   line(scr,x,y,u,v,c)
 end
 -- Coordinates are in the 704 by 480 aperture. The monitor is 4:3.
 local function word(x,y,s,c,h,pitch)
   h=h or 16
   pitch=pitch or floor(h*1.25+.5)
   local w=pitch
   s=tostring(s)
   if x=="center" then x=floor(352-pitch*#s/2) end
   for i=1,#s do
     local k=s:sub(i,i)
     if k~=" " then printTile(k,x,y,w,h,c or white) end
     x=x+pitch
   end
 end
 local function frame(x,y,w,h,c,k)
   local u,v=x+w,y+h
   k=k or 10
   rect(x,y,k,2,c);rect(x,y,2,k,c)
   rect(u-k,y,k,2,c);rect(u-2,y,2,k,c)
   rect(x,v-k,2,k,c);rect(x,v-2,k,2,c)
   rect(u-k,v-2,k,2,c);rect(u-2,v-k,2,k,c)
 end
 local function diamond(x,y,w,h,c)
   ln(x-w,y,x,y-h,c);ln(x,y-h,x+w,y,c);ln(x+w,y,x,y+h,c);ln(x,y+h,x-w,y,c)
 end
 local function ring(x,y,w,h,c,n,start,arc)
   n=n or 20;start=start or 0;arc=arc or 6.2831853
   local px,py=x+w*cos(start),y+h*sin(start)
   for i=1,n do
     local a=start+arc*i/n
     local X,Y=x+w*cos(a),y+h*sin(a)
     ln(px,py,X,Y,c)
     px,py=X,Y
   end
 end
 local stars={}
 for i=1,114 do
   local a=i*2.399963;local v=0.23+(i*83%73)/73
   stars[i]={cos(a)*440,sin(a)*332,v,i*97%397/397}
 end
 local function space(t,warp)
   rect(0,0,704,480,ink)
   if not warp then
     for i=0,9 do rect(0,i*27,704,27,0xff000004+i*0x00000001) end
     rect(0,270,704,210,0xff00000d)
   end
   for i,p in ipairs(stars) do
     local r=(p[4]+t*(warp and .0035 or .00016)*p[3])%1
     local n=warp and (.04+1.15*r*r) or (.04+r)
     local x,y=352+p[1]*n,230+p[2]*n
     if x>0 and x<704 and y>0 and y<480 then
       local col=i%12==0 and sun or (i%4==0 and grey or (i%3==0 and dim or edge))
       if warp then
         local k=max(0,n-(.08+.05*p[3])*r)
         ln(352+p[1]*k,230+p[2]*k,x,y,col)
       else
         local z=(i%12==0 or i%5==0) and 2 or 1
         rect(x,y,z,z,col)
       end
     end
   end
 end
 local function crest(x,y,r,c)
   local function path(a,b,u,v,color) ln(x+a*r,y+b*r,x+u*r,y+v*r,color or c) end
   for _,side in ipairs({-1,1}) do
     path(side*3,9,0,-11);path(side*3,9,0,6)
     path(0,-6,side*13,4);path(side*13,4,side*3,3)
     for i=0,2 do
       path(side*(9+3*i),-5+i*3,side*(34-i*5),-5+i*3)
       path(side*(34-i*5),-5+i*3,side*(32-i*5),-3+i*3)
     end
   end
 end
 D.box=rect;D.line=ln;D.word=word;D.frame=frame
 D.dia=diamond;D.ring=ring;D.space=space;D.crest=crest
 return D
end
