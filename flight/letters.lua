-- The main program supplies character-to-tile assignments. The six cells of
-- each slanted capital are consecutive *references*, not consecutive tiles.
-- Draw the double stroke at cabinet size and close its gap on small meters.
return function(program, tiles)
 local alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,-' "
 local signs={}
 for i=1,#alphabet do
   local ch=alphabet:sub(i,i)
   local at=0x11b9+ch:byte()*6
   local shape={}
   for y=0,23 do
     for x=0,15 do
       local tile=program(at+2*(y//8)+x//8)
       local pair=tiles(32*tile+4*(y%8)+(x%8)//2)
       local pen=x%2==0 and (pair>>4) or (pair&15)
       shape[#shape+1]=pen==7 and "2" or (pen==12 and "1" or "0")
     end
   end
   signs[ch]=table.concat(shape)
 end
 return signs
end
