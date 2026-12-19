const std = @import("std");

// Look up a nonempty string in one of the demo's small JSON dictionaries.
export fn lookup(json: [*]const u8, len: usize, key: [*]const u8, key_len: usize, out: [*]u8, capacity: usize) usize {
    var storage: [16384]u8 = undefined;
    var arena = std.heap.FixedBufferAllocator.init(&storage);
    const parsed = std.json.parseFromSliceLeaky(std.json.Value, arena.allocator(), json[0..len], .{}) catch return 0;
    if (parsed != .object) return 0;
    const value = parsed.object.get(key[0..key_len]) orelse return 0;
    if (value != .string or value.string.len > capacity) return 0;
    @memcpy(out[0..value.string.len], value.string);
    return value.string.len;
}
