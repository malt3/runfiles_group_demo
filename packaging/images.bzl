"""Package the same greeter for two platforms under each policy."""

load("@rules_img//img:image.bzl", "image_from_binary")
load(":producer.bzl", "DEFAULT_LAYER_BUDGET")

def greeter_images(binary):
    """Create comparable image targets from one executable label."""
    for variant, policy in [
        ("auto", "@rules_runfiles_group//runfiles_group:auto"),
        ("protected", "//packaging:application"),
        ("by_repo", "//packaging:repositories"),
        ("two_layers", "//packaging:two_layers"),
        ("without_translations", "//packaging:without_translations"),
    ]:
        image_from_binary(
            name = "greeter_" + variant,
            base = "@debian",
            binary = binary,
            layer_budget = DEFAULT_LAYER_BUDGET,
            platforms = [
                "//platform:linux_amd64",
                "//platform:linux_arm64",
            ],
            policy = policy,
            use_runfiles_groups = True,
        )
