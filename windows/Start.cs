using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyTitle("OpenGalacticaArcade")]
[assembly: System.Reflection.AssemblyDescription("Flight Test")]
[assembly: System.Reflection.AssemblyProduct("OpenGalacticaArcade")]
[assembly: System.Reflection.AssemblyVersion("0.2.0.0")]

namespace OpenGalacticaArcade {
    sealed class Start : Form {
        readonly string config = Path.Combine(Runtime.Home, "choices.txt");
        readonly PanelKey[] pages = new PanelKey[3], switches = new PanelKey[6];
        readonly List<PanelKey> deck = new List<PanelKey>();
        readonly PanelKey file, film, check, play;
        readonly Bitmap background;
        readonly Icon badge;
        readonly float sx, sy;
        readonly ToolTip help = new ToolTip();
        readonly Timer lights = new Timer { Interval=54 };
        int step;
        string driverPath = "", romPath = "", videoPath = "";
        string report = "", detail = "";
        Color lamp = Art.Gold;
        bool cabinet, guide, waiting, mouse, quiet, full;

        [STAThread]
        public static int Main(string[] args) {
            try {
                if (args.Length == 1 && args[0] == "--install-runtime") {
                    Runtime.Install(Console.WriteLine).GetAwaiter().GetResult();
                    return 0;
                }
                if (args.Length > 0) {
                    string output;
                    int code = Runtime.Run(args, out output);
                    Console.WriteLine(output);
                    return code;
                }
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                using (var app = new Start()) Application.Run(app);
                return 0;
            } catch (Exception ex) {
                if (args.Length == 0) MessageBox.Show(ex.Message, "OpenGalacticaArcade");
                else Console.Error.WriteLine(ex.Message);
                return 1;
            }
        }

        [DllImport("dwmapi.dll")]
        static extern int DwmSetWindowAttribute(IntPtr hwnd, int attribute, ref int value, int size);

        protected override void OnHandleCreated(EventArgs e) {
            base.OnHandleCreated(e);
            // The normal title bar and its buttons stay native. Earlier Windows
            // versions ignore the two optional Windows 11 caption colors.
            if (!SystemInformation.HighContrast && FormBorderStyle!=FormBorderStyle.None) {
                int space=ColorTranslator.ToWin32(Art.Coal), type=ColorTranslator.ToWin32(Art.Paper);
                DwmSetWindowAttribute(Handle,35,ref space,4);
                DwmSetWindowAttribute(Handle,36,ref type,4);
            }
        }

        static float DisplayScale() {
            using (var desktop=Graphics.FromHwnd(IntPtr.Zero))
                return Math.Max(1f,Math.Min(2f,desktop.DpiX/96f));
        }

        Start() : this(Screen.FromPoint(Cursor.Position).WorkingArea,DisplayScale()) {}

        Start(System.Drawing.Rectangle area, float dpi) {
            Text = "OpenGalacticaArcade   /   Flight Test";
            badge=Icon.ExtractAssociatedIcon(typeof(Start).Assembly.Location);
            if (badge!=null) Icon=badge;
            BackColor = Art.Coal;
            AutoScaleMode = AutoScaleMode.None;
            DoubleBuffered = true;
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            float scale = Math.Min(dpi,Math.Min((area.Width-24f*dpi)/Art.Width,
                                                (area.Height-60f*dpi)/Art.Height));
            ClientSize = new Size((int)(Art.Width*scale),(int)(Art.Height*scale));
            sx = ClientSize.Width/(float)Art.Width;
            sy = ClientSize.Height/(float)Art.Height;
            background = Art.Background(ClientSize.Width,ClientSize.Height,
                                        Path.Combine(Runtime.Root,"windows","Marquee.png"));
            ReadChoices();
            pages[0]=AddKey(KeyFace.Tab,Mark.Monitor,113,256,278,50,"DESKTOP",()=>Page(0));
            pages[1]=AddKey(KeyFace.Tab,Mark.Arcade,391,256,280,50,"CABINET",()=>Page(1));
            pages[2]=AddKey(KeyFace.Tab,Mark.Guide,671,256,336,50,"PILOT'S GUIDE",()=>Page(2));

            file=AddKey(KeyFace.Selector,Mark.Chip,53,381,559,80,"Game image",()=>Pick(false));
            film=AddKey(KeyFace.Selector,Mark.Film,53,472,559,80,"Disc recording",()=>Pick(true));
            string[] values={"KEYS + STICK","MOUSE","WINDOW","FULL SCREEN","ON","OFF"};
            string[] groups={"Steering","Display","Sound"};
            for (int i=0;i<6;i++) {
                int index=i;
                var k=AddKey(KeyFace.Switch,Mark.Disc,810+i%2*129,387+i/2*68,124,48,
                             values[i],()=>Switch(index));
                k.AccessibleName=groups[i/2]+" "+values[i].ToLowerInvariant();
                switches[i]=k;
            }
            check=AddKey(KeyFace.Test,Mark.Scope,555,640,190,66,"CHECK FILES",()=>Launch(true));
            play=AddKey(KeyFace.Launch,Mark.Arrow,756,635,316,76,"LAUNCH",()=>Launch(false));
            AcceptButton=play;
            ActiveControl=play;
            help.SetToolTip(check,"Verify the local game chips and the selected transfer.");
            help.SetToolTip(pages[0],"Read the interleaved recording directly.");
            help.SetToolTip(pages[1],"Run the cabinet program in Red's MAME driver.");
            help.SetToolTip(pages[2],"Flight instructions and keyboard controls. F1 opens or closes the guide.");
            help.SetToolTip(switches[1],"Steer with the mouse. Left fires and right boosts.");
            help.SetToolTip(switches[0],"Use the arrow keys, WASD or a joystick.");
            AllowDrop=true;
            DragEnter+=Offer;
            DragDrop+=Drop;
            FormClosing+=(s,e)=>{ if (waiting) e.Cancel=true; };
            lights.Tick+=(s,e)=>{
                step++;
                if (step>=88 || waiting || WindowState==FormWindowState.Minimized) lights.Stop();
                Invalidate(new System.Drawing.Rectangle(0,0,ClientSize.Width,(int)(sy*250)));
            };
            Activated+=(s,e)=>{
                if (!waiting && SystemInformation.IsMenuAnimationEnabled) { step=0; lights.Start(); }
            };
            Deactivate+=(s,e)=>{ step=0; lights.Stop(); };
            RefreshFiles();
        }

        protected override void Dispose(bool disposing) {
            if (disposing) {
                if (background!=null) background.Dispose();
                if (badge!=null) badge.Dispose();
                lights.Dispose();
                help.Dispose();
            }
            base.Dispose(disposing);
        }

        PanelKey AddKey(KeyFace type, Mark mark, int x, int y, int w, int h, string text, Action click) {
            var key=new PanelKey { Text=text, AccessibleName=text, Face=type,
                                   Mark=mark, KeyWidth=w, KeyHeight=h, TabIndex=Controls.Count };
            key.SetBounds((int)Math.Round(x*sx),(int)Math.Round(y*sy),
                          (int)Math.Round(w*sx),(int)Math.Round(h*sy));
            key.Click+=(s,e)=>click();
            if (type==KeyFace.Selector || type==KeyFace.Switch) deck.Add(key);
            Controls.Add(key);
            return key;
        }

        protected override void OnPaintBackground(PaintEventArgs e) {
            if (background!=null) e.Graphics.DrawImageUnscaled(background,0,0);
            else e.Graphics.Clear(Art.Coal);
        }

        protected override void OnPaint(PaintEventArgs e) {
            base.OnPaint(e);
            var state=e.Graphics.Save();
            Art.Setup(e.Graphics);
            e.Graphics.ScaleTransform(sx,sy);
            if (e.ClipRectangle.Top<250*sy) Art.Beacons(e.Graphics,step);
            if (e.ClipRectangle.Bottom>310*sy)
                Art.Instruments(e.Graphics,guide,cabinet,file!=null && film!=null &&
                                file.Present && film.Present,report,detail,lamp);
            e.Graphics.Restore(state);
        }

        void Status(string label, string second, Color color) {
            report=label;
            detail=second;
            lamp=color;
            AccessibleDescription=label+". "+second;
            check.AccessibleDescription=AccessibleDescription;
            Invalidate();
        }

        void ReadChoices() {
            if (!File.Exists(config)) return;
            string[] lines=File.ReadAllLines(config);
            if (lines.Length!=7) return;
            romPath=lines[0];
            driverPath=lines[1];
            videoPath=lines[2];
            mouse=lines[3]=="1";
            quiet=lines[4]=="1";
            full=lines[5]=="1";
            cabinet=lines[6]=="1";
        }

        void SaveChoices() {
            File.WriteAllLines(config,new[] { romPath,driverPath,videoPath,
                mouse?"1":"0",quiet?"1":"0",full?"1":"0",cabinet?"1":"0" });
        }

        static void SetKey(PanelKey key, bool value) {
            key.Selected=value;
            key.AccessibleDescription=value?"Selected":"Available";
            key.Invalidate();
        }

        void Switch(int n) {
            if (n<2) mouse=n==1;
            else if (n<4) full=n==3;
            else quiet=n==5;
            ShowSwitches();
        }

        void ShowSwitches() {
            bool[] on={!mouse,mouse,!full,full,!quiet,quiet};
            for (int i=0;i<on.Length;i++) SetKey(switches[i],on[i]);
        }

        void Page(int page) {
            if (waiting) return;
            bool last=cabinet;
            guide=page==2 && !guide;
            if (page!=2) cabinet=page==1;
            if (last!=cabinet) RefreshFiles();
            else ShowPage();
        }

        void ShowPage() {
            foreach (var k in deck) k.Visible=!guide;
            for (int i=0;i<3;i++) SetKey(pages[i],i==(guide?2:cabinet?1:0));
            Invalidate();
        }

        void Source(PanelKey key, string title, Mark icon, string path, string hint) {
            key.Text=title;
            key.Mark=icon;
            key.Present=path.Length!=0 && File.Exists(path);
            key.Detail=key.Present?Path.GetFileName(path):hint;
            key.AccessibleName=title+". "+key.Detail;
            key.AccessibleDescription=key.Present?"File selected":"File required";
            help.SetToolTip(key,key.Present?path:hint);
            key.Invalidate();
        }

        void RefreshFiles() {
            if (cabinet) {
                string dir=driverPath;
                Source(file,"Cabinet driver",Mark.Arcade,dir==""?"":Path.Combine(dir,"prototypes.exe"),
                       "Select prototypes.exe");
                Source(film,"Laserdisc image",Mark.Disc,
                       dir==""?"":Path.Combine(dir,"roms","bsgalac","bsgalac.chd"),
                       @"roms\bsgalac\bsgalac.chd");
            } else {
                Source(file,"Game image",Mark.Chip,romPath==""?"":Path.Combine(romPath,"bsgalac.zip"),
                       "bsgalac.zip  (+ firefox.zip if split)");
                Source(film,"Disc recording",Mark.Film,videoPath,"MP4   MOV   M4V   MKV");
            }
            ShowSwitches();
            ShowPage();
            if (file.Present && film.Present)
                Status(cabinet?"CABINET SELECTED":"DESKTOP SELECTED","Check your files or launch the flight.",Art.Ice);
            else if (cabinet)
                Status("CABINET STANDBY","Select the driver with its ROMs and rebuilt disc.",Art.Gold);
            else
                Status("FLIGHT STANDBY","Select the July game image and a full disc recording.",Art.Gold);
        }

        protected override bool ProcessCmdKey(ref Message msg, Keys key) {
            if (!waiting) {
                if (key==Keys.F1 || key==Keys.H || (key==Keys.Escape && guide)) {
                    Page(2);
                    return true;
                }
                if (key==Keys.Escape) { Close(); return true; }
                if (key==Keys.Enter) { Launch(false); return true; }
                if (key==Keys.F5) { Launch(true); return true; }
                if (key==(Keys.Control|Keys.O)) { Pick(file.Present && !film.Present); return true; }
                if (key==(Keys.Control|Keys.V) && Clipboard.ContainsText()) {
                    string path=Clipboard.GetText().Trim().Trim('"');
                    if (Directory.Exists(path)) path=Path.Combine(path,cabinet?"prototypes.exe":"bsgalac.zip");
                    Import(new[]{path});
                    return true;
                }
            }
            return base.ProcessCmdKey(ref msg,key);
        }

        void Pick(bool second) {
            using (var d=new OpenFileDialog()) {
                d.Title=cabinet?(second?"Select bsgalac.chd":"Select prototypes.exe"):
                                 (second?"Select the recording":"Select bsgalac.zip");
                d.Filter=cabinet?(second?"Rebuilt disc|bsgalac.chd":"Cabinet driver|prototypes.exe"):
                                 (second?"Video|*.mp4;*.m4v;*.mov;*.mkv":"Game image|bsgalac.zip");
                d.RestoreDirectory=true;
                if (d.ShowDialog(this)==DialogResult.OK) Import(new[]{d.FileName});
            }
        }

        void Offer(object sender, DragEventArgs e) {
            e.Effect=!waiting && e.Data.GetDataPresent(DataFormats.FileDrop)
                     ?DragDropEffects.Copy:DragDropEffects.None;
        }

        void Drop(object sender, DragEventArgs e) {
            if (waiting) return;
            var paths=e.Data.GetData(DataFormats.FileDrop) as string[];
            if (paths!=null) Import(paths);
        }

        // Accept both halves of a split ROM set together with the video.
        // Validate every path before changing either mode's choices.
        void Import(string[] paths) {
            try {
                string first=null, shared=null, second=null, driver=null, disc=null;
                if (paths.Length<1 || paths.Length>3) throw new ArgumentException();
                foreach (string path in paths) {
                    if (!Path.IsPathRooted(path) || !File.Exists(path)) throw new ArgumentException();
                    string name=Path.GetFileName(path).ToLowerInvariant();
                    string ext=Path.GetExtension(path).ToLowerInvariant();
                    if (name=="bsgalac.zip" && first==null) first=Path.GetDirectoryName(path);
                    else if (name=="firefox.zip" && shared==null) shared=Path.GetDirectoryName(path);
                    else if (name=="prototypes.exe" && driver==null) driver=Path.GetDirectoryName(path);
                    else if (name=="bsgalac.chd" && disc==null) {
                        DirectoryInfo folder=new FileInfo(path).Directory;
                        if (folder==null || folder.Parent==null || folder.Parent.Parent==null ||
                            !folder.Name.Equals("bsgalac",StringComparison.OrdinalIgnoreCase) ||
                            !folder.Parent.Name.Equals("roms",StringComparison.OrdinalIgnoreCase))
                            throw new ArgumentException();
                        disc=folder.Parent.Parent.FullName;
                    } else if (second==null && (ext==".mp4" || ext==".mov" || ext==".m4v" || ext==".mkv"))
                        second=path;
                    else throw new ArgumentException();
                }
                if (shared!=null) {
                    if (driver!=null || disc!=null) throw new ArgumentException();
                    if ((first!=null && !first.Equals(shared,StringComparison.OrdinalIgnoreCase)) ||
                        !File.Exists(Path.Combine(shared,"bsgalac.zip"))) {
                        Status("CHECK ROM FOLDER","Keep bsgalac.zip and firefox.zip together.",Art.Red);
                        return;
                    }
                    first=shared;
                }
                if (first!=null || second!=null) {
                    if (driver!=null || disc!=null) throw new ArgumentException();
                    if (first!=null) romPath=first;
                    if (second!=null) videoPath=second;
                    cabinet=false;
                } else {
                    if (disc!=null && driver!=null && !driver.Equals(disc,StringComparison.OrdinalIgnoreCase))
                        throw new ArgumentException();
                    driverPath=driver??disc;
                    cabinet=true;
                }
                guide=false;
                RefreshFiles();
            } catch (Exception ex) {
                if (!(ex is ArgumentException || ex is IOException || ex is NotSupportedException)) throw;
                Status("CHECK SELECTION",cabinet?@"Use prototypes.exe or its roms\bsgalac\bsgalac.chd.":
                    "Choose bsgalac.zip, a recording, or both.",Art.Red);
            }
        }

        async void Launch(bool verify) {
            if (waiting) return;
            RefreshFiles();
            if (!file.Present || !film.Present) {
                guide=false;
                ShowPage();
                var missing=file.Present?film:file;
                missing.Focus();
                Status("FILE NEEDED",missing.Text+"   /   "+missing.Detail,Art.Gold);
                return;
            }
            if (!Runtime.Ready && MessageBox.Show(this,
                "Install the private player runtime in " + Runtime.Home + "?\n\n" +
                "This downloads about 52 MiB of Python, PyAV, pygame-ce and Lupa from Python.org and PyPI. " +
                "Allow 200 MiB of free space. No system installation, game files or media downloads.",
                Text, MessageBoxButtons.OKCancel, MessageBoxIcon.Question) != DialogResult.OK) return;
            waiting=true;
            Enabled=false;
            try {
                await Runtime.Install(t=>Status("INSTALLING PLAYER",t,Art.Gold));
                var a=new List<string>();
                if (cabinet) a.AddRange(new[]{"--cabinet",driverPath});
                else a.AddRange(new[]{"--roms",romPath,"--video",videoPath});
                if (mouse) a.Add("--mouse");
                if (full) a.Add("--fullscreen");
                if (quiet) a.Add("--quiet");
                if (verify) a.Add("--check");
                SaveChoices();
                Status("CHECKING FILES","Reading the game image and picture timing.",Art.Gold);
                string output="";
                if (!verify) WindowState=FormWindowState.Minimized;
                int result=await Task.Run(()=>Runtime.Run(a.ToArray(),out output));
                if (result!=0) {
                    WindowState=FormWindowState.Normal;
                    Status("CHECK FAILED","Confirm the July build and its matching recording.",Art.Red);
                    MessageBox.Show(this,output.Length==0?"Player exit code "+result:output,Text);
                } else if (verify) {
                    string[] lines=output.Split(new[]{'\r','\n'},StringSplitOptions.RemoveEmptyEntries);
                    string success=lines.Length>1?lines[1]:"The player is ready to start.";
                    Status("READY TO LAUNCH",success,Art.Mint);
                } else Status("FLIGHT ENDED","Ready for another mission.",Art.Mint);
            } catch (Exception ex) {
                WindowState=FormWindowState.Normal;
                Status("SETUP STOPPED",ex.Message,Art.Red);
                MessageBox.Show(this,ex.Message,Text);
            } finally {
                waiting=false;
                Enabled=true;
                if (WindowState==FormWindowState.Minimized) WindowState=FormWindowState.Normal;
            }
        }
    }
}
