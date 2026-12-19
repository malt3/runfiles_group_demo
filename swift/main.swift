import Foundation

func dictionary(_ path: String) throws -> [String: String] {
    let data = try Data(contentsOf: URL(fileURLWithPath: path))
    return try JSONDecoder().decode([String: String].self, from: data)
}

let settings = try dictionary("resources/settings.json")
let greetings = try dictionary("resources/greetings.json")
print(greetings[settings["locale"]!]!)
