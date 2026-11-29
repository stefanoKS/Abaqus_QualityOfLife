using System;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using ACadSharp;
using ACadSharp.Entities;
using ACadSharp.IO;
using ACadSharp.Tables;
using ACadSharp.Types.Units;

public class ProfilePath {
    public string layer { get; set; }
    public bool closed { get; set; }
    public double[][] points { get; set; }
}

public static class DwgProfile {
    public static int Main(string[] args) {
        if (args.Length != 1) return 64;
        try {
            var json = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
            var paths = json.Deserialize<List<ProfilePath>>(Console.In.ReadToEnd());
            var doc = new CadDocument(ACadVersion.AC1027);
            doc.Header.InsUnits = UnitsType.Millimeters;
            var layers = new Dictionary<string, Layer>();
            foreach (var path in paths) {
                Layer layer;
                if (!layers.TryGetValue(path.layer, out layer)) {
                    layer = new Layer(path.layer);
                    doc.Layers.Add(layer);
                    layers.Add(path.layer, layer);
                }
                var line = new LwPolyline { Layer = layer, IsClosed = path.closed };
                foreach (var point in path.points)
                    line.Vertices.Add(new LwPolyline.Vertex(point[0], point[1]));
                doc.Entities.Add(line);
            }
            DwgWriter.Write(args[0], doc);
            return 0;
        } catch (Exception error) {
            Console.Error.WriteLine(error.Message);
            return 1;
        }
    }
}
