using System;
using System.IO;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

class IconExtract
{
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern uint PrivateExtractIcons(string lpszFile, int nIconIndex, int cxIcon, int cyIcon,
        IntPtr[] phicon, uint[] piconid, uint nIcons, uint flags);

    [DllImport("user32.dll")]
    static extern bool DestroyIcon(IntPtr handle);

    static void Main(string[] args)
    {
        string exe = args[0];
        string outIco = args[1];
        int[] sizes = { 16, 24, 32, 48, 64, 128, 256 };
        var pngs = new System.Collections.Generic.List<byte[]>();
        var usedSizes = new System.Collections.Generic.List<int>();

        foreach (int sz in sizes)
        {
            IntPtr[] h = new IntPtr[1];
            uint[] id = new uint[1];
            uint got = PrivateExtractIcons(exe, 0, sz, sz, h, id, 1, 0);
            if (h[0] == IntPtr.Zero)
            {
                Console.WriteLine("size " + sz + " : none");
                continue;
            }
            using (Icon ic = Icon.FromHandle(h[0]))
            using (Bitmap bmp = ic.ToBitmap())
            using (MemoryStream ms = new MemoryStream())
            {
                bmp.Save(ms, ImageFormat.Png);
                pngs.Add(ms.ToArray());
                usedSizes.Add(sz);
                Console.WriteLine("size " + sz + " : " + ms.Length + " bytes");
            }
            DestroyIcon(h[0]);
        }

        if (pngs.Count == 0) { Console.WriteLine("NO ICON EXTRACTED"); return; }

        using (FileStream fs = new FileStream(outIco, FileMode.Create))
        using (BinaryWriter w = new BinaryWriter(fs))
        {
            w.Write((ushort)0);
            w.Write((ushort)1);
            w.Write((ushort)pngs.Count);
            int offset = 6 + 16 * pngs.Count;
            for (int i = 0; i < pngs.Count; i++)
            {
                int sz = usedSizes[i];
                w.Write((byte)(sz >= 256 ? 0 : sz));
                w.Write((byte)(sz >= 256 ? 0 : sz));
                w.Write((byte)0);
                w.Write((byte)0);
                w.Write((ushort)1);
                w.Write((ushort)32);
                w.Write((uint)pngs[i].Length);
                w.Write((uint)offset);
                offset += pngs[i].Length;
            }
            for (int i = 0; i < pngs.Count; i++) w.Write(pngs[i]);
        }
        Console.WriteLine("ICO written: " + outIco + " (" + new FileInfo(outIco).Length + " bytes, " + pngs.Count + " sizes)");
    }
}
