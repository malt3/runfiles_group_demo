const std = @import("std");

extern fn execl(path: [*:0]const u8, arg0: [*:0]const u8, ...) c_int;

pub fn main(init: std.process.Init) !void {
    try std.Io.File.writeStreamingAll(.stdout(), init.io, "Zig\n");
    const path = "mixed/deep/kotlin";
    _ = execl(path, path, @as(?[*:0]const u8, null));
    return error.CannotStartKotlin;
}
