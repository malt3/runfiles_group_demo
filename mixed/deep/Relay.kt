fun main() {
    println("Kotlin")
    kotlin.system.exitProcess(ProcessBuilder("mixed/deep/java").inheritIO().start().waitFor())
}
