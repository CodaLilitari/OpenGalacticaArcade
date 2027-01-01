// Build-time artwork. The icon contains no extracted game graphics.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;

internal static class Badge {
    static Color C(int rgb) { return Color.FromArgb(unchecked((int)0xff000000)|rgb); }

    static void Shape(Graphics g, int rgb, params int[] xy) {
        Point[] p=new Point[xy.Length/2];
        for (int j=0;j<p.Length;j++) p[j]=new Point(xy[2*j],xy[2*j+1]);
        using (var b=new SolidBrush(C(rgb))) g.FillPolygon(b,p);
    }

    static byte[] Draw(int size) {
        const int n=512;
        using (var art=new Bitmap(n,n,PixelFormat.Format32bppArgb))
        using (Graphics g=Graphics.FromImage(art)) {
            g.ScaleTransform(2,2);
            g.SmoothingMode=SmoothingMode.AntiAlias;
            g.PixelOffsetMode=PixelOffsetMode.HighQuality;
            // A flight pin in a stepped metal bezel.
            Shape(g,0x090f1d, 4,43,43,4,213,4,252,43,252,196,196,252,60,252,4,196);
            Shape(g,0x7d96ae, 8,45,45,8,211,8,248,45,248,194,194,248,62,248,8,194);
            Shape(g,0x293e50, 8,134,248,88,248,194,194,248,62,248,8,194);
            Shape(g,0x0a1728, 14,48,48,14,208,14,242,48,242,191,191,242,65,242,14,191);
            Shape(g,0x142944, 16,50,50,16,206,16,240,50,240,87,16,141);
            bool mini=size<=24;
            for (int i=0;i<2;i++) {
                var state=g.Save();
                if (i!=0) { g.TranslateTransform(256,0); g.ScaleTransform(-1,1); }
                Shape(g,0xffc055, 22,77,92,77,102,104,40,104);
                Shape(g,0xffedaa, 22,77,92,77,94,83,26,83);
                Shape(g,0xf79027, 43,116,79,116,92,141,60,141);
                if(!mini) Shape(g,0xe16825, 67,152,91,152,103,176,83,176);
                g.Restore(state);
            }
            Shape(g,0x061122,128,21,159,94,196,120,162,147,128,235,94,147,60,120,97,94);
            Shape(g,0xffedb5,128,27,155,99,187,120,154,144,128,226,102,144,69,120,101,99);
            Shape(g,0xff9821,128,27,155,99,187,120,128,120);
            Shape(g,0xe46b23,187,120,154,144,128,226,128,120);
            Shape(g,0xffbb42,69,120,128,120,128,226,102,144);
            Shape(g,0xfffbdf,128,mini?70:54,139,109,160,120,139,132,128,mini?170:183,117,132,96,120,117,109);
            using (var small=new Bitmap(size,size,PixelFormat.Format32bppArgb))
            using (Graphics canvas=Graphics.FromImage(small))
            using (var bytes=new MemoryStream()) {
                canvas.PixelOffsetMode=PixelOffsetMode.HighQuality;
                canvas.InterpolationMode=InterpolationMode.HighQualityBicubic;
                canvas.DrawImage(art,0,0,size,size);
                small.Save(bytes,ImageFormat.Png);
                return bytes.ToArray();
            }
        }
    }

    public static void Main(string[] args) {
        int[] sizes={16,20,24,32,40,48,64,96,128,256};
        byte[][] frames=Array.ConvertAll(sizes,Draw);
        using (var w=new BinaryWriter(File.Open(args[0],FileMode.CreateNew,FileAccess.Write))) {
            w.Write((ushort)0); w.Write((ushort)1); w.Write((ushort)sizes.Length);
            int offset=6+16*sizes.Length;
            for (int i=0;i<sizes.Length;i++) {
                w.Write((byte)sizes[i]); w.Write((byte)sizes[i]);
                w.Write((ushort)0); w.Write((ushort)1); w.Write((ushort)32);
                w.Write(frames[i].Length); w.Write(offset);
                offset+=frames[i].Length;
            }
            foreach (var frame in frames) w.Write(frame);
        }
    }
}
