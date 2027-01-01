using System;
using System.Drawing;
using System.Drawing.Drawing2D;

namespace OpenGalacticaArcade {
    internal static partial class Art {
        internal static void Instruments(Graphics g, bool guide, bool mouse, bool cabinet,
                                         bool pair, bool chosen, string label,
                                         string message, Color lamp) {
            if (guide) {
                Handbook(g,mouse);
            } else {
                Heading(g,cabinet?"CABINET FILES":"FLIGHT MEDIA",24,617);
                Heading(g,"FLIGHT OPTIONS",656,440);
                string[] names={"Steering","Display","Sound"};
                Mark[] icons={Mark.Stick,Mark.Monitor,Mark.Sound};
                for (int k=0;k<3;k++) {
                    int y=411+k*68;
                    Symbol(g,icons[k],697,y,.63f,Smoke);
                    Text(g,names[k],17,Snow,720,y-17,88,34);
                    if (k<2) {
                        Line(g,C(0x273645),1,689,y+33,1063,y+33);
                        Line(g,C(0x060d14),1,689,y+34,1063,y+34);
                    }
                }
                string hint;
                if (cabinet)
                    hint=chosen ? "F1    Pilot's guide          F5    Check files          Enter    Launch" :
                         @"Keep bsgalac.chd in the driver's roms\bsgalac folder.";
                else
                    hint=chosen ? "F1   Guide       F5   Check files       F6   Add version       Enter   Launch" :
                         "Select your files above or drop them here.";
                if (!pair) Text(g,hint,15,Smoke,53,562,559,24,StringAlignment.Center);
            }
            // A fixed status glass. Long diagnostics go in a separate dialog.
            Plate(g,49,638,490,70,7,0x364a57,0x02090c);
            Plate(g,52,641,484,64,5,0x060b11,0x071116,0x0a191e);
            for (int i=643;i<=701;i+=3)
                Rect(g,Color.FromArgb(31,0,0,0),54,i,480,1);
            Light(g,73,660,lamp,true);
            Text(g,label,17,lamp,90,645,432,29,StringAlignment.Near,"Consolas",FontStyle.Bold);
            Text(g,message,15,Smoke,68,673,454,25);
        }

        static void Handbook(Graphics g, bool mouse) {
            Heading(g,"PILOT CONTROLS",24,617);
            Heading(g,"MISSION ORDERS",656,440);
            string[] keys={"1   2   3   4","ARROWS   /   WASD","SPACE   /   CTRL","X","P   /   ESC","HOLD   R"};
            string[] action={"Select a mission","Steer the sight. Shift for fine aim","Start or fire. Hold to keep firing",
                             "Turbo boost or enter initials","Pause or leave the game","Return to mission select"};
            if (mouse) {
                keys[1]="MOVE MOUSE";
                keys[2]="LEFT BUTTON";
                keys[3]="RIGHT BUTTON";
                action[1]="Aim at the amber lead mark";
            }
            for (int i=0;i<keys.Length;i++) {
                int y=382+i*34;
                Plate(g,58,y,180,27,4,0x485869,0x293849,0x142333);
                Text(g,keys[i],14,Paper,58,y,180,26,StringAlignment.Center,"Consolas",FontStyle.Bold);
                Text(g,action[i],16,Snow,258,y-2,352,30);
            }
            int[] ypos={405,469,533};
            string[] titles={"FIRE ON RAIDERS","WATCH YOUR FUEL","LAND ON GALACTICA"};
            string[] help={"Wait for the sight to turn green.","Gain four per hit. Turbo uses three.",
                           "Fill three of five blue rings to dock."};
            for (int i=0;i<3;i++) {
                int y=ypos[i];
                if (i==0) Symbol(g,Mark.Scope,702,y+5,.83f,Mint);
                if (i==1) {
                    for (int k=0;k<5;k++)
                        Rect(g,k==0?Red:Gold,688+6*k,y-4,4,18);
                }
                if (i==2) {
                    using (var p=new Pen(Ice,2)) {
                        g.DrawEllipse(p,686,y-7,32,25);
                        g.DrawArc(p,690,y-3,24,17,-90,230);
                    }
                }
                Text(g,titles[i],15,i==0?Mint:(i==1?Gold:Ice),737,y-17,318,22,
                     StringAlignment.Near,"Arial",FontStyle.Bold);
                Text(g,help[i],16,Snow,737,y+5,338,26);
            }
        }
    }
}
