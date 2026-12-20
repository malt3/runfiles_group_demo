"""Compare runfiles group membership across configured binaries."""

load("@rules_runfiles_group//runfiles_group:identity_packager.bzl", "RunfilesGroupIdentityInfo")
load("@rules_runfiles_group//runfiles_group:packager.bzl", "packager")

def entries(rf):
    """Return the logical entries of a Bazel runfiles tree."""
    # Compare paths, including the targets of runfiles links. A toolchain
    # transition can produce distinct File objects for the same logical path.
    result = {("file", f.short_path): True for f in rf.files.to_list()}
    for kind, links in [("link", rf.symlinks), ("root", rf.root_symlinks)]:
        for link in links.to_list():
            result[(kind, link.path, link.target_file.short_path)] = True
    for path in rf.empty_filenames.to_list():
        result[("empty", path)] = True
    return result

def groups(ctx, binary):
    """Return the entries owned by each identity group before image policy."""
    info = binary[RunfilesGroupIdentityInfo]
    if info.fallback != None:
        fail("Missing describer for " + str(binary.label))
    result = packager.finalize(ctx, info, packager.IDENTITY_OPS, aspect_hints = [])
    return {
        packager.name_str(g.name): entries(packager.runfiles(ctx, g.handle))
        for g in result.groups
    }
