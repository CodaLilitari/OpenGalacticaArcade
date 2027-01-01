// Build with the .NET Framework C# compiler. See build.ps1.
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;

namespace OpenGalacticaArcade {
    internal static class Runtime {
        public static readonly string Home = Path.GetFullPath(
            Environment.GetEnvironmentVariable("OGA_HOME") ??
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                         "OpenGalacticaArcade"));
        public static readonly string Folder = Path.Combine(Home, "win64-31317-1");
        public static readonly string Python = Path.Combine(Folder, "python.exe");
        public static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
        public static bool Ready {
            get { return File.Exists(Python) && File.Exists(Path.Combine(Folder, "installed.txt")); }
        }

        // The PSF embeddable distribution and unmodified wheels from PyPI.
        // No game, footage, recording or upscaling model is fetched here.
        class Part {
            internal readonly string Name, Url, Hash;
            internal Part(string name, string url, string hash) {
                Name = name;
                Url = url;
                Hash = hash;
            }
        }

        static readonly Part[] Files = {
            new Part("Python 3.13.17",
                "https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip",
                "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38"),
            new Part("PyAV 18.1.1",
                "https://files.pythonhosted.org/packages/a7/7a/0fbac30a189599d32a9cb8439b38b95521c091e041c3736d2a0c947c7f10/av-18.1.1-cp311-abi3-win_amd64.whl",
                "2f93f859e0705abe2958889ef08699db44a3ff11964e1bbe2a6beb95a680e248"),
            new Part("pygame-ce 2.5.9",
                "https://files.pythonhosted.org/packages/11/09/c5a3acf4b001138939693fa1c084501fd8d22e755496796bb6000c4fee54/pygame_ce-2.5.9-cp313-cp313-win_amd64.whl",
                "e6f745a7ab47d6135a87890aedf24191f2e25342006e8ee0658506ef9fbb1b34"),
            new Part("Lupa 2.9",
                "https://files.pythonhosted.org/packages/65/64/68ca13fea727fcea77f94ae058deaeffe27a8b6a15149938f7d676775a65/lupa-2.9-cp313-cp313-win_amd64.whl",
                "181cc078be6620f38c53019bfd0b9fcf5155cd77fca4a0a148657eae622d76fe")
        };

        static string Digest(string path) {
            using (SHA256 hash = SHA256.Create())
            using (Stream stream = File.OpenRead(path))
                return BitConverter.ToString(hash.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
        }

        internal static async Task Install(Action<string> progress) {
            if (Ready) return;
            if (!Environment.Is64BitOperatingSystem)
                throw new Exception("Use the Python instructions on this computer.");
            if (Directory.Exists(Folder))
                throw new Exception("An incomplete runtime already exists. Move it aside first. " + Folder);
            Directory.CreateDirectory(Home);
            string stage = Path.Combine(Home, "setup-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(stage);
            try {
                ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
                foreach (Part part in Files) {
                    progress("Installing " + part.Name);
                    string temp = Path.Combine(stage, "download.zip");
                    using (var client = new WebClient()) {
                        client.Headers.Add("User-Agent", "OpenGalacticaArcade");
                        await client.DownloadFileTaskAsync(new Uri(part.Url), temp);
                    }
                    if (Digest(temp) != part.Hash)
                        throw new InvalidDataException("Checksum mismatch for " + part.Name);
                    await Task.Run(() => Extract(temp, stage));
                    File.Delete(temp);
                }
                File.WriteAllText(Path.Combine(stage, "installed.txt"),
                                  "OpenGalacticaArcade. Local runtime only.");
                Directory.Move(stage, Folder);
            } finally {
                if (Directory.Exists(stage)) Directory.Delete(stage, true);
            }
        }

        static void Extract(string zip, string root) {
            // None of these wheels needs a build step or an install script.
            string prefix = Path.GetFullPath(root) + Path.DirectorySeparatorChar;
            using (var file = ZipFile.OpenRead(zip)) {
                foreach (ZipArchiveEntry item in file.Entries) {
                    if (item.Name.Length == 0) continue;
                    string path = Path.GetFullPath(Path.Combine(root,item.FullName));
                    if (!path.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Unexpected path in the runtime.");
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    item.ExtractToFile(path);
                }
            }
        }

        internal static string Quote(string arg) {
            // All paths are passed as arguments to python.exe, without a shell.
            if (arg.IndexOf('"') >= 0 || arg.IndexOf('\0') >= 0)
                throw new ArgumentException("Check the path and remove stray quotation marks.");
            string tail = arg.Substring(arg.TrimEnd('\\').Length);
            return "\"" + arg + tail + "\"";
        }

        internal static ProcessStartInfo Command(string[] args) {
            if (!Ready) throw new Exception("The local runtime has not been installed.");
            string app = Path.Combine(Root, "galactica.py");
            if (!File.Exists(app)) throw new Exception("Extract the entire release and keep galactica.py beside the launcher.");
            // The embeddable interpreter starts in isolated mode. Only add
            // the source directory next to this program, never the media path.
            string bootstrap = "import runpy,sys,os;sys.argv.pop(0);sys.path.insert(0,os.path.dirname(sys.argv[0]));runpy.run_path(sys.argv[0],run_name='__main__')";
            string command = "-I -B -X utf8 -u -c " + Quote(bootstrap) + " " + Quote(app);
            foreach (string arg in args) command += " " + Quote(arg);
            var p = new ProcessStartInfo(Python, command);
            p.UseShellExecute = false;
            p.WorkingDirectory = Home;
            p.CreateNoWindow = true;
            p.RedirectStandardError = p.RedirectStandardOutput = true;
            p.StandardOutputEncoding = p.StandardErrorEncoding = Encoding.UTF8;
            return p;
        }

        internal static int Run(string[] args, out string message) {
            using (var proc = Process.Start(Command(args))) {
                var stdout = proc.StandardOutput.ReadToEndAsync();
                var stderr = proc.StandardError.ReadToEndAsync();
                proc.WaitForExit();
                message = (stdout.Result + Environment.NewLine + stderr.Result).Trim();
                return proc.ExitCode;
            }
        }
    }
}
