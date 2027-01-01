using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace OpenGalacticaArcade {
    sealed class Start : Form {
        readonly Color light = Color.FromArgb(243,242,220);
        readonly Color gold = Color.FromArgb(255,178,54);
        readonly Color cyan = Color.FromArgb(86,226,236);
        readonly Button play = new Button(), check = new Button();
        readonly RadioButton desktop = new RadioButton(), machine = new RadioButton();
        readonly TextBox path = new TextBox(), video = new TextBox();
        readonly CheckBox mouse = new CheckBox(), quiet = new CheckBox(), full = new CheckBox();
        readonly Button selectVideo = new Button();
        readonly Label files = new Label(), film = new Label(), info = new Label();
        readonly string config = Path.Combine(Runtime.Home, "choices.txt");
        string driverPath = "", romPath = "";
        bool cabinet, waiting;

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
                Application.Run(new Start());
                return 0;
            } catch (Exception ex) {
                if (args.Length == 0) MessageBox.Show(ex.Message, "OpenGalacticaArcade");
                else Console.Error.WriteLine(ex.Message);
                return 1;
            }
        }

        void Place(Control c, int x, int y, int w, int h, string text) {
            Controls.Add(c);
            c.SetBounds(x,y,w,h);
            c.Text = text;
            c.ForeColor = light;
            if (c is Button) {
                Button b = (Button)c;
                b.FlatStyle = FlatStyle.Flat;
                b.FlatAppearance.BorderColor = Color.FromArgb(81,122,151);
                b.BackColor = Color.FromArgb(17,42,61);
            } else if (c is TextBox) {
                c.BackColor = Color.FromArgb(18,38,52);
                c.ForeColor = Color.White;
            }
        }

        void TextLine(int y, string text, Color color, int size) {
            var line = new Label();
            Place(line,30,y,586,size*2+10,text);
            line.ForeColor = color;
            line.Font = new Font("Consolas", size, FontStyle.Bold);
        }

        Start() {
            Text = "OpenGalacticaArcade";
            BackColor = Color.FromArgb(6,16,25);
            Font = new Font("Segoe UI", 10);
            ClientSize = new Size(658,548);
            AutoScaleMode = AutoScaleMode.Dpi;
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            TextLine(19, "BATTLESTAR  GALACTICA", gold, 23);
            TextLine(65, "FLIGHT TEST     /     OPEN GALACTICA ARCADE", cyan, 11);
            Place(desktop,32,107,283,30,"Desktop   /   Video recording");
            Place(machine,326,107,298,30,"Cabinet   /   Rebuilt disc in MAME");
            Place(files,32,157,570,23,"ROM folder");
            Place(path,32,183,480,28,"");
            var browse = new Button();
            Place(browse,525,180,99,32,"Choose...");
            Place(film,32,233,584,23,"Complete recording   (MP4, MOV, M4V, MKV)");
            Place(video,32,259,480,28,"");
            Place(selectVideo,525,256,99,32,"Choose...");
            Place(mouse,32,308,192,30,"Mouse steering");
            Place(quiet,244,308,150,30,"No sound");
            Place(full,442,308,178,30,"Full screen");
            Place(info,32,354,592,82,"");
            info.ForeColor = cyan;
            Place(check,32,439,181,44,"Check files");
            Place(play,227,439,397,44,"Launch");
            play.BackColor = gold;
            play.ForeColor = BackColor;
            play.Font = new Font("Segoe UI",12,FontStyle.Bold);
            Place(new Label(),32,500,601,32,"Select 1 to 4    /    Space fires    /    X boosts    /    H instructions    /    Esc exits");
            AcceptButton = play;
            browse.Click += (s,e) => Pick(false);
            selectVideo.Click += (s,e) => Pick(true);
            play.Click += (s,e) => Launch(false);
            check.Click += (s,e) => Launch(true);
            FormClosing += (s,e) => { if (waiting) e.Cancel = true; };
            desktop.CheckedChanged += (s,e) => { if (desktop.Checked) ChangeMode(); };
            machine.CheckedChanged += (s,e) => { if (machine.Checked) ChangeMode(); };
            int selected = 0;
            if (File.Exists(config)) {
                string[] lines = File.ReadAllLines(config);
                if (lines.Length == 7) {
                    romPath = lines[0]; driverPath = lines[1]; video.Text = lines[2];
                    mouse.Checked = lines[3]=="1"; quiet.Checked = lines[4]=="1";
                    full.Checked = lines[5]=="1"; selected = lines[6]=="1" ? 1 : 0;
                }
            }
            path.Text = romPath;
            if (selected==0) desktop.Checked = true;
            else machine.Checked = true;
        }

        void UpdatePaths() {
            if (cabinet) driverPath = path.Text.Trim();
            else romPath = path.Text.Trim();
        }

        void ChangeMode() {
            UpdatePaths();
            cabinet = machine.Checked;
            desktop.ForeColor = cabinet ? light : gold;
            machine.ForeColor = cabinet ? gold : light;
            files.Text = cabinet ? "Cabinet folder containing prototypes.exe" :
                                    "ROM folder containing bsgalac.zip and firefox.zip";
            video.Visible = selectVideo.Visible = !cabinet;
            film.Text = cabinet ? "Both ROM sets and bsgalac.chd must already be in the driver's roms folder." :
                                  "Complete recording   (MP4, MOV, M4V, MKV)";
            path.Text = cabinet ? driverPath : romPath;
            info.Text = cabinet ? "Choose Red's bsgalac build of MAME. The launcher keeps a separate profile for Flight Test." :
                                  "Choose your own files. The original interleaved recording plays directly. You can also use a compatible 2x copy.";
        }

        void Pick(bool movie) {
            using (var d = new OpenFileDialog()) {
                d.Title = movie ? "Select the recording" : (cabinet ? "Select prototypes.exe" : "Select bsgalac.zip");
                d.Filter = movie ? "Video|*.mp4;*.m4v;*.mov;*.mkv" :
                           (cabinet ? "Cabinet driver|prototypes.exe" : "Game image|bsgalac.zip");
                d.RestoreDirectory = true;
                if (d.ShowDialog(this)!=DialogResult.OK) return;
                if (movie) video.Text = d.FileName;
                else path.Text = Path.GetDirectoryName(d.FileName);
            }
        }

        async void Launch(bool verify) {
            if (waiting) return;
            UpdatePaths();
            if (!Directory.Exists(path.Text.Trim()) || (!cabinet && !File.Exists(video.Text.Trim()))) {
                info.Text = "Choose the local files above before continuing.";
                return;
            }
            if (!Runtime.Ready && MessageBox.Show(this,
                "Install the private player runtime in " + Runtime.Home + "?\n\n" +
                "This downloads about 52 MiB of Python, PyAV, pygame-ce and Lupa from python.org and PyPI. " +
                "Allow 200 MiB of free space. No system installation, game files or media downloads.",
                Text, MessageBoxButtons.OKCancel, MessageBoxIcon.Question) != DialogResult.OK) return;
            waiting = true;
            Enabled = false;
            try {
                await Runtime.Install(t => info.Text=t);
                var a = new List<string>();
                if (cabinet) a.AddRange(new[] { "--cabinet", driverPath });
                else a.AddRange(new[] { "--roms", romPath, "--video", video.Text.Trim() });
                if (mouse.Checked) a.Add("--mouse");
                if (full.Checked) a.Add("--fullscreen");
                if (quiet.Checked) a.Add("--quiet");
                if (verify) a.Add("--check");
                File.WriteAllLines(config, new[] { romPath, driverPath, video.Text.Trim(),
                    mouse.Checked?"1":"0", quiet.Checked?"1":"0", full.Checked?"1":"0", cabinet?"1":"0" });
                info.Text = "Checking your files...";
                string report = "";
                if (!verify) WindowState = FormWindowState.Minimized;
                int result = await Task.Run(() => Runtime.Run(a.ToArray(), out report));
                if (result != 0) {
                    WindowState = FormWindowState.Normal;
                    info.Text = "Could not start. Check that the selected files belong to the July build.";
                    MessageBox.Show(this,report.Length==0?"Player exit code " + result:report,Text);
                } else info.Text = verify ? report : "Flight ended. Ready for another mission.";
            } catch (Exception ex) {
                WindowState = FormWindowState.Normal;
                info.Text = "Setup stopped. " + ex.Message;
            } finally {
                waiting = false;
                Enabled = true;
                if (WindowState==FormWindowState.Minimized) WindowState = FormWindowState.Normal;
            }
        }
    }
}
