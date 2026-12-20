#include <cstdio>
#include <unistd.h>

int main() {
    std::puts("C++");
    std::fflush(stdout);
    execl("mixed/deep/swift", "mixed/deep/swift", nullptr);
    std::perror("swift");
    return 1;
}
