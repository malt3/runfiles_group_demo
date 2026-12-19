using System;
using System.IO;
using System.Text.Json;

using var settings = JsonDocument.Parse(File.ReadAllText("resources/settings.json"));
Console.WriteLine(Translations.Greeting(settings.RootElement.GetProperty("locale").GetString()));
