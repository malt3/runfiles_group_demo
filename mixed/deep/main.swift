import Glibc

print("Swift")
fflush(nil)
let path = strdup("mixed/deep/zig")!
let args: [UnsafeMutablePointer<CChar>?] = [path, nil]
execv(path, args)
perror("zig")
exit(1)
