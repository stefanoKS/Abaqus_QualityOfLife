using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Windows.Forms;

[assembly: AssemblyTitle("Abaqus-Lite")]
[assembly: AssemblyDescription("Windows launcher for the local Abaqus QOL workbench")]
[assembly: AssemblyProduct("Abaqus-Lite")]

internal static class AbaqusLite
{
    [DllImport("shell32.dll", CharSet = CharSet.Unicode, ExactSpelling = true)]
    private static extern void SHChangeNotify(int change, uint flags, string path, IntPtr unused);

    [STAThread]
    private static int Main(string[] args)
    {
        string executable = Application.ExecutablePath;
        string root = Path.GetDirectoryName(executable);
        try
        {
            if (args.Length == 1 && args[0] == "--create-shortcut")
            {
                string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell", true));
                string shortcut = Path.Combine(desktop, "Abaqus-Lite.lnk");
                dynamic link = shell.CreateShortcut(shortcut);
                link.TargetPath = executable;
                link.WorkingDirectory = root;
                link.IconLocation = executable + ",0";
                link.Description = "Open the local Abaqus-Lite workbench";
                link.Save();
                // Refresh the cached icon when an existing desktop shortcut is rebuilt.
                SHChangeNotify(0x2000, 0x0005, executable, IntPtr.Zero);
                SHChangeNotify(0x2000, 0x0005, shortcut, IntPtr.Zero);
                return 0;
            }

            // Only fixed switches are forwarded through the batch-file shell.
            bool update = true;
            bool openBrowser = true;
            foreach (string arg in args)
            {
                if (arg == "--no-update") update = false;
                else if (arg == "--no-browser") openBrowser = false;
                else throw new ArgumentException("Unknown launcher option: " + arg);
            }
            string command = Path.Combine(root, "start-abaqus-qol.cmd");
            if (!File.Exists(command))
                throw new FileNotFoundException("Keep Abaqus-Lite.exe in the workbench folder.", command);
            Process.Start(new ProcessStartInfo
            {
                FileName = command,
                Arguments = (update ? "--update " : "") + (openBrowser ? "" : "--no-browser"),
                WorkingDirectory = root,
                UseShellExecute = true,
                WindowStyle = ProcessWindowStyle.Minimized
            });
            return 0;
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message, "Abaqus-Lite", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
