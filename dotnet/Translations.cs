using System.IO;
using System.Text.Json;

public static class Translations
{
    public static string Greeting(string locale)
    {
        using var greetings = JsonDocument.Parse(File.ReadAllText("resources/greetings.json"));
        return greetings.RootElement.GetProperty(locale).GetString();
    }
}
