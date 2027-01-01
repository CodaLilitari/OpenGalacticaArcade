// The backglass, its hand-lettered title and the metalwork of the console.
// All coordinates are in the 1120 by 744 design space.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.IO;

namespace OpenGalacticaArcade {
    internal static partial class Art {
        internal const int Width = 1120, Height = 744;
        internal static readonly Color
            Paper = C(0xfff0cd), Gold = C(0xffc16b), Snow = C(0xf0f6f8),
            Ice = C(0x79eafa), Smoke = C(0xabc1ce), Coal = C(0x050c14),
            Mint = C(0x73f3bd), Red = C(0xff9279);
        internal static Color C(int hex) { return Color.FromArgb(unchecked((int)0xff000000) | hex); }

        internal static void Setup(Graphics g) {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.PixelOffsetMode = PixelOffsetMode.HighQuality;
            g.InterpolationMode = InterpolationMode.HighQualityBicubic;
            g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
        }

        internal static void Rect(Graphics g, Color color, float x, float y, float w, float h) {
            using (var b = new SolidBrush(color)) g.FillRectangle(b,x,y,w,h);
        }

        internal static void Line(Graphics g, Color color, float weight, params float[] coords) {
            using (var p = new Pen(color,weight)) g.DrawLines(p, Points(coords));
        }

        static PointF[] Points(params float[] coords) {
            var result = new PointF[coords.Length/2];
            for (int i=0; i<result.Length; i++) result[i] = new PointF(coords[i*2],coords[i*2+1]);
            return result;
        }

        internal static void Poly(Graphics g, Color color, params float[] coords) {
            using (var b = new SolidBrush(color)) g.FillPolygon(b, Points(coords));
        }

        static LinearGradientBrush Metal(float y, float h, params int[] rgb) {
            var stops = new ColorBlend(rgb.Length);
            for (int i=0; i<rgb.Length; i++) {
                stops.Positions[i] = i/(float)(rgb.Length-1);
                stops.Colors[i] = C(rgb[i]);
            }
            var b = new LinearGradientBrush(new PointF(0,y-.5f),new PointF(0,y+h+.5f),
                                            Color.Black,Color.White);
            b.InterpolationColors = stops;
            return b;
        }

        internal static void Plate(Graphics g, float x, float y, float w, float h, float cut,
                                   int edge, params int[] face) {
            var polygon = Points(x+cut,y,x+w-cut,y,x+w,y+cut,x+w,y+h-cut,
                                 x+w-cut,y+h,x+cut,y+h,x,y+h-cut,x,y+cut);
            if (face.Length == 1) {
                using (var b = new SolidBrush(C(face[0]))) g.FillPolygon(b,polygon);
            } else if (face.Length > 1) {
                using (var b = Metal(y,h,face)) g.FillPolygon(b,polygon);
            }
            if (edge >= 0) using (var p = new Pen(C(edge),1)) g.DrawPolygon(p,polygon);
        }

        internal static void Text(Graphics g, string value, float size, Color ink,
                                  float x, float y, float w, float h,
                                  StringAlignment alignment = StringAlignment.Near,
                                  string face = "Segoe UI", FontStyle style = FontStyle.Regular) {
            using (var f = new Font(face,size,style,GraphicsUnit.Pixel))
            using (var b = new SolidBrush(ink))
            using (var fmt = new StringFormat(StringFormat.GenericTypographic)) {
                fmt.FormatFlags = StringFormatFlags.NoWrap;
                fmt.Alignment = alignment;
                fmt.LineAlignment = StringAlignment.Center;
                fmt.Trimming = StringTrimming.EllipsisCharacter;
                g.DrawString(value,f,b,new RectangleF(x,y,w,h),fmt);
            }
        }

        internal static void Engrave(Graphics g, string value, float x, float mid, float size,
                                     float pitch, Color ink) {
            using (var f = new Font("Arial",size,FontStyle.Bold,GraphicsUnit.Pixel))
            using (var b = new SolidBrush(ink))
            using (var fmt = new StringFormat(StringFormat.GenericTypographic)) {
                fmt.FormatFlags=StringFormatFlags.NoWrap | StringFormatFlags.MeasureTrailingSpaces;
                fmt.LineAlignment=StringAlignment.Center;
                float w = pitch*value.Length, sum=0;
                var advances=new float[value.Length];
                for (int i=0;i<value.Length;i++) {
                    advances[i]=g.MeasureString(value[i].ToString(),f,100,fmt).Width;
                    sum+=advances[i];
                }
                float gap=(w-sum)/Math.Max(1,value.Length-1), left=x-w/2;
                for (int i=0;i<value.Length;i++) {
                    if (value[i]!=' ') g.DrawString(value[i].ToString(),f,b,left,mid,fmt);
                    left+=advances[i]+gap;
                }
            }
        }

        static void Halo(Graphics g, float x, float y, float w, float h, Color tint) {
            using (var path = new GraphicsPath()) {
                path.AddEllipse(x-w/2,y-h/2,w,h);
                using (var b = new PathGradientBrush(path)) {
                    b.CenterColor = tint;
                    b.SurroundColors = new Color[]{Color.FromArgb(0,tint)};
                    g.FillPath(b,path);
                }
            }
        }

        internal static void Light(Graphics g, float x, float y, Color c, bool lit) {
            using (var p = new Pen(C(0x637787),1)) g.DrawEllipse(p,x-6,y-6,12,12);
            g.FillEllipse(Brushes.Black,x-5.5f,y-5.5f,11,11);
            if (lit) Halo(g,x,y,35,35,Color.FromArgb(120,c));
            using (var b = new SolidBrush(lit?c:C(0x374352))) g.FillEllipse(b,x-4,y-4,8,8);
            if (lit) g.FillEllipse(Brushes.White,x-2,y-2,3.5f,3.5f);
        }

        // A new display alphabet for the two lines on the glass. Each
        // outline is made of straight cuts, with its own interior counters.
        static void Letter(GraphicsPath p, char c) {
            Action<float[]> add = a => p.AddPolygon(Points(a));
            switch (c) {
                case 'A':
                    add(new float[]{0,100,27,0,73,0,100,100,72,100,68,79,32,79,27,100});
                    add(new float[]{38,58,48,21,52,21,62,58});
                    break;
                case 'B':
                    add(new float[]{2,0,79,0,96,16,96,39,85,50,99,61,99,83,82,100,2,100});
                    add(new float[]{30,20,64,20,70,26,70,36,64,41,30,41});
                    add(new float[]{30,60,66,60,72,66,72,75,66,80,30,80});
                    break;
                case 'C':
                    add(new float[]{99,34,72,34,72,27,66,21,34,21,27,28,27,72,34,79,
                                    66,79,72,73,72,66,99,66,99,82,81,100,18,100,0,82,0,18,
                                    18,0,81,0,99,18});
                    break;
                case 'E':
                    add(new float[]{1,0,99,0,93,21,28,21,28,40,85,40,85,60,28,60,28,79,93,79,99,100,1,100});
                    break;
                case 'G':
                    add(new float[]{100,31,73,31,65,21,35,21,27,29,27,71,35,79,74,79,
                                    74,63,51,63,51,44,100,44,100,100,18,100,0,82,0,18,
                                    18,0,82,0,100,18});
                    break;
                case 'I':
                    add(new float[]{2,0,98,0,98,100,2,100});
                    break;
                case 'L':
                    add(new float[]{1,0,30,0,30,78,96,78,100,100,1,100});
                    break;
                case 'R':
                    add(new float[]{2,0,81,0,98,17,98,48,81,65,100,100,68,100,51,67,29,67,29,100,2,100});
                    add(new float[]{29,21,65,21,71,27,71,40,65,46,29,46});
                    break;
                case 'S':
                    add(new float[]{96,0,96,21,32,21,27,26,27,35,32,40,82,40,99,57,99,83,
                                    82,100,2,100,2,79,67,79,73,73,73,65,68,60,18,60,1,43,
                                    1,17,18,0});
                    break;
                case 'T':
                    add(new float[]{0,0,100,0,100,22,64,22,64,100,36,100,36,22,0,22});
                    break;
                default: throw new ArgumentException("Unknown marquee letter.");
            }
        }

        static void Title(Graphics g, string title, int y, int w, int h) {
            float span=0;
            const float gap = .115f;
            foreach (char letter in title) span += (letter=='I'? .35f : 1f) + gap;
            float unit=w/(span-gap), left=(Width-w)/2;
            using (var type = new GraphicsPath(FillMode.Alternate)) {
                foreach (char c in title) {
                    float width=unit*(c=='I'?.35f:1f);
                    using (var glyph = new GraphicsPath())
                    using (var m = new Matrix(width/100,0,0,h/100f,left,y)) {
                        Letter(glyph,c);
                        glyph.Transform(m);
                        type.AddPath(glyph,false);
                    }
                    left+=width+gap*unit;
                }
                // Dark keyline, copper extruded edge and the reflection
                // from the painted horizon across the faces of the letters.
                for (int i=7;i>0;i--) {
                    GraphicsState state=g.Save();
                    g.TranslateTransform(0,i);
                    using (var edge = new Pen(i>5?C(0x09060b):C(i==5?0xed8328:0x692607),5)) {
                        edge.LineJoin=LineJoin.Round;
                        g.DrawPath(edge,type);
                    }
                    g.Restore(state);
                }
                using (var outer = new Pen(C(0x241312),5))
                using (var rim = new Pen(C(0xffd78a),2.5f))
                using (var shade = new Pen(C(0x713708),.95f))
                using (var gold = Metal(y,h,0xffffef,0xffcb62,0xd96d11,0xffe78b,0xb94208)) {
                    outer.LineJoin=rim.LineJoin=LineJoin.Round;
                    g.DrawPath(outer,type);
                    g.DrawPath(rim,type);
                    ColorBlend bands=gold.InterpolationColors;
                    bands.Positions=new float[]{0,.29f,.49f,.54f,1};
                    gold.InterpolationColors=bands;
                    g.FillPath(gold,type);
                    g.DrawPath(shade,type);
                    GraphicsState st = g.Save();
                    g.SetClip(type,CombineMode.Intersect);
                    g.TranslateTransform(0,1.4f);
                    using (var shine = new Pen(Color.FromArgb(185,255,251,192),1.6f))
                        g.DrawPath(shine,type);
                    g.Restore(st);
                }
            }
        }

        static void Spark(Graphics g, float x, float y) {
            Halo(g,x,y,70,34,Color.FromArgb(160,255,198,85));
            Halo(g,x,y,154,4,Color.FromArgb(142,255,205,126));
            Poly(g,Color.FromArgb(219,255,251,201),x-26,y,x-2,y-1,x,y-13,x+2,y-1,
                 x+26,y,x+2,y+1,x,y+13,x-2,y+1);
            g.FillEllipse(Brushes.White,x-2.2f,y-2.2f,4.4f,4.4f);
        }

        static void Backglass(Graphics g, string path) {
            Rect(g,Coal,0,0,Width,250);
            if (File.Exists(path)) {
                using (var bg = Image.FromFile(path)) {
                    // Only the horizontal aperture is visible on the cabinet.
                    g.DrawImage(bg,new Rectangle(0,0,Width,250),0,26,bg.Width,555,GraphicsUnit.Pixel);
                }
            }
            using (var shade = new LinearGradientBrush(new PointF(0,216),new PointF(0,251),
                       Color.Transparent,Color.FromArgb(182,1,6,10)))
                g.FillRectangle(shade,0,216,Width,34);
            Halo(g,Width/2,121,620,236,Color.FromArgb(59,90,46,24));
            Title(g,"BATTLESTAR",45,401,49);
            Title(g,"GALACTICA",112,440,60);
            Spark(g,378,45); Spark(g,716,112);
            Engrave(g,"FLIGHT TEST",560,210,18,19,Paper);
            for (int s=-1;s<=1;s+=2) {
                for (int k=0;k<3;k++) {
                    float x=560+s*118, y=205+k*5;
                    int span=94-k*14;
                    Poly(g,k==0?Gold:C(0xc36e2b),x,y,x+s*span,y,x+s*(span-6),y+2,x,y+2);
                }
            }
        }

        internal static void Beacons(Graphics g, int t) {
            // A brief glint on power-up. The lamps cycle once per activation.
            if (t<=0 || t>=88) return;
            float envelope=(float)Math.Sin(t*Math.PI/88);
            for (int k=0;k<4;k++) {
                int a=(int)(envelope*185*(.5+.5*Math.Cos(t*.21+k*2)));
                int x=new int[]{378,716,1014,60}[k];
                int y=new int[]{45,112,26,112}[k];
                Halo(g,x,y,k<2?112:40,k<2?9:30,Color.FromArgb(a,255,196,66));
                Halo(g,x,y,12,12,Color.FromArgb(a,255,246,199));
            }
            for (int n=0;n<6;n++) {
                float x=964+n*13, y=162-n*6;
                float d=(float)Math.Cos(t*.33+n*.9);
                int a=(int)(envelope*215*Math.Pow((1+d)/2,4));
                Halo(g,x,y,17,10,Color.FromArgb(a,255,199,66));
            }
        }

        static void Screw(Graphics g, int x, int y, int slant) {
            using (var b = Metal(y-5,10,0xa0aab2,0x435461,0x18212b)) {
                g.FillEllipse(Brushes.Black,x-6,y-6,12,12);
                g.FillEllipse(b,x-4.5f,y-4.5f,9,9);
                Line(g,Coal,1.5f,x-3,y-2*slant,x+3,y+2*slant);
            }
        }

        static void Frame(Graphics g, int x, int y, int w, int h) {
            Plate(g,x,y,w,h,12,0x738493,0x060c10);
            Plate(g,x+2,y+2,w-4,h-4,11,0x131d28,0x445364,0x222e38,0x0d141c);
            Plate(g,x+6,y+6,w-12,h-12,8,0x030810,0x121d2b,0x0a131f,0x09121c);
            Plate(g,x+8,y+8,w-16,h-16,7,0x35485b);
            for (int s=0;s<2;s++) {
                int xx=s==0?x+19:x+w-19;
                Screw(g,xx,y+19,s==0?-1:1); Screw(g,xx,y+h-19,s==0?1:-1);
            }
        }

        static void Heading(Graphics g, string value, int x, int w) {
            float mid=x+w/2;
            float end=mid-value.Length*6.5f-21;
            for (int s=0;s<2;s++) {
                float a=s==0?x+40:mid*2-end, b=s==0?end:x+w-40;
                if (a>=b) continue;
                Line(g,C(0x6f5335),1,a,355,b,355);
                Line(g,C(0x413523),1,a,358,b,358);
                Poly(g,Gold,b-5,354,b,354,b,358,b-5,358);
            }
            Engrave(g,value,mid,356,17,13,Gold);
        }

        internal static Bitmap Background(int width, int height, string image) {
            var result=new Bitmap(width,height);
            using (Graphics g=Graphics.FromImage(result)) {
                Setup(g); g.ScaleTransform(width/(float)Width,height/(float)Height);
                g.Clear(Coal);
                using (var b = Metal(245,500,0x536478,0x263849,0x17202d,0x111a24))
                    g.FillRectangle(b,0,246,Width,500);
                var r=new Random(1984);
                for (int i=308;i<Height;i++)
                    Rect(g,Color.FromArgb(r.Next(6,22),i%2==0?Color.White:Color.Black),0,i,Width,1);
                // Supersample the fine edges of the extruded lettering.
                using (var glass=new Bitmap(Width*2,500)) {
                    using (var gg=Graphics.FromImage(glass)) {
                        Setup(gg);
                        gg.ScaleTransform(2,2);
                        Backglass(gg,image);
                    }
                    g.DrawImage(glass,new Rectangle(0,0,Width,250));
                }
                Plate(g,0,250,Width,5,0x030610,0xcda874,0x735031,0x27160a);
                Plate(g,0,255,Width,51,0x080c14,0x121723,0x0a111b,0x050910);
                Plate(g,0,307,Width,5,0x0e161f,0x748796,0x222b35);
                for (int s=0; s<=1; s++) {
                    for (int i=0;i<7;i++) {
                        int x=s==0?30+i*9:Width-30-i*9;
                        Line(g,C(0x354451),3,x-4,287,x+3,273);
                        Line(g,C(0x090c13),2,x-5,286,x+2,272);
                    }
                    int dx=s==0?0:Width-13;
                    for (int i=338;i<714;i+=8) {
                        Rect(g,C(0x080e15),dx,i,13,3);
                        Rect(g,C(0x424d56),dx,i+3,13,1);
                    }
                }
                Frame(g,24,326,617,282);
                Frame(g,656,326,440,282);
                Frame(g,24,620,1072,106);
            }
            return result;
        }
    }
}
