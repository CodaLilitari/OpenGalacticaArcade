-- Switches are polled by MAME, never by a global keyboard hook.
return function(c)
 local input=c.mc.input
 local tokens={}
 local function code(name)
   if not tokens[name] then tokens[name]=input:code_from_token(name) end
   return tokens[name]
 end
 local function down(name) return input:code_pressed(code(name)) end
 local function key(name) return down('KEYCODE_'..name) end
 local function axis(name)
   local v=(input:code_value(code('JOYCODE_1_'..name..'AXIS')) or 0)/65536
   local a=math.min(math.abs(v),1)
   if a<0.18 then return 0 end
   return (v<0 and -1 or 1)*((a-0.18)/0.82)
 end
 local mouse=os.getenv("FLIGHT_MOUSE")=="1"
 return function()
   local x,y=axis('X'),axis('Y')
   if key('LEFT') or key('A') then x=-1 elseif key('RIGHT') or key('D') then x=1 end
   if key('UP') or key('W') then y=-1 elseif key('DOWN') or key('S') then y=1 end
   local r=c.ports[":rdin0"]:read()
   local u={
     x=x,y=y,
     fire=key('SPACE') or key('LCONTROL') or key('RCONTROL') or (r&0x80)==0 or down("JOYCODE_1_BUTTON1"),
     boost=key('X') or down("JOYCODE_1_BUTTON2"),
     ok=key('ENTER') or key('ENTERPAD') or down('JOYCODE_1_START'),
     one=key('1'),two=key('2'),three=key('3'),four=key('4'),reset=key('R'),help=key('H'),slow=key('LSHIFT'),
     dx=0,dy=0,mouse=mouse,
   }
   if mouse then
     u.dx=input:code_value(code("MOUSECODE_1_XAXIS"))/512
     u.dy=input:code_value(code("MOUSECODE_1_YAXIS"))/512
     u.fire=u.fire or down("MOUSECODE_1_BUTTON1")
     u.boost=u.boost or down("MOUSECODE_1_BUTTON2")
   end
   return u
 end
end
