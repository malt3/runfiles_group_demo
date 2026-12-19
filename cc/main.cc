#include <fstream>
#include <iostream>

int main() {
    std::ifstream greetings("resources/greetings.json");
    if (!greetings) return 1;
    std::cout << greetings.rdbuf();
}
