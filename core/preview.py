import math

MAX_PIXELS = 1_500_000
PIXEL_SETTINGS = ["red", "green", "blue", "shift_max", "shift_amount", "min_block_size", "max_block_size", "roi_x", "roi_y", "roi_w", "roi_h", "echo_delay", "stuck_length", "interlace_shift"]

def shrink(picture):
    # big pictures are processed as a smaller copy, so the preview keeps up
    scale = min(1, math.sqrt(MAX_PIXELS / (picture.width * picture.height)))
    if scale == 1:
        return picture, scale
    return picture.resize((max(1, round(picture.width * scale)), max(1, round(picture.height * scale)))), scale

def scale_config(config, scale):
    # settings in pixels have to shrink together with the picture
    if scale == 1:
        return config

    scaled = {**config, "scale": scale}
    for name in PIXEL_SETTINGS:
        value = config[name] * scale
        # small values should not disappear completely
        scaled[name] = round(value) or (config[name] > 0) - (config[name] < 0)

    if config["warp_mode"] == "sin":
        scaled["warp_val"] = config["warp_val"] * scale

    if config["pixelation_amount"] > 1:
        # the reverse of the formula in pixelation()
        factor = 1 + 99 * ((config["pixelation_amount"] - 1) / 99) ** 3
        scaled["pixelation_amount"] = 1 + 99 * (max(0, factor * scale - 1) / 99) ** (1 / 3)

    return scaled
