"""Package and test runfiles producers."""

load("@rules_img//img:image.bzl", "image_from_binary")
load("@rules_runfiles_group//runfiles_group:runfiles_group_analysis_test.bzl", "runfiles_group_analysis_test")

# The Java greeter has nine groups including the Error Prone annotations.
DEFAULT_LAYER_BUDGET = 9

def producer_test(binary):
    """Check coverage and ownership without accepting a synthesized fallback."""
    runfiles_group_analysis_test(
        name = "groups_test",
        size = "small",
        binaries = [binary],
        overlapping_group_behavior = "error",
        require_describer = True,
    )

def producer_image(binary = ":greeter", platforms = []):
    """Package a greeter on the host or on each requested platform."""
    producer_test(binary)
    image_from_binary(
        name = "greeter_image",
        base = "@debian",
        binary = binary,
        layer_budget = DEFAULT_LAYER_BUDGET,
        platforms = platforms,
        use_runfiles_groups = True,
    )
