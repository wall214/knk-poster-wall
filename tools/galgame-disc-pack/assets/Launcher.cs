using System;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.Windows.Forms;

static class Program
{
    [STAThread]
    static void Main()
    {
        string dir = Path.GetDirectoryName(Application.ExecutablePath);
        string baseName = Path.GetFileNameWithoutExtension(Application.ExecutablePath);
        string bat = FindBat(dir, baseName);
        if (bat == null)
        {
            MessageBox.Show("没有找到启动脚本（" + baseName + ".bat 或 启动游戏.bat）。\r\n请确认本程序与游戏文件放在同一目录。", "启动失败",
                MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        string wd = Path.GetDirectoryName(bat);
        try
        {
            ProcessStartInfo si = new ProcessStartInfo();
            si.FileName = "cmd.exe";
            si.Arguments = "/c \"" + bat + "\"";
            si.WorkingDirectory = wd;
            si.UseShellExecute = false;
            si.CreateNoWindow = true;
            Process.Start(si);
        }
        catch (Exception ex)
        {
            MessageBox.Show("启动出错：" + ex.Message, "启动失败",
                MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    // 优先找与自己同名的 .bat，找不到再退回到 启动游戏.bat；支持向下找一层子目录
    static string FindBat(string dir, string baseName)
    {
        string[] prefer = new string[] { baseName + ".bat", "启动游戏.bat" };
        foreach (string n in prefer)
        {
            string b0 = Path.Combine(dir, n);
            if (File.Exists(b0) && IsLaunchBat(b0) && File.Exists(Path.Combine(dir, "launch.ps1"))) return b0;
        }
        string[] subs = Directory.GetDirectories(dir);
        foreach (string s in subs)
        {
            foreach (string n in prefer)
            {
                string b = Path.Combine(s, n);
                if (File.Exists(b) && IsLaunchBat(b) && File.Exists(Path.Combine(s, "launch.ps1")))
                    return b;
            }
        }
        return null;
    }

    static bool IsLaunchBat(string p)
    {
        try
        {
            string t = File.ReadAllText(p, Encoding.Default).ToLowerInvariant();
            return t.Contains("launch.ps1");
        }
        catch { return false; }
    }
}