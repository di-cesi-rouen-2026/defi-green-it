// Défi Green IT · votre version
// Ce programme donne des résultats corrects, mais il est inutilement lent :
// il fait des opérations qui ne servent à rien, refait plusieurs fois le même calcul,
// et garde en mémoire plus que nécessaire.
// Votre mission : le rendre plus rapide, sans changer les 4 lignes qu'il affiche.
//
// Lancement : bouton Run de Rider (ou dotnet run --project Defi). Le fichier de test est trouvé tout seul.
using System.Globalization;
using System.Text.RegularExpressions;

string chemin = args.Length > 0 ? args[0] : FichierDeTest();

// 1. On lit tout le fichier d'un coup, puis on le découpe en lignes.
string texte = File.ReadAllText(chemin);
string[] brut = texte.Split('\n');

// 2. On garde toutes les lignes utiles dans une liste.
List<string> lignes = new List<string>();
for (int i = 1; i < brut.Length; i++)
{
    string ligne = brut[i].Trim();
    if (ligne != "")
    {
        lignes.Add(ligne);
    }
}

// 3. Le nombre de relevés.
int releves = lignes.Count;

// 4. La puissance maximale : on trie toutes les lignes, de la plus grande à la plus petite.
List<string> valides = new List<string>();
foreach (string ligne in lignes)
{
    string[] colonnes = Regex.Split(ligne, ";");
    try
    {
        double.Parse(colonnes[2], new CultureInfo("fr-FR"));
        valides.Add(ligne);
    }
    catch (FormatException)
    {
        // valeur manquante (ND) : on ignore la ligne
    }
}
List<string> triees = valides
    .OrderByDescending(l => double.Parse(Regex.Split(l, ";")[2], new CultureInfo("fr-FR")))
    .ToList();
string[] meilleure = Regex.Split(triees[0], ";");
double max = double.Parse(meilleure[2], new CultureInfo("fr-FR"));
string quand = meilleure[0] + " " + meilleure[1];

// 5. L'énergie totale (chaque relevé vaut une heure) : on additionne tout.
double total = 0;
foreach (string ligne in valides)
{
    total = total + double.Parse(Regex.Split(ligne, ";")[2], new CultureInfo("fr-FR"));
}

// 6. La moyenne : on additionne tout une deuxième fois.
double somme = 0;
int nb = 0;
foreach (string ligne in valides)
{
    somme = somme + double.Parse(Regex.Split(ligne, ";")[2], new CultureInfo("fr-FR"));
    nb = nb + 1;
}

// Ne changez pas l'affichage : le classement le vérifie ligne par ligne.
Console.WriteLine("releves=" + releves);
Console.WriteLine("max=" + max.ToString("0.0", CultureInfo.InvariantCulture) + " a " + quand);
Console.WriteLine("energie_kwh=" + (total / 1000).ToString("0.000", CultureInfo.InvariantCulture));
Console.WriteLine("moyenne_w=" + (somme / nb).ToString("0.0", CultureInfo.InvariantCulture));

// Sans argument, le programme cherche son fichier de test en remontant les dossiers :
// le gros fichier créé par la mesure (.mesure/releves.csv, 20 000 lignes) s'il existe, sinon data/exemple.csv.
string FichierDeTest()
{
    var dossier = new DirectoryInfo(AppContext.BaseDirectory);
    while (dossier != null)
    {
        string gros = Path.Combine(dossier.FullName, ".mesure", "releves.csv");
        if (File.Exists(gros)) return gros;
        string exemple = Path.Combine(dossier.FullName, "data", "exemple.csv");
        if (File.Exists(exemple)) return exemple;
        dossier = dossier.Parent;
    }
    return Path.Combine("data", "exemple.csv");
}
