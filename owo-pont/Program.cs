// **********************************************************
// *  PAVLOV OWO BRIDGE                                     *
// *  Community bridge: Pavlov VR and OWO Skin vest         *
// *  Pont communautaire Pavlov VR et veste OWO Skin        *
// *                                                        *
// *  Developed by / Developpe par kawaziu                  *
// *  github.com/kawaziu/Pavlov-OWO-Bridge                  *
// **********************************************************

using System.Net;
using System.Net.Sockets;
using System.Text.Json;
using OWOGame;

// [EN] The settings (effects, intensities, muscles...) are in the effets.json file,
//      to be edited with Notepad. This program reloads it by itself after each change.
// [FR] Les reglages (effets, intensites, muscles...) sont dans le fichier effets.json,
//      a modifier avec le Bloc-notes. Ce programme le relit tout seul a chaque modification.

// [EN] Same value as --owo-port of the bridge. [FR] Meme valeur que --owo-port du pont.
const int PORT = 9876;

var optionsJson = new JsonSerializerOptions
{
    ReadCommentHandling = JsonCommentHandling.Skip,
    AllowTrailingCommas = true
};

// [EN] The gain can also be given at launch (it then takes priority):  dotnet run -- 0.4
// [FR] Le gain peut aussi etre donne au lancement (il prend alors le dessus) :  dotnet run -- 0.4
float? gainLigneCommande = null;
if (args.Length > 0 && float.TryParse(args[0],
        System.Globalization.NumberStyles.Float,
        System.Globalization.CultureInfo.InvariantCulture, out var g))
    gainLigneCommande = g;

// --- [EN] Looking for effets.json / [FR] Recherche du fichier effets.json ---
string? cheminConfig = new[]
{
    Path.Combine(Directory.GetCurrentDirectory(), "effets.json"),
    Path.Combine(AppContext.BaseDirectory, "effets.json")
}.FirstOrDefault(File.Exists);
if (cheminConfig == null)
{
    Console.WriteLine("ERROR: effets.json not found. Put it in this program's folder.");
    Console.WriteLine("ERREUR : effets.json est introuvable. Mettez-le dans le dossier de ce programme.");
    return;
}

// [EN] Names usable in effets.json / [FR] Noms utilisables dans effets.json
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

// [EN] (Re)loads effets.json if it changed. On error, the previous settings are kept.
// [FR] (Re)charge effets.json s'il a change. En cas d'erreur, on garde les anciens reglages.
void ChargerConfig()
{
    DateTime modif = File.GetLastWriteTimeUtc(cheminConfig);
    if (modif == derniereModif) return;
    derniereModif = modif;
    try
    {
        var texte = File.ReadAllText(cheminConfig);
        config = JsonSerializer.Deserialize<Config>(texte, optionsJson) ?? new Config();
        Console.WriteLine($"Settings loaded / Reglages charges: {config.effets.Count} effects/effets, gain {Gain()}, cap/plafond {config.reglages.intensite_max}.");
    }
    catch (Exception e)
    {
        Console.WriteLine("effets.json unreadable, previous settings kept / illisible, anciens reglages conserves: " + e.Message);
    }
}

// [EN] Plays one sensation: frequency (Hz), duration (s), intensity (0-100), target muscles.
// [FR] Joue une sensation : frequence (Hz), duree (s), intensite (0-100), muscles vises.
void Jouer(int freq, double duree, double intensite, Muscle[] muscles)
{
    int i = (int)Math.Clamp(intensite * Gain(), 0, config.reglages.intensite_max);
    if (i <= 0 || duree <= 0 || muscles.Length == 0) return;
    var s = SensationsFactory.Create(freq, (float)duree, i, 0, 0, 0);
    if (config.reglages.afficher_details)
        Console.WriteLine($"   -> {freq} Hz, {duree:0.00} s, real intensity/intensite reelle {i} %, {muscles.Length} muscle(s)");
    OWO.Send(s.WithMuscles(muscles));
}

// [EN] Impact coming from a direction: angle around the body, height (positive = up).
// [FR] Impact venant d'une direction : angle autour du corps, hauteur (positive = haut).
string[] ImpactDirectionnel(double angle, double hauteur)
{
    double rad = angle * Math.PI / 180.0;
    bool devant = Math.Cos(rad) >= 0;   // [EN] front / [FR] devant
    double cote = Math.Sin(rad);        // [EN] side / [FR] cote
    if (!config.reglages.angle_positif_vers_droite) cote = -cote;
    bool haut = hauteur >= 0;           // [EN] upper / [FR] haut

    string droit = devant ? (haut ? "Pectoral_R" : "Abdominal_R") : (haut ? "Dorsal_R" : "Lumbar_R");
    string gauche = devant ? (haut ? "Pectoral_L" : "Abdominal_L") : (haut ? "Dorsal_L" : "Lumbar_L");

    // [EN] dead center: both sides / [FR] plein centre : les deux cotes
    if (Math.Abs(cote) < 0.3) return new[] { droit, gauche };
    return cote > 0 ? new[] { droit } : new[] { gauche };
}

// [EN] Turns the "muscles" field of a step (name, list, group, DIRECTION) into muscles.
// [FR] Transforme le champ "muscles" d'une etape (nom, liste, groupe, DIRECTION) en muscles.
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
        else Console.WriteLine($"  unknown muscle in effets.json / muscle inconnu dans effets.json: {nom}");
    }
    return resultat.ToArray();
}

// [EN] k = intensity multiplier sent by the game, d = duration multiplier.
// [FR] k = multiplicateur d'intensite envoye par le jeu, d = multiplicateur de duree.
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

Console.WriteLine("Settings file / Fichier de reglages: " + cheminConfig);
ChargerConfig();

Console.WriteLine("Connecting to the OWO app / Connexion a l'application OWO...");
await OWO.AutoConnect();
Thread.Sleep(3000);
Console.WriteLine("Connection state / Etat de la connexion: " + OWO.ConnectionState);

using var udp = new UdpClient(new IPEndPoint(IPAddress.Loopback, PORT));
Console.WriteLine($"Ready / Pret. Listening / Ecoute sur 127.0.0.1:{PORT}.");

while (true)
{
    var recu = await udp.ReceiveAsync();
    try
    {
        // [EN] picks up a change of effets.json without restarting
        // [FR] prend en compte une modification de effets.json sans relancer
        ChargerConfig();

        using var doc = JsonDocument.Parse(recu.Buffer);
        var r = doc.RootElement;
        string nom = r.TryGetProperty("eventName", out var n) ? n.GetString() ?? "" : "";
        double Lire(string cle, double defaut) =>
            r.TryGetProperty(cle, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : defaut;

        // [EN] anti-spam: ignores an identical event that comes back too fast
        // [FR] anti-spam : ignore un meme evenement qui revient trop vite
        long maintenant = Environment.TickCount64;
        if (dernier.TryGetValue(nom, out var avant) && maintenant - avant < config.reglages.delai_min_ms) continue;
        dernier[nom] = maintenant;

        bool joue = Traiter(nom, Lire("intensity", 1.0), Lire("duration", 1.0),
                            Lire("offsetAngleX", 0.0), Lire("offsetY", 0.0));
        Console.WriteLine($"{nom,-22} {(joue ? "played / joue" : "(no effect defined / aucun effet prevu)")}");
    }
    catch (Exception e)
    {
        Console.WriteLine("Unreadable message / Message illisible: " + e.Message);
    }
}

// ---------- [EN] Structure of the effets.json file / [FR] Structure du fichier effets.json ----------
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