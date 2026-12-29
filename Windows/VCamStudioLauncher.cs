using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class VCamStudioLauncher
{
    [STAThread]
    private static void Main()
    {
        string baseDir = AppDomain.CurrentDomain.BaseDirectory;
        string scriptPath = Path.Combine(baseDir, "Windows", "run_vcam_studio.py");
        if (!File.Exists(scriptPath))
        {
            MessageBox.Show(
                "Không tìm thấy Windows\\run_vcam_studio.py tại:\n" + scriptPath,
                "VCamStudio Launcher",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error
            );
            return;
        }

        string pythonw = FindPythonw();
        if (string.IsNullOrEmpty(pythonw))
        {
            MessageBox.Show(
                "Không tìm thấy pythonw.exe (Python 3.10+).",
                "VCamStudio Launcher",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error
            );
            return;
        }

        var psi = new ProcessStartInfo
        {
            FileName = pythonw,
            Arguments = "\"" + scriptPath + "\"",
            WorkingDirectory = baseDir,
            UseShellExecute = false,
            CreateNoWindow = true
        };
        Process.Start(psi);
    }

    private static string FindPythonw()
    {
        string preferred = @"C:\Users\1520pgs\AppData\Local\Programs\Python\Python310\pythonw.exe";
        if (File.Exists(preferred))
        {
            return preferred;
        }
        string pathEnv = Environment.GetEnvironmentVariable("PATH") ?? string.Empty;
        foreach (string dir in pathEnv.Split(';'))
        {
            if (string.IsNullOrWhiteSpace(dir)) continue;
            string candidate = Path.Combine(dir.Trim(), "pythonw.exe");
            if (File.Exists(candidate)) return candidate;
        }
        return null;
    }
}
