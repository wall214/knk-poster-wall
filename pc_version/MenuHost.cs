using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using Microsoft.Win32;

public class MenuHost
{
    private static string Root;
    private static string Tag = "BD1";
    private static int Port = 17840;
    private static DateTime LastPing = DateTime.UtcNow;
    private static List<int> ChildPids = new List<int>();
    private static object ChildLock = new object();
    private static bool Running = true;
    private static JavaScriptSerializer Json = new JavaScriptSerializer();
    private static object PlayLock = new object();
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] private static extern int GetClassName(IntPtr hWnd, StringBuilder lpClassName, int nMaxCount);
    private delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    [DllImport("user32.dll")] private static extern bool EnumChildWindows(IntPtr hWndParent, EnumWindowsProc lpEnumFunc, IntPtr lParam);
    [DllImport("user32.dll")] private static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
    [DllImport("user32.dll")] private static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] private static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
    [DllImport("user32.dll")] private static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] private static extern bool BringWindowToTop(IntPtr hWnd);
    [DllImport("user32.dll")] private static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr hWnd, IntPtr lpdwProcessId);
    [DllImport("user32.dll")] private static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
    [DllImport("kernel32.dll")] private static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] private static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
    [DllImport("user32.dll")] private static extern bool ShowWindowAsync(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] private static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] private static extern bool IsIconic(IntPtr hWnd);
    [DllImport("user32.dll")] private static extern bool AllowSetForegroundWindow(int dwProcessId);
    [DllImport("user32.dll")] private static extern IntPtr GetWindowLongPtr(IntPtr hWnd, int nIndex);
    [DllImport("user32.dll")] private static extern IntPtr SetWindowLongPtr(IntPtr hWnd, int nIndex, IntPtr dwNewLong);
    [DllImport("user32.dll")] private static extern IntPtr SetParent(IntPtr hWndChild, IntPtr hWndNewParent);
    [DllImport("user32.dll")] private static extern IntPtr GetParent(IntPtr hWnd);
    [DllImport("user32.dll")] private static extern bool GetClientRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")] private static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")] private static extern bool ClientToScreen(IntPtr hWnd, ref POINT lpPoint);
    [DllImport("user32.dll")] private static extern IntPtr SetFocus(IntPtr hWnd);
    [DllImport("user32.dll")] private static extern bool PostMessage(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll")] private static extern IntPtr GetWindow(IntPtr hWnd, uint uCmd);
    [DllImport("user32.dll")] private static extern bool RegisterHotKey(IntPtr hWnd, int id, uint fsModifiers, uint vk);
    [DllImport("user32.dll")] private static extern bool UnregisterHotKey(IntPtr hWnd, int id);
    private const int WM_HOTKEY_MSG = 0x0312;
    private const int EMBED_ESC_ID = 0x4B1;
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    private const uint WM_CLOSE = 0x0010;
    private static IntPtr EmbeddedMenuHwnd = IntPtr.Zero;
    private static System.Windows.Forms.Form EmbedForm = null;
    private static System.Windows.Forms.Form BarForm; // legacy unused, kept null
    private static NoActivateWindow BarHook;
    private static System.Windows.Forms.Panel VideoPanel = null;
    private static System.Windows.Forms.Label StatusLabel = null;
    private static System.Windows.Forms.Button ExitBtn = null;
    private static System.Windows.Forms.Panel TopBar = null;
    private static System.Windows.Forms.Panel TopLine = null;
    private static System.Windows.Forms.Timer FollowTimer = null;
    private static readonly ManualResetEventSlim UiReady = new ManualResetEventSlim(false);
    private static bool UiLoopStarted = false;
    private static object UiStartLock = new object();
    private static int PlayGen = 0;

    public static void Main(string[] args)
    {
        Root = Path.GetFullPath(AppDomain.CurrentDomain.BaseDirectory);
        string tagFile = Path.Combine(Root, "KNOKAI_TAG.txt");
        if (File.Exists(tagFile)) Tag = File.ReadAllText(tagFile).Trim();
        string hash = HashTag(Root.ToLowerInvariant());
        string infoFile = Path.Combine(Path.GetTempPath(), "knk_menu_" + hash + ".txt");
        bool createdNew = false;
        using (Mutex mtx = new Mutex(true, "Local\\KnKMenu_" + hash, out createdNew))
        {
            if (!createdNew)
            {
                try
                {
                    string[] lines = File.ReadAllLines(infoFile);
                    if (lines.Length > 0)
                    {
                        int existingPort = int.Parse(lines[0]);
                        OpenBrowser("http://127.0.0.1:" + existingPort + "/index.html");
                        return;
                    }
                }
                catch { }
            }
            if (!FindPort())
            {
                MessageBoxShow("端口被占用，无法启动菜单服务。");
                return;
            }
            File.WriteAllLines(infoFile, new string[] { Port.ToString(), Root });
            try
            {
                HttpListener listener = new HttpListener();
                listener.Prefixes.Add("http://127.0.0.1:" + Port + "/");
                listener.Start();
                LastPing = DateTime.UtcNow;
                Thread timerThread = new Thread(HeartbeatLoop);
                timerThread.IsBackground = true;
                timerThread.Start();
                if (Environment.GetEnvironmentVariable("KNK_NO_BROWSER") != "1") OpenBrowser("http://127.0.0.1:" + Port + "/index.html");
                while (Running)
                {
                    try
                    {
                        HttpListenerContext ctx = listener.GetContext();
                        ThreadPool.QueueUserWorkItem(delegate(object s) { Handle((HttpListenerContext)s); }, ctx);
                    }
                    catch { if (!Running) break; }
                }
            }
            catch (Exception ex)
            {
                try { File.AppendAllText(Path.Combine(Path.GetTempPath(), "knk_menu_error.log"), ex.ToString() + Environment.NewLine); } catch { }
            }
            finally
            {
                try { if (File.Exists(infoFile)) File.Delete(infoFile); } catch { }
            }
        }
    }

    private static void MessageBoxShow(string text)
    {
        try
        {
            var t = Type.GetType("System.Windows.Forms.MessageBox, System.Windows.Forms");
            if (t != null) t.GetMethod("Show", new Type[] { typeof(string) }).Invoke(null, new object[] { text });
        }
        catch { }
    }

    private static string HashTag(string s)
    {
        using (MD5 md5 = MD5.Create())
        {
            byte[] b = md5.ComputeHash(Encoding.UTF8.GetBytes(s));
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < 6; i++) sb.Append(b[i].ToString("x2"));
            return sb.ToString();
        }
    }

    private static bool FindPort()
    {
        for (int p = 17840 + (Tag == "BD2" ? 100 : 0); p < 18050; p++)
        {
            try
            {
                TcpListener l = new TcpListener(IPAddress.Loopback, p);
                l.Start(); l.Stop();
                Port = p;
                return true;
            }
            catch { }
        }
        return false;
    }

    private static void HeartbeatLoop()
    {
        DateTime started = DateTime.UtcNow;
        while (Running)
        {
            Thread.Sleep(15000);
            bool childAlive = false;
            lock (ChildLock)
            {
                for (int i = ChildPids.Count - 1; i >= 0; i--)
                {
                    try { Process p = Process.GetProcessById(ChildPids[i]); if (!p.HasExited) childAlive = true; }
                    catch { ChildPids.RemoveAt(i); }
                }
            }
            if ((DateTime.UtcNow - LastPing).TotalSeconds > 120 && !childAlive && (DateTime.UtcNow - started).TotalSeconds > 30)
            {
                Running = false;
                Environment.Exit(0);
                break;
            }
        }
    }

    private static Dictionary<string, string> MountedDiscs()
    {
        Dictionary<string, string> map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (string key in new string[] { "BD1", "BD2" }) map[key] = null;
        map[Tag] = Root;
        foreach (DriveInfo d in DriveInfo.GetDrives())
        {
            try
            {
                if (!d.IsReady) continue;
                string tf = Path.Combine(d.RootDirectory.FullName, "KNOKAI_TAG.txt");
                if (File.Exists(tf))
                {
                    string t = File.ReadAllText(tf).Trim();
                    if (t == "BD1" || t == "BD2") map[t] = d.RootDirectory.FullName;
                }
            }
            catch { }
        }
        return map;
    }

    private static void Handle(HttpListenerContext ctx)
    {
        try
        {
            string rawPath = ctx.Request.Url.AbsolutePath;
            string path = Uri.UnescapeDataString(rawPath);
            ctx.Response.Headers.Add("Cache-Control", "no-store");
            if (path == "/api/ping")
            {
                LastPing = DateTime.UtcNow;
                WriteJson(ctx, "{\"ok\":true}");
                return;
            }
            if (path == "/api/health")
            {
                WriteJson(ctx, Json.Serialize(new Dictionary<string, object> { { "ok", true }, { "root", Root }, { "tag", Tag }, { "port", Port } }));
                return;
            }
            if (path == "/api/discs")
            {
                WriteJson(ctx, Json.Serialize(MountedDiscs()));
                return;
            }
            if (path == "/api/embed")
            {
                WriteJson(ctx, "{\"active\":" + (GetEmbedPlayerAlive() ? "true" : "false") + "}");
                return;
            }
            if (path == "/api/play" && ctx.Request.HttpMethod == "POST")
            {
                HandlePlay(ctx);
                return;
            }
            if (path == "/api/stop" && ctx.Request.HttpMethod == "POST")
            {
                try { StopDiscPlayers(); } catch { }
                WriteJson(ctx, "{\"ok\":true}");
                return;
            }
            ServeStatic(ctx, path);
        }
        catch (Exception ex)
        {
            try
            {
                ctx.Response.StatusCode = 500;
                WriteText(ctx, ex.Message);
            }
            catch { }
        }
        finally
        {
            try { ctx.Response.OutputStream.Close(); } catch { }
        }
    }

    private static List<IntPtr> FindMenuWindows()
    {
        List<IntPtr> list = new List<IntPtr>();
        try
        {
            EnumWindows(delegate(IntPtr h, IntPtr l)
            {
                if (IsWindowVisible(h))
                {
                    StringBuilder cls = new StringBuilder(64);
                    GetClassName(h, cls, cls.Capacity);
                    StringBuilder title = new StringBuilder(256);
                    int len = GetWindowText(h, title, title.Capacity);
                    if (cls.ToString() == "Chrome_WidgetWin_1" && len > 0)
                    {
                        string t = title.ToString();
                        if (t.StartsWith("空之境界 BD")) list.Add(h);
                    }
                }
                return true;
            }, IntPtr.Zero);
        }
        catch { }
        return list;
    }

    private static IntPtr PickTargetMenu(List<IntPtr> list, Dictionary<string, object> data)
    {
        if (list == null || list.Count == 0) return IntPtr.Zero;
        if (data != null && data.ContainsKey("winW") && data["winW"] != null && data.ContainsKey("winH") && data["winH"] != null)
        {
            try
            {
                double wx = data.ContainsKey("winX") && data["winX"] != null ? Convert.ToDouble(data["winX"]) : -99999;
                double wy = data.ContainsKey("winY") && data["winY"] != null ? Convert.ToDouble(data["winY"]) : -99999;
                double ww = Convert.ToDouble(data["winW"]);
                double wh = Convert.ToDouble(data["winH"]);
                IntPtr best = IntPtr.Zero;
                double bestScore = 1e9;
                foreach (IntPtr h in list)
                {
                    RECT r; GetWindowRect(h, out r);
                    double rw = r.Right - r.Left, rh = r.Bottom - r.Top;
                    double score = Math.Abs(rw - ww) + Math.Abs(rh - wh) + Math.Abs(r.Left - wx) + Math.Abs(r.Top - wy);
                    if (score < bestScore) { bestScore = score; best = h; }
                }
                if (best != IntPtr.Zero && bestScore < 160) return best;
            }
            catch { }
        }
        IntPtr fg = GetForegroundWindow();
        if (fg != IntPtr.Zero && list.Contains(fg)) return fg;
        return list[0];
    }

    private static void MinimizeMenuWindows(List<IntPtr> hwnds)
    {
        foreach (IntPtr h in hwnds) { try { ShowWindow(h, 6); } catch { } } // SW_MINIMIZE
    }

    private static void RestoreMenuWindows(List<IntPtr> hwnds)
    {
        try { AllowSetForegroundWindow(-1); } catch { }
        for (int attempt = 0; attempt < 5; attempt++)
        {
            foreach (IntPtr h in hwnds)
            {
                try
                {
                    if (h == IntPtr.Zero) continue;
                    IntPtr fg = GetForegroundWindow();
                    uint fgTid = GetWindowThreadProcessId(fg, IntPtr.Zero);
                    uint wTid = GetWindowThreadProcessId(h, IntPtr.Zero);
                    uint curTid = GetCurrentThreadId();
                    AttachThreadInput(curTid, fgTid, true);
                    AttachThreadInput(curTid, wTid, true);
                    ShowWindow(h, 9); // SW_RESTORE synchronous
                    BringWindowToTop(h);
                    SetForegroundWindow(h);
                    AttachThreadInput(curTid, wTid, false);
                    AttachThreadInput(curTid, fgTid, false);
                }
                catch { }
            }
            Thread.Sleep(500);
            bool anyIconic = false;
            foreach (IntPtr h in hwnds) { try { if (IsIconic(h)) anyIconic = true; } catch { } }
            if (!anyIconic) return;
        }
    }

    private static void WatchPlayerUntilExit(int pid, int gen, List<IntPtr> minimizedHwnds)
    {
        try { Process p = Process.GetProcessById(pid); p.WaitForExit(); } catch { }
        Thread.Sleep(800);
        int curGen = Interlocked.CompareExchange(ref PlayGen, 0, 0);
        if (gen != curGen) return; // player was intentionally replaced by a newer playback request
        if (minimizedHwnds != null && minimizedHwnds.Count > 0) RestoreMenuWindows(minimizedHwnds);
    }

    private static void StopDiscPlayers()
    {
        HashSet<string> allowedExes = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        allowedExes.Add(Path.GetFullPath(Path.Combine(Root, "player", "mpv", "mpv.exe")));
        try
        {
            foreach (KeyValuePair<string, string> kv in MountedDiscs())
                allowedExes.Add(Path.GetFullPath(Path.Combine(kv.Value, "player", "mpv", "mpv.exe")));
        }
        catch { }

        HashSet<int> tracked = new HashSet<int>();
        lock (ChildLock)
        {
            foreach (int id in ChildPids) tracked.Add(id);
            ChildPids.Clear();
        }

        List<Process> toClose = new List<Process>();
        foreach (Process p in Process.GetProcessesByName("mpv"))
        {
            bool match = tracked.Contains(p.Id);
            if (!match)
            {
                try
                {
                    string exe = Path.GetFullPath(p.MainModule.FileName);
                    if (allowedExes.Contains(exe)) match = true;
                }
                catch { }
            }
            if (match) { try { p.CloseMainWindow(); toClose.Add(p); } catch { } }
        }
        if (toClose.Count > 0)
        {
            for (int i = 0; i < 8; i++)
            {
                Thread.Sleep(120);
                bool anyAlive = false;
                foreach (Process p in toClose) { try { if (!p.HasExited) anyAlive = true; } catch { } }
                if (!anyAlive) break;
            }
            foreach (Process p in toClose)
            {
                try { if (!p.HasExited) p.Kill(); } catch { }
            }
        }
    }

    private static void EnsureUiLoop()
    {
        lock (UiStartLock)
        {
            if (UiLoopStarted) { UiReady.Wait(8000); return; }
            UiLoopStarted = true;
            Thread t = new Thread(delegate()
            {
                try
                {
                    System.Windows.Forms.Application.EnableVisualStyles();
                    BuildEmbedForm();
                    UiReady.Set();
                    System.Windows.Forms.Application.Run(new EmbedAppContext());
                }
                catch (Exception ex)
                {
                    try { File.AppendAllText(Path.Combine(Path.GetTempPath(), "knk_menu_error.log"), "UI loop: " + ex + Environment.NewLine); } catch { }
                    UiReady.Set();
                }
            });
            t.SetApartmentState(ApartmentState.STA);
            t.IsBackground = true;
            t.Start();
            UiReady.Wait(8000);
        }
    }

    private class EmbedAppContext : System.Windows.Forms.ApplicationContext { }

    private static bool GetEmbedPlayerAlive()
    {
        try {
            lock (ChildLock) {
                foreach (int id in ChildPids) {
                    try { Process pr = Process.GetProcessById(id); if (!pr.HasExited) return true; } catch { }
                }
            }
        } catch { }
        return false;
    }

    private static IntPtr FindChromeRenderHwnd(IntPtr menuHwnd)
    {
        IntPtr found = IntPtr.Zero;
        EnumWindowsProc cb = delegate(IntPtr h, IntPtr l)
        {
            StringBuilder sb = new StringBuilder(128);
            GetClassName(h, sb, sb.Capacity);
            if (sb.ToString() == "Chrome_RenderWidgetHostHWND") { found = h; return false; }
            return true;
        };
        try { EnumChildWindows(menuHwnd, cb, IntPtr.Zero); } catch { }
        return found != IntPtr.Zero ? found : menuHwnd;
    }

    private static IntPtr CurEmbedParent = IntPtr.Zero;
    private static int CurLayoutW = -1, CurLayoutH = -1;

    private static void AlignEmbedToParent(IntPtr menuHwnd, int w, int h)
    {
        if (menuHwnd == IntPtr.Zero || EmbedForm == null || EmbedForm.IsDisposed) return;
        IntPtr rcHwnd = FindChromeRenderHwnd(menuHwnd);
        RECT cc; GetClientRect(rcHwnd, out cc);
        w = cc.Right - cc.Left; h = cc.Bottom - cc.Top;
        POINT ptOrg = new POINT { X = 0, Y = 0 };
        ClientToScreen(rcHwnd, ref ptOrg);
        int targetX = ptOrg.X, targetY = ptOrg.Y;
        if (w < 100 || h < 100) return;

        IntPtr eh = EmbedForm.Handle;
        if (CurEmbedParent != rcHwnd || GetParent(eh) != rcHwnd)
        {
            // Reparent and set WS_CHILD only ONCE (never on timer ticks)
            CurEmbedParent = IntPtr.Zero;
            long st = GetWindowLongPtr(eh, -16).ToInt64();
            long nst = (st & ~0x80000000L) | 0x40000000L;
            if (nst != st) SetWindowLongPtr(eh, -16, new IntPtr(nst));
            SetParent(eh, rcHwnd);
            CurEmbedParent = rcHwnd;
            CurLayoutW = -1;
            LayoutEmbed(w, h);
            // Child window X,Y in SetWindowPos is relative to parent CLIENT origin, so (0,0) is exact.
            SetWindowPos(eh, IntPtr.Zero, 0, 0, w, h, 0x0004 | 0x0010); // SWP_NOZORDER | SWP_NOACTIVATE
            return;
        }

        RECT wr; GetWindowRect(eh, out wr);
        // Compare child's screen rect against parent's client-area screen origin + client size
        if (wr.Left != targetX || wr.Top != targetY || (wr.Right - wr.Left) != w || (wr.Bottom - wr.Top) != h)
        {
            SetWindowPos(eh, IntPtr.Zero, 0, 0, w, h, 0x0004 | 0x0010); // once, only on actual geometry mismatch
        }
        if (CurLayoutW != w || CurLayoutH != h) LayoutEmbed(w, h);
    }

    private static void LayoutEmbed(int w, int h)
    {
        if (EmbedForm == null) return;
        if (CurLayoutW == w && CurLayoutH == h) return;
        CurLayoutW = w; CurLayoutH = h;
        EmbedForm.SuspendLayout();
        VideoPanel.SetBounds(0, 35, w, Math.Max(16, h - 35));
        EmbedForm.ResumeLayout(false);
    }

    private static void BuildEmbedForm()
    {
        EmbedForm = new System.Windows.Forms.Form();
        EmbedForm.FormBorderStyle = System.Windows.Forms.FormBorderStyle.None;
        EmbedForm.ShowInTaskbar = false;
        EmbedForm.StartPosition = System.Windows.Forms.FormStartPosition.Manual;
        EmbedForm.BackColor = System.Drawing.Color.FromArgb(12, 10, 13);
        EmbedForm.Text = "空之境界 - 内嵌播放";

        TopBar = new System.Windows.Forms.Panel();
        TopBar.BackColor = System.Drawing.Color.FromArgb(17, 13, 20);
        TopLine = new System.Windows.Forms.Panel();
        TopLine.BackColor = System.Drawing.Color.FromArgb(150, 120, 70);

        StatusLabel = new System.Windows.Forms.Label();
        StatusLabel.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
        StatusLabel.ForeColor = System.Drawing.Color.FromArgb(226, 207, 170);
        StatusLabel.Font = new System.Drawing.Font("Microsoft YaHei UI", 10.5f, System.Drawing.FontStyle.Regular);
        StatusLabel.Text = "空之境界";

        ExitBtn = new System.Windows.Forms.Button();
        ExitBtn.FlatStyle = System.Windows.Forms.FlatStyle.Flat;
        ExitBtn.BackColor = System.Drawing.Color.FromArgb(34, 24, 29);
        ExitBtn.ForeColor = System.Drawing.Color.FromArgb(238, 220, 190);
        ExitBtn.FlatAppearance.BorderColor = System.Drawing.Color.FromArgb(140, 110, 65);
        ExitBtn.Font = new System.Drawing.Font("Microsoft YaHei UI", 9f, System.Drawing.FontStyle.Regular);
        ExitBtn.Text = "返回海报墙  (ESC)";
        ExitBtn.Click += delegate { StopEmbeddedFromUi(); };

        VideoPanel = new System.Windows.Forms.Panel();
        VideoPanel.BackColor = System.Drawing.Color.Black;

        // Put title & return button metadata only (top bar is GDI+ painted on EmbedForm; keep TopBar out of visual tree)
        TopBar.Controls.Add(StatusLabel);
        TopBar.Controls.Add(ExitBtn);
        TopBar.Controls.Add(TopLine);
        EmbedForm.Controls.Add(VideoPanel);

        TopBar.SizeChanged += delegate
        {
            int bw = TopBar.ClientSize.Width;
            StatusLabel.SetBounds(16, 0, Math.Max(80, bw - 210), 34);
            ExitBtn.SetBounds(Math.Max(8, bw - 190), 4, 176, 26);
            TopLine.SetBounds(0, 34, bw, 1);
        };
        TopBar.SetBounds(0, 0, 1280, 35);
        StatusLabel.SetBounds(16, 0, 1280 - 210, 34);
        ExitBtn.SetBounds(1280 - 190, 4, 176, 26);
        TopLine.SetBounds(0, 34, 1280, 1);
        EmbedForm.ClientSize = new System.Drawing.Size(1280, 720);
        CurLayoutW = -1;
        LayoutEmbed(1280, 720);
        // Draw the top bar directly on EmbedForm surface (no child controls -> renders reliably when embedded in Chrome)
        EmbedForm.Paint += delegate(object sender, System.Windows.Forms.PaintEventArgs e)
        {
            try
            {
                e.Graphics.ResetClip();
                int bw = EmbedForm.ClientSize.Width;
                System.Drawing.Drawing2D.SmoothingMode oldSm = e.Graphics.SmoothingMode;
                e.Graphics.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
                using (System.Drawing.Brush bb = new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(18, 14, 21)))
                    e.Graphics.FillRectangle(bb, 0, 0, bw, 35);
                using (System.Drawing.Brush gb = new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(170, 134, 78)))
                    e.Graphics.FillRectangle(gb, 0, 34, bw, 1);
                using (System.Drawing.Brush tb = new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(226, 207, 170)))
                    e.Graphics.DrawString(StatusLabel.Text ?? "空之境界", StatusLabel.Font, tb, 16, 8);
                System.Drawing.Rectangle btnR = new System.Drawing.Rectangle(Math.Max(8, bw - 190), 4, 176, 26);
                using (System.Drawing.Brush bb = new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(34, 24, 29)))
                    e.Graphics.FillRectangle(bb, btnR);
                using (System.Drawing.Pen gp = new System.Drawing.Pen(System.Drawing.Color.FromArgb(140, 110, 65)))
                    e.Graphics.DrawRectangle(gp, btnR);
                using (System.Drawing.Brush txtb = new System.Drawing.SolidBrush(System.Drawing.Color.FromArgb(238, 220, 190)))
                    e.Graphics.DrawString("返回海报墙  (ESC)", ExitBtn.Font, txtb, btnR.X + 40, btnR.Y + 6);
                e.Graphics.SmoothingMode = oldSm;
            }
            catch { }
        };
        EmbedForm.MouseDown += delegate(object sender, System.Windows.Forms.MouseEventArgs e)
        {
            if (e.Button == System.Windows.Forms.MouseButtons.Left && e.Y <= 35 && e.X >= EmbedForm.ClientSize.Width - 200 && e.X <= EmbedForm.ClientSize.Width - 4)
            {
                StopEmbeddedFromUi();
            }
        };
        IntPtr formHandle = EmbedForm.Handle;
        IntPtr forceHandle = VideoPanel.Handle;

        FollowTimer = new System.Windows.Forms.Timer();
        FollowTimer.Interval = 500;
        FollowTimer.Tick += delegate
        {
            try
            {
                if (EmbedForm == null || !EmbedForm.Visible || EmbeddedMenuHwnd == IntPtr.Zero) return;
                if (IsIconic(EmbeddedMenuHwnd)) return;
                AlignEmbedToParent(EmbeddedMenuHwnd, 1280, 720);
            }
            catch { }
        };
    }

    private class NoActivateWindow : System.Windows.Forms.NativeWindow
    {
        protected override void WndProc(ref System.Windows.Forms.Message m)
        {
            if (m.Msg == 0x0021) { m.Result = new IntPtr(3); return; } // WM_MOUSEACTIVATE -> MA_NOACTIVATE
            base.WndProc(ref m);
        }
    }

    private static void ForceFocusHwnd(IntPtr hwnd)
    {
        try
        {
            if (hwnd == IntPtr.Zero) return;
            IntPtr fg = GetForegroundWindow();
            uint fgTid = GetWindowThreadProcessId(fg, IntPtr.Zero);
            uint wTid = GetWindowThreadProcessId(hwnd, IntPtr.Zero);
            uint curTid = GetCurrentThreadId();
            AttachThreadInput(curTid, fgTid, true);
            AttachThreadInput(curTid, wTid, true);
            SetFocus(hwnd);
            SetForegroundWindow(hwnd);
            AttachThreadInput(curTid, wTid, false);
            AttachThreadInput(curTid, fgTid, false);
        }
        catch { }
    }

    private static void PrepareEmbedWindowSync(string title, IntPtr menuHwnd)
    {
        if (StatusLabel.Text != title) StatusLabel.Text = title;        EmbeddedMenuHwnd = menuHwnd;
        if (IsIconic(menuHwnd)) ShowWindow(menuHwnd, 9);
        // Align to final geometry FIRST while hidden, then show once (avoids flashing old pos / menu)
        AlignEmbedToParent(menuHwnd, 1280, 720);
        if (!EmbedForm.Visible) ShowWindow(EmbedForm.Handle, 5); // SW_SHOW
        try { EmbedForm.Invalidate(new System.Drawing.Rectangle(0, 0, EmbedForm.ClientSize.Width, 35), true); } catch { }
        SetEscHotkey(true);
        if (!FollowTimer.Enabled) FollowTimer.Start();
    }

    private static void HideEmbedWindowAsync()
    {
        try
        {
            if (EmbedForm == null || EmbedForm.IsDisposed) return;
            EmbedForm.BeginInvoke(new Action(delegate()
            {
                try
                {
                    FollowTimer.Stop();
                    SetEscHotkey(false);
                    IntPtr mh = EmbeddedMenuHwnd;
                    EmbeddedMenuHwnd = IntPtr.Zero;
                    EmbedForm.Hide();
                    if (mh != IntPtr.Zero && !IsIconic(mh)) ForceFocusHwnd(mh);
                }
                catch { }
            }));
        }
        catch { }
    }

    private static void CloseMpvEmbeddedWindow(IntPtr videoPanelHandle)
    {
        try
        {
            if (videoPanelHandle != IntPtr.Zero)
            {
                IntPtr child = GetWindow(videoPanelHandle, 5);
                if (child != IntPtr.Zero) PostMessage(child, WM_CLOSE, IntPtr.Zero, IntPtr.Zero);
            }
        }
        catch { }
    }

    private static void StopEmbeddedFromUi()
    {
        SetEscHotkey(false);
        IntPtr vp = VideoPanel != null ? VideoPanel.Handle : IntPtr.Zero;
        if (vp != IntPtr.Zero)
        {
            IntPtr child = GetWindow(vp, 5);
            if (child != IntPtr.Zero) PostMessage(child, WM_CLOSE, IntPtr.Zero, IntPtr.Zero);
        }
        HideEmbedWindowAsync();
        Thread t = new Thread(delegate() { Thread.Sleep(350); StopDiscPlayers(); });
        t.IsBackground = true;
        t.Start();
    }

    private static HotKeySink EscHotKey = null;
    private class HotKeySink : System.Windows.Forms.NativeWindow
    {
        public HotKeySink() { CreateHandle(new System.Windows.Forms.CreateParams()); }
        protected override void WndProc(ref System.Windows.Forms.Message m)
        {
            if (m.Msg == WM_HOTKEY_MSG && m.WParam.ToInt32() == EMBED_ESC_ID)
            {
                StopEmbeddedFromUi();
                return; // swallow ESC during embedded playback so menu does not process it
            }
            base.WndProc(ref m);
        }
    }
    private static System.Windows.Forms.Timer EscPollTimer = null;
    private static bool EscWasDown = false;
    [DllImport("user32.dll")] private static extern short GetAsyncKeyState(int vKey);

    private static void SetEscHotkey(bool enable)
    {
        // Local ESC polling (only when menu window is foreground) instead of global hotkey,
        // so pressing ESC in games/other apps is never intercepted or stops playback.
        try
        {
            if (EscHotKey == null) EscHotKey = new HotKeySink(); // message sink only (no RegisterHotKey -> never steals global ESC)
            if (EscPollTimer == null)
            {
                EscPollTimer = new System.Windows.Forms.Timer();
                EscPollTimer.Interval = 90;
                EscPollTimer.Tick += delegate
                {
                    try
                    {
                        if (EmbedForm == null || !EmbedForm.Visible) return;
                        bool down = (GetAsyncKeyState(0x1B) & 0x8000) != 0;
                        bool justPressed = down && !EscWasDown;
                        EscWasDown = down;
                        if (justPressed)
                        {
                            IntPtr fg = GetForegroundWindow();
                            if (fg != IntPtr.Zero && (fg == EmbeddedMenuHwnd || fg == EmbedForm.Handle)) StopEmbeddedFromUi();
                        }
                    }
                    catch { }
                };
            }
            EscWasDown = false;
            if (enable) EscPollTimer.Start();
            else EscPollTimer.Stop();
        }
        catch { }
    }

    private static void WatchEmbeddedPlayer(int pid, int gen, IntPtr videoPanelHandle)
    {
        try
        {
            Process p = Process.GetProcessById(pid);
            // Give mpv render child focus once it appears inside our panel
            for (int i = 0; i < 30; i++)
            {
                if (p.HasExited) break;
                IntPtr child = GetWindow(videoPanelHandle, 5);
                if (child != IntPtr.Zero) { ForceFocusHwnd(child); break; }
                Thread.Sleep(200);
            }
            p.WaitForExit();
        }
        catch { }
        Thread.Sleep(400);
        int curGen = Interlocked.CompareExchange(ref PlayGen, 0, 0);
        if (gen == curGen) HideEmbedWindowAsync();
    }

    private static void BringPlayerToFront(int pid)
    {
        IntPtr hwnd = IntPtr.Zero;
        for (int i = 0; i < 25; i++)
        {
            try
            {
                Process p = Process.GetProcessById(pid);
                if (p.HasExited) return;
                hwnd = p.MainWindowHandle;
                if (hwnd != IntPtr.Zero) break;
            }
            catch { return; }
            Thread.Sleep(200);
        }
        if (hwnd == IntPtr.Zero) return;
        try
        {
            IntPtr fg = GetForegroundWindow();
            uint fgTid = GetWindowThreadProcessId(fg, IntPtr.Zero);
            uint curTid = GetCurrentThreadId();
            AttachThreadInput(curTid, fgTid, true);
            BringWindowToTop(hwnd);
            SetForegroundWindow(hwnd);
            SetWindowPos(hwnd, new IntPtr(-1), 0, 0, 0, 0, 0x0043); // HWND_TOPMOST, NOMOVE|NOSIZE|NOACTIVATE
            AttachThreadInput(curTid, fgTid, false);
            Thread.Sleep(1200);
            SetWindowPos(hwnd, new IntPtr(-2), 0, 0, 0, 0, 0x0043); // HWND_NOTOPMOST
        }
        catch { }
    }

    private static void HandlePlay(HttpListenerContext ctx)
    {
        LastPing = DateTime.UtcNow;
        string body;
        using (MemoryStream ms = new MemoryStream())
        {
            byte[] buf = new byte[8192];
            int n;
            while ((n = ctx.Request.InputStream.Read(buf, 0, buf.Length)) > 0) ms.Write(buf, 0, n);
            body = Encoding.UTF8.GetString(ms.ToArray());
        }
        Dictionary<string, object> data;
        try { data = Json.Deserialize<Dictionary<string, object>>(body); }
        catch { WriteJson(ctx, "{\"ok\":false,\"error\":\"播放请求格式错误\"}"); return; }
        if (data == null) { WriteJson(ctx, "{\"ok\":false,\"error\":\"播放请求为空\"}"); return; }
        string subLang = data.ContainsKey("sub") ? Convert.ToString(data["sub"]) : "sc";
        string assExt = subLang == "tc" ? ".zh-TW.ass" : ".zh-CN.ass";
        double startSec = data.ContainsKey("start") && data["start"] != null ? Convert.ToDouble(data["start"]) : 0;
        bool fs = !data.ContainsKey("fs") || Convert.ToBoolean(data["fs"]);
        bool embed = !data.ContainsKey("embed") || Convert.ToBoolean(data["embed"]);
        string label = data.ContainsKey("label") ? Convert.ToString(data["label"]) : "";
        List<string> files = new List<string>();
        if (data.ContainsKey("files") && data["files"] != null)
        {
            foreach (object o in (IEnumerable)data["files"]) files.Add(Convert.ToString(o));
        }
        else if (data.ContainsKey("file")) files.Add(Convert.ToString(data["file"]));
        List<string> resolved = new List<string>();
        foreach (string f in files)
        {
            string full = ResolveDiscPath(f);
            if (full == null || !File.Exists(full))
            {
                WriteJson(ctx, Json.Serialize(new Dictionary<string, object> { { "ok", false }, { "error", "未找到文件或另一张光盘未挂载：" + f } }));
                return;
            }
            resolved.Add(full);
        }
        if (resolved.Count == 0)
        {
            WriteJson(ctx, "{\"ok\":false,\"error\":\"没有可播放文件\"}");
            return;
        }
        string mpvExe, mpvDir;
        bool useExternalPlayer;
        ResolvePlayerBinary(out mpvExe, out mpvDir, out useExternalPlayer);
        string fontsDir = Path.Combine(Root, "player", "fonts");
        string bundledUoscDir = Path.Combine(Root, "player", "mpv_uosc");
        bool hasBundledUosc = Directory.Exists(Path.Combine(bundledUoscDir, "scripts", "uosc")) && File.Exists(Path.Combine(bundledUoscDir, "input.conf"));
        List<IntPtr> candidateMenus = FindMenuWindows();
        IntPtr pickedMenu = PickTargetMenu(candidateMenus, data);
        bool useEmbed = false;
        IntPtr videoPanelHandle = IntPtr.Zero;
        string friendly = string.IsNullOrWhiteSpace(label) ? "空之境界 · " + Path.GetFileNameWithoutExtension(resolved[0]) + (resolved.Count > 1 ? " 等连播" : "") : label;

        string extraBinds =
            "ESC quit\r\n" +
            "q quit\r\n" +
            "RIGHT seek 15 ; script-message-to uosc flash-elements timeline\r\n" +
            "LEFT seek -15 ; script-message-to uosc flash-elements timeline\r\n" +
            "Shift+RIGHT seek 60 ; script-message-to uosc flash-elements timeline\r\n" +
            "Shift+LEFT seek -60 ; script-message-to uosc flash-elements timeline\r\n" +
            "SPACE cycle pause\r\n" +
            "f cycle fullscreen\r\n" +
            "j cycle sub\r\n";
        string inputConfPath = "";
        if (useExternalPlayer)
        {
            string baseIc = "";
            string lazyIc = Path.Combine(mpvDir, "portable_config", "input_uosc.conf");
            string lazyIc2 = Path.Combine(mpvDir, "portable_config", "input.conf");
            try
            {
                if (File.Exists(lazyIc)) baseIc = File.ReadAllText(lazyIc, Encoding.UTF8);
                else if (File.Exists(lazyIc2)) baseIc = File.ReadAllText(lazyIc2, Encoding.UTF8);
            }
            catch { }
            inputConfPath = Path.Combine(Path.GetTempPath(), "knk_mpv_player_input_" + Tag + ".conf");
            try { File.WriteAllText(inputConfPath, baseIc + "\r\n" + extraBinds, Encoding.UTF8); }
            catch { inputConfPath = ""; }
        }
        else if (hasBundledUosc)
        {
            inputConfPath = Path.Combine(bundledUoscDir, "input.conf");
        }

        string pipeName = "knk_mpv_" + Tag + "_" + Guid.NewGuid().ToString("N").Substring(0, 10);

        List<string> args = new List<string>();
        if (!useExternalPlayer)
        {
            if (hasBundledUosc) args.Add("--config-dir=" + bundledUoscDir);
            else args.Add("--no-config");
        }
        if (Directory.Exists(fontsDir)) args.Add("--sub-fonts-dir=" + fontsDir);
        args.Add("--cache=yes");
        if (startSec > 0.5) args.Add("--start=" + startSec.ToString(System.Globalization.CultureInfo.InvariantCulture));
        args.Add("--no-terminal");
        args.Add("--keep-open=no");
        args.Add("--idle=no");
        args.Add("--save-position-on-quit=no");
        args.Add("--cursor-autohide=2000");
        if (File.Exists(inputConfPath) && !string.IsNullOrEmpty(inputConfPath)) args.Add("--input-conf=" + inputConfPath);
        args.Add("--input-ipc-server=" + @"\\.\pipe\" + pipeName);
        if (fs) args.Add("--fs"); else args.Add("--autofit=1280x720");
        if (resolved.Count == 1)
        {
            args.Add("--title=" + friendly);
            string v = resolved[0];
            if (v.EndsWith(".mkv", StringComparison.OrdinalIgnoreCase))
            {
                string subPath = Path.ChangeExtension(v, assExt);
                if (File.Exists(subPath))
                {
                    args.Add("--sub-file=" + subPath);
                    args.Add("--sub-auto=no");
                }
                else
                {
                    args.Add("--no-sub");
                }
            }
            else
            {
                args.Add("--no-sub");
            }
            args.Add(resolved[0]);
        }
        else
        {
            args.Add("--title=" + friendly);
            args.Add("--sub-auto=fuzzy");
            args.Add("--slang=" + (subLang == "tc" ? "zh-TW" : "zh-CN"));
            foreach (string v in resolved) args.Add(v);
        }
        int newPid = 0;
        int myGen = 0;
        List<IntPtr> menuHwnds = new List<IntPtr>();
        lock (PlayLock)
        {
            myGen = Interlocked.Increment(ref PlayGen);
            if (useEmbed)
            {
                IntPtr targetMenu = pickedMenu;
                try { EmbedForm.Invoke(new Action(delegate() { PrepareEmbedWindowSync(friendly, targetMenu); })); }
                catch { try { PrepareEmbedWindowSync(friendly, targetMenu); } catch { } }
            }
            // Single-instance player policy: stop previously launched disc players before starting a new one.
            StopDiscPlayers();
            args.Add("--log-file=" + Path.Combine(Path.GetTempPath(), "knk_mpv_embed_last.log"));
            StringBuilder sb = new StringBuilder();
            foreach (string a in args) { if (sb.Length > 0) sb.Append(' '); sb.Append(QuoteArg(a)); }
            ProcessStartInfo psi = new ProcessStartInfo();
            psi.FileName = mpvExe;
            psi.Arguments = sb.ToString();
            psi.WorkingDirectory = mpvDir;
            psi.UseShellExecute = false;
            Process proc = Process.Start(psi);
            if (proc != null)
            {
                newPid = proc.Id;
                lock (ChildLock) { ChildPids.Add(proc.Id); }
            }
            try
            {
                File.AppendAllText(Path.Combine(Path.GetTempPath(), "knk_mpv_launch.log"),
                    DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + " | PID=" + newPid + " | player=" + mpvExe + " | pipe=" + pipeName + " | sub=" + subLang + " | " + string.Join(" ; ", resolved.ToArray()) + " | start=" + startSec + Environment.NewLine, Encoding.UTF8);
            }
            catch { }
            if (!useEmbed)
            {
                menuHwnds = candidateMenus;
                MinimizeMenuWindows(menuHwnds);
            }
        }
        if (newPid > 0 && useEmbed)
        {
            Thread watchEmbed = new Thread(delegate() { WatchEmbeddedPlayer(newPid, myGen, videoPanelHandle); });
            watchEmbed.IsBackground = true;
            watchEmbed.Start();
        }
        else if (newPid > 0)
        {
            Thread bringThread = new Thread(delegate() { BringPlayerToFront(newPid); });
            bringThread.IsBackground = true;
            bringThread.Start();
            Thread watchThread = new Thread(delegate() { WatchPlayerUntilExit(newPid, myGen, menuHwnds); });
            watchThread.IsBackground = true;
            watchThread.Start();
        }
        WriteJson(ctx, Json.Serialize(new Dictionary<string, object> { { "ok", true }, { "pid", newPid }, { "count", resolved.Count }, { "embed", useEmbed }, { "pipe", pipeName }, { "fs", fs }, { "player", mpvExe }, { "mode", useExternalPlayer ? "external-mpv" : (hasBundledUosc ? "bundled-uosc" : "bundled-basic") } }));
    }

    private static void ResolvePlayerBinary(out string mpvExe, out string mpvDir, out bool useExternalPlayer)
    {
        string builtinDir = Path.Combine(Root, "player", "mpv");
        string builtinExe = Path.Combine(builtinDir, "mpv.exe");
        string mode = "auto";
        try
        {
            string cfgFile = Path.Combine(Root, "播放器设置.txt");
            if (File.Exists(cfgFile))
            {
                foreach (string raw in File.ReadAllLines(cfgFile, Encoding.UTF8))
                {
                    string line = raw.Trim();
                    if (line.Length == 0 || line.StartsWith("#")) continue;
                    mode = line;
                    break;
                }
            }
        }
        catch { }
        try
        {
            string envMode = Environment.GetEnvironmentVariable("KNK_PLAYER_MODE");
            if (!string.IsNullOrEmpty(envMode)) mode = envMode.Trim();
        }
        catch { }

        string chosen = null;
        bool external = false;
        try
        {
            string envExe = Environment.GetEnvironmentVariable("KNK_MPV_EXE");
            if (!string.IsNullOrEmpty(envExe) && File.Exists(envExe)) { chosen = envExe; external = true; }
        }
        catch { }

        if (chosen == null && mode.EndsWith(".exe", StringComparison.OrdinalIgnoreCase) && File.Exists(mode))
        {
            chosen = mode; external = true;
        }
        if (chosen == null && !mode.Equals("builtin", StringComparison.OrdinalIgnoreCase))
        {
            string[] lazyCandidates = new string[] { @"D:\mpv-lazy\mpv.exe", @"C:\mpv-lazy\mpv.exe" };
            foreach (string c in lazyCandidates)
            {
                if (File.Exists(c) && Directory.Exists(Path.Combine(Path.GetDirectoryName(c), "portable_config")))
                {
                    chosen = c; external = true; break;
                }
            }
        }
        if (chosen != null && File.Exists(chosen))
        {
            string fullBuiltin = Path.GetFullPath(builtinExe);
            if (Path.GetFullPath(chosen) == fullBuiltin) external = false;
            mpvExe = chosen;
            mpvDir = Path.GetDirectoryName(chosen);
            useExternalPlayer = external;
            return;
        }
        mpvExe = File.Exists(builtinExe) ? builtinExe : "mpv.exe";
        mpvDir = File.Exists(builtinExe) ? builtinDir : Root;
        useExternalPlayer = false;
    }

    private static string QuoteArg(string s)
    {
        StringBuilder sb = new StringBuilder("\"");
        int slashes = 0;
        foreach (char c in s)
        {
            if (c == '\\') { slashes++; continue; }
            if (c == '"')
            {
                for (int i = 0; i < slashes * 2 + 1; i++) sb.Append('\\');
                sb.Append('"');
                slashes = 0;
                continue;
            }
            for (int i = 0; i < slashes; i++) sb.Append('\\');
            slashes = 0;
            sb.Append(c);
        }
        for (int i = 0; i < slashes * 2; i++) sb.Append('\\');
        sb.Append('"');
        return sb.ToString();
    }

    private static string ResolveDiscPath(string rel)
    {
        try
        {
            rel = (rel ?? "").Replace('/', '\\').TrimStart('\\');
            Dictionary<string, string> map = MountedDiscs();
            if (rel.StartsWith("x\\BD1\\", StringComparison.OrdinalIgnoreCase) || rel.StartsWith("x\\BD2\\", StringComparison.OrdinalIgnoreCase))
            {
                string which = rel.Substring(2, 3);
                string rest = rel.Substring(6);
                string baseDir = map.ContainsKey(which) ? map[which] : null;
                if (baseDir == null) return null;
                string full = Path.GetFullPath(Path.Combine(baseDir, rest));
                if (!full.StartsWith(baseDir, StringComparison.OrdinalIgnoreCase)) return null;
                return full;
            }
            string selfFull = Path.GetFullPath(Path.Combine(Root, rel));
            if (!selfFull.StartsWith(Root, StringComparison.OrdinalIgnoreCase)) return null;
            return selfFull;
        }
        catch { return null; }
    }

    private static void ServeStatic(HttpListenerContext ctx, string urlPath)
    {
        if (urlPath == "/" || string.IsNullOrEmpty(urlPath)) urlPath = "/index.html";
        string full = ResolveDiscPath(urlPath);
        if (full == null || !File.Exists(full))
        {
            ctx.Response.StatusCode = 404;
            WriteText(ctx, "File not found");
            return;
        }
        string ext = Path.GetExtension(full).ToLowerInvariant();
        string mime = "application/octet-stream";
        switch (ext)
        {
            case ".html": case ".htm": mime = "text/html; charset=utf-8"; break;
            case ".js": mime = "application/javascript; charset=utf-8"; break;
            case ".css": mime = "text/css; charset=utf-8"; break;
            case ".json": mime = "application/json; charset=utf-8"; break;
            case ".jpg": case ".jpeg": mime = "image/jpeg"; break;
            case ".png": mime = "image/png"; break;
            case ".gif": mime = "image/gif"; break;
            case ".svg": mime = "image/svg+xml"; break;
            case ".ico": mime = "image/x-icon"; break;
            case ".mp4": mime = "video/mp4"; break;
            case ".mkv": mime = "video/x-matroska"; break;
            case ".ttf": mime = "font/ttf"; break;
            case ".woff2": mime = "font/woff2"; break;
            case ".txt": mime = "text/plain; charset=utf-8"; break;
        }
        FileInfo fi = new FileInfo(full);
        long len = fi.Length;
        long start = 0, end = len - 1;
        bool partial = false;
        string range = ctx.Request.Headers["Range"];
        if (!string.IsNullOrEmpty(range) && range.StartsWith("bytes="))
        {
            try
            {
                string spec = range.Substring(6).Split(',')[0].Trim();
                string[] parts = spec.Split('-');
                if (parts[0].Length > 0) start = long.Parse(parts[0]);
                if (parts.Length > 1 && parts[1].Length > 0) end = long.Parse(parts[1]);
                if (end >= len) end = len - 1;
                if (start <= end) { partial = true; ctx.Response.StatusCode = 206; }
            }
            catch { start = 0; end = len - 1; partial = false; }
        }
        ctx.Response.ContentType = mime;
        ctx.Response.Headers.Add("Accept-Ranges", "bytes");
        if (partial)
        {
            ctx.Response.Headers.Add("Content-Range", "bytes " + start + "-" + end + "/" + len);
            ctx.Response.ContentLength64 = end - start + 1;
        }
        else ctx.Response.ContentLength64 = len;
        using (FileStream fs = new FileStream(full, FileMode.Open, FileAccess.Read, FileShare.ReadWrite, 1024 * 256))
        {
            fs.Seek(start, SeekOrigin.Begin);
            long remain = partial ? (end - start + 1) : len;
            byte[] buf = new byte[256 * 1024];
            while (remain > 0)
            {
                int toRead = (int)Math.Min(buf.Length, remain);
                int n = fs.Read(buf, 0, toRead);
                if (n <= 0) break;
                ctx.Response.OutputStream.Write(buf, 0, n);
                remain -= n;
            }
        }
    }

    private static void WriteJson(HttpListenerContext ctx, string json)
    {
        ctx.Response.ContentType = "application/json; charset=utf-8";
        WriteText(ctx, json);
    }

    private static void WriteText(HttpListenerContext ctx, string text)
    {
        byte[] bytes = Encoding.UTF8.GetBytes(text);
        ctx.Response.ContentType = string.IsNullOrEmpty(ctx.Response.ContentType) ? "text/plain; charset=utf-8" : ctx.Response.ContentType;
        ctx.Response.OutputStream.Write(bytes, 0, bytes.Length);
    }

    private static void OpenBrowser(string url)
    {
        string edge = FindEdge();
        try
        {
            if (edge != null)
            {
                string dbg = Environment.GetEnvironmentVariable("KNK_DEBUG_PORT");
                string prof = Environment.GetEnvironmentVariable("KNK_PROFILE_DIR");
                if (string.IsNullOrEmpty(prof))
                    prof = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "KnKMenuEdgeProfile_" + Tag);
                try { Directory.CreateDirectory(prof); } catch { }
                // Dedicated clean Edge profile per disc, extensions disabled (blocks IDM 下载该视频 extension & plugin popups),
                // sync disabled (no Edge sync dialog), autoplay allowed (menu BGM starts automatically on open).
                string extra = " --user-data-dir=\"" + prof + "\" --no-first-run --no-default-browser-check"
                    + " --disable-extensions --disable-component-extensions-with-background-pages --disable-sync --autoplay-policy=no-user-gesture-required --disable-features=msEdgeSidebarV2";
                if (!string.IsNullOrEmpty(dbg)) extra += " --remote-debugging-port=" + dbg;
                Process.Start(new ProcessStartInfo(edge, "--app=\"" + url + "\" --window-size=1920,1080" + extra) { UseShellExecute = false });
                return;
            }
        }
        catch { }
        Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
    }

    private static string FindEdge()
    {
        string[] fixedPaths = new string[] {
            @"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            @"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
        };
        foreach (string p in fixedPaths) if (File.Exists(p)) return p;
        try
        {
            RegistryKey k = Registry.CurrentUser.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe");
            if (k != null) { string p = k.GetValue(null) as string; if (File.Exists(p)) return p; }
        }
        catch { }
        return null;
    }
}
