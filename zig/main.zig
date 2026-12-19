const std = @import("std");

extern fn lookup(json: [*]const u8, len: usize, key: [*]const u8, key_len: usize, out: [*]u8, capacity: usize) usize;

fn readString(io: std.Io, path: []const u8, key: []const u8, out: []u8) ![]const u8 {
    var buffer: [4096]u8 = undefined;
    const json = try std.Io.Dir.cwd().readFile(io, path, &buffer);
    const len = lookup(json.ptr, json.len, key.ptr, key.len, out.ptr, out.len);
    if (len == 0) return error.MissingValue;
    return out[0..len];
}

pub fn main(init: std.process.Init) !void {
    var locale_buf: [32]u8 = undefined;
    var greeting_buf: [256]u8 = undefined;
    const locale = try readString(init.io, "resources/settings.json", "locale", &locale_buf);
    const greeting = try readString(init.io, "resources/greetings.json", locale, &greeting_buf);
    try std.Io.File.writeStreamingAll(.stdout(), init.io, greeting);
    try std.Io.File.writeStreamingAll(.stdout(), init.io, "\n");
}
