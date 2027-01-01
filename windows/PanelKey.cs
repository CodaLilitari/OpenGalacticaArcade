using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;

namespace OpenGalacticaArcade {
    internal enum KeyFace { Tab, Selector, Switch, Test, Launch, Swap }
    internal enum Mark { Monitor, Arcade, Guide, Chip, Film, Disc, Stick, Sound, Scope, Arrow }

    // Real button semantics and focus navigation, with painted key caps.
    internal sealed class PanelKey : Button {
        internal KeyFace Face;
        internal Mark Mark;
        internal string Detail = "";
        internal bool Selected, Present;
        internal int KeyWidth, KeyHeight;
        bool hot, pressed;
        internal PanelKey() {
            FlatStyle=FlatStyle.Flat;
            FlatAppearance.BorderSize=0;
            BackColor=Art.Coal;
            ForeColor=Art.Snow;
            Cursor=Cursors.Hand;
            SetStyle(ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer |
                     ControlStyles.AllPaintingInWmPaint | ControlStyles.ResizeRedraw, true);
        }
        protected override void OnMouseEnter(EventArgs e) { hot=true; Invalidate(); base.OnMouseEnter(e); }
        protected override void OnMouseLeave(EventArgs e) { hot=false; pressed=false; Invalidate(); base.OnMouseLeave(e); }
        protected override void OnMouseDown(MouseEventArgs e) { pressed=e.Button==MouseButtons.Left; Invalidate(); base.OnMouseDown(e); }
        protected override void OnMouseUp(MouseEventArgs e) { pressed=false; Invalidate(); base.OnMouseUp(e); }
        protected override void OnKeyDown(KeyEventArgs e) {
            if (e.KeyCode==Keys.Space) { pressed=true; Invalidate(); }
            base.OnKeyDown(e);
        }
        protected override void OnKeyUp(KeyEventArgs e) { pressed=false; Invalidate(); base.OnKeyUp(e); }
        protected override void OnLostFocus(EventArgs e) { pressed=false; Invalidate(); base.OnLostFocus(e); }
        protected override void OnPaint(PaintEventArgs e) {
            Graphics g=e.Graphics;
            Art.Setup(g);
            g.ScaleTransform(Width/(float)KeyWidth,Height/(float)KeyHeight);
            Art.Key(g,this,hot && Enabled,pressed && Enabled);
            if (!Enabled) Art.Rect(g,Color.FromArgb(104,4,9,15),0,0,KeyWidth,KeyHeight);
            if (Focused && ShowFocusCues) {
                using (var pen=new Pen(Art.Paper,1.6f)) {
                    pen.DashStyle=DashStyle.Dot;
                    g.DrawRectangle(pen,6,6,KeyWidth-13,KeyHeight-13);
                }
            }
        }
    }

    internal static partial class Art {
        internal static void Symbol(Graphics g, Mark mark, float x, float y, float scale, Color color) {
            GraphicsState old=g.Save();
            g.TranslateTransform(x,y);
            g.ScaleTransform(scale,scale);
            using (var p=new Pen(color,2.1f)) {
                p.LineJoin=LineJoin.Round;
                switch (mark) {
                    case Mark.Monitor:
                        g.DrawRectangle(p,-18,-13,36,23);
                        Line(g,color,2.4f,-11,16,11,16);
                        Line(g,color,2.4f,0,11,0,16);
                        Line(g,color,1.3f,-12,-6,-12,-8,-6,-8);
                        break;
                    case Mark.Arcade:
                        Line(g,color,2.2f,-10,18,-10,0,-7,-3,-11,-10,-11,-17,11,-17,11,-10,
                             7,-3,10,0,10,18,-10,18);
                        Line(g,color,2,-10,-10,10,-10);
                        Line(g,color,2,-8,-1,8,-1);
                        g.DrawRectangle(p,-5,5,10,8);
                        break;
                    case Mark.Guide:
                        Line(g,color,2,-18,-13,-7,-13,0,-10,7,-13,18,-13,18,12,7,12,
                             0,15,-7,12,-18,12,-18,-13);
                        Line(g,color,2,0,-10,0,15);
                        for (int k=0;k<3;k++) {
                            Line(g,color,1.5f,-14,-7+5*k,-5,-6+5*k);
                            Line(g,color,1.5f,5,-6+5*k,14,-7+5*k);
                        }
                        break;
                    case Mark.Chip:
                        g.DrawRectangle(p,-12,-17,24,34);
                        g.DrawArc(p,-4,-20,8,8,0,180);
                        for (int i=-12;i<=12;i+=6) {
                            Line(g,color,3,-18,i,-13,i);
                            Line(g,color,3,13,i,18,i);
                        }
                        for (int i=0;i<3;i++) Line(g,color,1.6f,-6,-5+5*i,6,-5+5*i);
                        Rect(g,color,-8,10,3,3);
                        break;
                    case Mark.Disc:
                    case Mark.Film:
                        g.DrawEllipse(p,-18,-18,36,36);
                        g.DrawEllipse(p,-4,-4,8,8);
                        if (mark==Mark.Disc) {
                            g.DrawArc(p,-13,-13,26,26,195,45);
                            g.DrawArc(p,-13,-13,26,26,15,45);
                            Line(g,color,2,1,-6,3,-16);
                            Line(g,color,2,-1,6,-3,16);
                        } else {
                            for (int i=0;i<5;i++) {
                                double t=i*2*Math.PI/5;
                                g.DrawEllipse(p,(float)Math.Sin(t)*11-2.9f,(float)Math.Cos(t)*11-2.9f,5.8f,5.8f);
                            }
                            Line(g,color,2,0,18,21,18);
                        }
                        break;
                    case Mark.Stick:
                        Line(g,color,2.4f,-18,14,-12,6,12,6,18,14,18,17,-18,17,-18,14);
                        Line(g,color,3,0,6,-4,-6);
                        g.DrawEllipse(p,-11,-18,13,13);
                        Line(g,color,2,7,2,12,2);
                        break;
                    case Mark.Sound:
                        Line(g,color,2.3f,-18,-6,-11,-6,-1,-15,-1,15,-11,6,-18,6,-18,-6);
                        g.DrawArc(p,-12,-12,22,24,-53,106);
                        g.DrawArc(p,-19,-19,36,38,-52,104);
                        break;
                    case Mark.Scope:
                        g.DrawEllipse(p,-14,-14,28,28);
                        for (int s=-1;s<=1;s+=2) {
                            Line(g,color,2,10*s,0,19*s,0);
                            Line(g,color,2,0,10*s,0,19*s);
                        }
                        Line(g,color,2.8f,-7,0,-2,5,8,-6);
                        break;
                    case Mark.Arrow:
                        Poly(g,color,-16,16,0,-17,16,16,0,9);
                        break;
                }
            }
            g.Restore(old);
        }

        static void SteelKey(Graphics g, int x, int y, int w, int h, bool lit, bool hot) {
            Plate(g,x,y,w,h,6,0x000207,0x03070b);
            int top=lit?0x33758b:(hot?0x475c73:0x38495e);
            int mid=lit?0x1d526e:(hot?0x25384e:0x172538);
            int low=lit?0x173d59:(hot?0x1c2d44:0x0d192a);
            Plate(g,x+2,y+2,w-4,h-5,5,lit?0x6ee1fd:(hot?0xf2c17c:0x5b7086),top,mid,low);
            Line(g,C(lit?0x94f2ff:0x8d9da9),1,x+8,y+3,x+w-8,y+3);
            Line(g,C(lit?0x4499af:0x304055),1,x+7,y+h-5,x+w-7,y+h-5);
            if (lit) {
                Halo(g,x+w/2,y+h-6,w,14,Color.FromArgb(55,88,225,255));
                Rect(g,Ice,x+w/2-13,y+h-5,26,2);
            }
        }

        internal static void Key(Graphics g, PanelKey key, bool hot, bool down) {
            int w=key.KeyWidth, h=key.KeyHeight;
            int mid=w/2;
            bool lit=key.Selected;
            if (key.Face==KeyFace.Tab) {
                using (var b=Metal(0,h,0x141c29,0x0c131d,0x060c14)) g.FillRectangle(b,0,0,w,h);
                Line(g,C(0x314151),1,1,9,1,h-9);
                Line(g,C(0x060a0f),1,w-2,9,w-2,h-9);
                if (lit || hot) {
                    Halo(g,mid,h*.85f,w*1.5f,h*2f,
                         lit?Color.FromArgb(115,117,60,16):Color.FromArgb(85,49,103,141));
                    Rect(g,lit?Gold:Ice,15,h-3,w-30,2);
                    Rect(g,lit?Paper:Snow,mid-19,h-4,38,3);
                }
                float n=key.Text.Length*13;
                Color tone=lit?Paper:(hot?Snow:Smoke);
                Symbol(g,key.Mark,mid-n/2-10,h/2+(down?1:0),.68f,lit?Gold:tone);
                Engrave(g,key.Text,mid+20,h/2+(down?2:0),18,13,tone);
                return;
            }
            if (key.Face==KeyFace.Swap) {
                g.Clear(C(0x0b1420));
                int y=down?2:0;
                SteelKey(g,1,y+1,180,h-3-y,false,hot);
                Color tone=hot?Gold:Ice;
                Line(g,tone,2,29,13+y,53,13+y,48,9+y);
                Line(g,tone,2,53,22+y,29,22+y,34,26+y);
                Text(g,"F6  "+key.Text,14,hot?Paper:Snow,60,y-1,112,h,
                     StringAlignment.Center,"Arial",FontStyle.Bold);
                Text(g,key.Detail,15,hot?Paper:Smoke,196,0,w-209,h,
                     StringAlignment.Near,"Consolas");
                return;
            }
            if (key.Face==KeyFace.Selector) {
                g.Clear(C(0x0f1925));
                Plate(g,1,1,w-3,h-3,9,hot?0xda9b53:0x45556a,0x040a10);
                Plate(g,3,3,w-7,h-8,7,0x060c14,0x1f2c3b,0x111c28,0x152333);
                Plate(g,14,13,56,h-27,7,0x364b5b,0x060f1b,0x111e2b);
                Symbol(g,key.Mark,42,h/2-1,.92f,key.Present?Ice:Gold);
                Light(g,88,h/2-12,key.Present?Mint:Gold,true);
                Text(g,key.Text,18,Snow,103,h/2-26,w-226,26,StringAlignment.Near,
                     "Segoe UI",FontStyle.Bold);
                Text(g,key.Detail,15,key.Present?Ice:Smoke,88,h/2+2,w-210,23,
                     StringAlignment.Near,"Consolas");
                SteelKey(g,w-114,19+(down?2:0),99,h-38,false,hot);
                Text(g,"SELECT",14,hot?Paper:Snow,w-114,(down?1:-1),99,h,
                     StringAlignment.Center,"Arial",FontStyle.Bold);
                return;
            }
            if (key.Face==KeyFace.Launch) {
                g.Clear(C(0x0a131e));
                int y=down?4:1;
                Plate(g,0,0,w-1,h-1,13,0x445467,0x040608);
                Plate(g,3,y+1,w-7,h-7,11,0x97661f,0xefa039,0x562808);
                Plate(g,5,y+3,w-11,h-12,9,0xffeaac,hot?0xffffc3:0xffe390,
                      hot?0xffc74f:0xffb640,hot?0xffae2b:0xef8920,hot?0xffcf62:0xffb236);
                Plate(g,9,y+7,w-19,h-20,6,0xb16919);
                Line(g,C(0xfff5bf),1.8f,18,y+4,w-18,y+4);
                for (int s=0;s<=1;s++) {
                    for (int i=0;i<3;i++) {
                        int x=s==0 ? 22+i*9 : w-50+i*9;
                        Poly(g,C(0xb26923),x,46+y,x+8,24+y,x+12,24+y,x+4,46+y);
                    }
                }
                Color stamp=C(0x24160b);
                int a=mid-84;
                Poly(g,stamp,a,22+y,a+21,35+y,a,48+y);
                Engrave(g,key.Text,mid+19,36+y,25,21,C(0xffda76));
                Engrave(g,key.Text,mid+19,35+y,25,21,stamp);
                return;
            }
            g.Clear(C(0x0b1420));
            bool test=key.Face==KeyFace.Test;
            SteelKey(g,1,down?3:1,w-2,h-(down?4:2),lit,hot);
            if (test) Symbol(g,Mark.Scope,30,h/2,.62f,hot?Gold:Ice);
            Text(g,key.Text,test?16:15,lit?Snow:(hot?Paper:Smoke),test?21:0,down?1:-1,w,h,
                 StringAlignment.Center,"Arial",FontStyle.Bold);
        }
    }
}
