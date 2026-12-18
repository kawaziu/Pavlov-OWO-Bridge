// **********************************************************
// *  PAVLOV OWO BRIDGE                                     *
// *  Pont communautaire Pavlov VR et veste OWO Skin        *
// *                                                        *
// *  Developpe par kawaziu                                 *
// *  github.com/kawaziu/Pavlov-OWO-Bridge                  *
// **********************************************************

using System.Net;
using System.Net.Sockets;
using System.Text.Json;
using OWOGame;

// Les reglages (effets, intensites, muscles...) sont dans le fichier effets.json,
// a modifier avec le Bloc-notes. Ce programme le relit tout seul a chaque modification.

const int PORT = 9876;  // meme valeur que --owo-port du pont

var optionsJson = new JsonSerializerOptions
{
    ReadCommentHandling = JsonCommentHandling.Skip,
    AllowTrailingCommas = true
};

// Le gain peut aussi etre donne au lancement (il prend alors le dessus) :  dotnet run -- 0.4
float? gainLigneCommande = null;
if (args.Length > 0 && float.TryParse(args[0],
        System.Globalization.NumberStyles.Float,
        System.Globalization.CultureInfo.InvariantCulture, out var g))
    gainLigneCommande = g;

// --- Recherche du fichier effets.json ---
string? cheminConfig = new[]
{
    Path.Combine(Directory.GetCurrentDirectory(), "effets.json"),
    Path.Combine(AppContext.BaseDirectory, "effets.json")
}.FirstOrDefault(File.Exists);
if (cheminConfig == null)
{
    Console.WriteLine("ERREUR : effets.json est introuvable. Mettez-le dans le dossier de ce programme.");
    return;
}

var MUSCLES = new Dictionary<string, Muscle>
{
    ["Pectoral_R"] = Muscle.Pectoral_R, ["Pectoral_L"] = Muscle.Pectoral_L,
    ["Abdominal_R"] = Muscle.Abdominal_R, ["Abdominal_L"] = Muscle.Abdominal_L,
    ["Arm_R"] = Muscle.Arm_R, ["Arm_L"] = Muscle.Arm_L,
    ["Dorsal_R"] = Muscle.Dorsal_R, ["Dorsal_L"] = Muscle.Dorsal_L,
    ["Lumbar_R"] = Muscle.Lumbar_R, ["Lumbar_L"] = Muscle.Lumbar_L
};

Config config = new();
DateTime derniereModif = DateTime.MinValue;
var dernier = new Dictionary<string, long>();

float Gain() => gainLigneCommande ?? config.reglages.gain;

// (Re)charge effets.json s'il a change. En cas d'erreur, on garde les anciens reglages.
void ChargerConfig()
{
    DateTime modif = File.GetLastWriteTimeUtc(cheminConfig);
    if (modif == derniereModif) return;
    derniereModif = modif;
    try
    {
        var texte = File.ReadAllText(cheminConfig);
        config = JsonSerializer.Deserialize<Config>(texte, optionsJson) ?? new Config();
        Console.WriteLine($"Reglages charges : {config.effets.Count} effets, gain {Gain()}, plafond {config.reglages.intensite_max}.");
    }
    catch (Exception e)
    {
        Console.WriteLine("effets.json illisible, anciens reglages conserves : " + e.Message);
    }
}

// Joue une sensation : frequence (Hz), duree (s), intensite (0-100), muscles vises.
void Jouer(int freq, double duree, double intensite, Muscle[] muscles)
{
    int i = (int)Math.Clamp(intensite * Gain(), 0, config.reglages.intensite_max);
    if (i <= 0 || duree <= 0 || muscles.Length == 0) return;
    var s = SensationsFactory.Create(freq, (float)duree, i, 0, 0, 0);
    if (config.reglages.afficher_details)
        Console.WriteLine($"   -> {freq} Hz, {duree:0.00} s, intensite reelle {i} %, {muscles.Length} muscle(s)");
    OWO.Send(s.WithMuscles(muscles));
}

// Impact venant d'une direction : angle autour du corps, hauteur (positive = haut).
string[] ImpactDirectionnel(double angle, double hauteur)
{
    double rad = angle * Math.PI / 180.0;
    bool devant = Math.Cos(rad) >= 0;
    double cote = Math.Sin(rad);
    if (!config.reglages.angle_positif_vers_droite) cote = -cote;
    bool haut = hauteur >= 0;

    string droit = devant ? (haut ? "Pectoral_R" : "Abdominal_R") : (haut ? "Dorsal_R" : "Lumbar_R");
    string gauche = devant ? (haut ? "Pectoral_L" : "Abdominal_L") : (haut ? "Dorsal_L" : "Lumbar_L");

    if (Math.Abs(cote) < 0.3) return new[] { droit, gauche };  // plein centre : les deux cotes
    return cote > 0 ? new[] { droit } : new[] { gauche };
}

// Transforme le champ "muscles" d'une etape (nom, liste, groupe, DIRECTION) en muscles.
Muscle[] Resoudre(JsonElement champ, double angle, double hauteur)
{
    var demandes = new List<string>();
    if (champ.ValueKind == JsonValueKind.String) demandes.Add(champ.GetString() ?? "");
    else if (champ.ValueKind == JsonValueKind.Array)
        foreach (var x in champ.EnumerateArray()) demandes.Add(x.GetString() ?? "");

    var noms = new HashSet<string>();
    foreach (var nom in demandes)
    {
        if (nom == "DIRECTION") foreach (var m in ImpactDirectionnel(angle, hauteur)) noms.Add(m);
        else if (config.groupes.TryGetValue(nom, out var membres)) foreach (var m in membres) noms.Add(m);
        else noms.Add(nom);
    }

    var resultat = new List<Muscle>();
    foreach (var nom in noms)
    {
        if (MUSCLES.TryGetValue(nom, out var muscle)) resultat.Add(muscle);
        else Console.WriteLine($"  muscle inconnu dans effets.json : {nom}");
    }
    return resultat.ToArray();
}

// k = multiplicateur d'intensite envoye par le jeu, d = multiplicateur de duree.
bool Traiter(string nom, double k, double d, double angle, double hauteur)
{
    if (!config.effets.TryGetValue(nom, out var etapes) || etapes.Count == 0) return false;

    foreach (var e in etapes)
    {
        var muscles = Resoudre(e.muscles, angle, hauteur);
        int freq = e.frequence;
        double duree = e.duree * d;
        double intensite = e.intensite * k;

        if (e.delai <= 0) Jouer(freq, duree, intensite, muscles);
        else
        {
            int delai = e.delai;
            _ = Task.Run(async () =>
            {
                await Task.Delay(delai);
                Jouer(freq, duree, intensite, muscles);
            });
        }
    }
    return true;
}

Console.WriteLine("Fichier de reglages : " + cheminConfig);
ChargerConfig();

Console.WriteLine("Connexion a l'application OWO...");
await OWO.AutoConnect();
Thread.Sleep(3000);
Console.WriteLine("Etat de la connexion : " + OWO.ConnectionState);

using var udp = new UdpClient(new IPEndPoint(IPAddress.Loopback, PORT));
Console.WriteLine($"Pret. Ecoute sur 127.0.0.1:{PORT}.");

while (true)
{
    var recu = await udp.ReceiveAsync();
    try
    {
        ChargerConfig();  // prend en compte une modification de effets.json sans relancer

        using var doc = JsonDocument.Parse(recu.Buffer);
        var r = doc.RootElement;
        string nom = r.TryGetProperty("eventName", out var n) ? n.GetString() ?? "" : "";
        double Lire(string cle, double defaut) =>
            r.TryGetProperty(cle, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : defaut;

        long maintenant = Environment.TickCount64;
        if (dernier.TryGetValue(nom, out var avant) && maintenant - avant < config.reglages.delai_min_ms) continue;
        dernier[nom] = maintenant;

        bool joue = Traiter(nom, Lire("intensity", 1.0), Lire("duration", 1.0),
                            Lire("offsetAngleX", 0.0), Lire("offsetY", 0.0));
        Console.WriteLine($"{nom,-22} {(joue ? "joue" : "(aucun effet prevu)")}");
    }
    catch (Exception e)
    {
        Console.WriteLine("Message illisible : " + e.Message);
    }
}

// ---------- Structure du fichier effets.json ----------
class Reglages
{
    public float gain { get; set; } = 0.6f;
    public int intensite_max { get; set; } = 80;
    public bool angle_positif_vers_droite { get; set; } = true;
    public int delai_min_ms { get; set; } = 30;
    public bool afficher_details { get; set; } = true;
}

class Etape
{
    public int delai { get; set; } = 0;
    public int frequence { get; set; } = 100;
    public double duree { get; set; } = 0.2;
    public double intensite { get; set; } = 30;
    public JsonElement muscles { get; set; }
}

class Config
{
    public Reglages reglages { get; set; } = new();
    public Dictionary<string, string[]> groupes { get; set; } = new();
    public Dictionary<string, List<Etape>> effets { get; set; } = new();
}