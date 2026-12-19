import com.example.model.Greeting
import com.google.gson.JsonParser
import java.io.File

fun main() {
    val settings = JsonParser.parseString(File("resources/settings.json").readText()).asJsonObject
    val greetings = JsonParser.parseString(File("resources/greetings.json").readText()).asJsonObject
    val greeting = Greeting("World", greetings[settings["locale"].asString].asString)
    println("${greeting.message}, ${greeting.name}!")
}
