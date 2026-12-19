const std = @import("std");

pub fn main(init: std.process.Init) !void {
    var buffer: [4096]u8 = undefined;
    const greetings = try std.Io.Dir.cwd().readFile(init.io, "resources/greetings.json", &buffer);
    try std.Io.File.writeStreamingAll(.stdout(), init.io, greetings);
}
