# name shown in the app, its tab, and when it changes the picture
EFFECTS = [
    ("Selected area", "General", lambda c: c["roi_mode"] != "none"),
    ("Flip", "General", lambda c: c["h_flip"] or c["v_flip"]),
    ("Mirror", "General", lambda c: c["mirror_mode"] != "none"),
    ("Color offset", "Colors", lambda c: c["color_offset"] != 0),
    ("Chromatic aberration", "Colors", lambda c: c["red"] or c["green"] or c["blue"]),
    ("XOR glitch", "Colors", lambda c: c["xor_glitch_value"] > 0),
    ("Channel swap", "Colors", lambda c: c["cswap_mode"] != "none"),
    ("Negative", "Colors", lambda c: c["negative_mode"] != "none"),
    ("Bit crush", "Colors", lambda c: c["bit_crush"] > 0),
    ("Row shift", "Distortion", lambda c: c["do_shift"] and c["shift_prob"] > 0 and c["shift_max"] > 0),
    ("Block displacement", "Distortion", lambda c: c["do_blocks"] and c["num_blocks"] > 0 and c["max_block_size"] > 0 and c["shift_amount"] > 0),
    ("Warp", "Distortion", lambda c: c["warp_mode"] == "normal" or (c["warp_mode"] == "sin" and c["warp_val"] != 0)),
    ("Pixelation", "Artifacts", lambda c: c["pixelation_amount"] > 1),
    ("Pixel sort", "Artifacts", lambda c: c["sort_mode"] != "none"),
    ("JPEG compression", "Artifacts", lambda c: c["compression_amount"] > 0),
    ("Scanlines", "Artifacts", lambda c: c["scanlines_amount"] > 0),
    ("Noise", "Artifacts", lambda c: c["noise_amount"] > 0),
    ("Data echo", "Glitch", lambda c: c["echo_strength"] > 0 and c["echo_delay"] > 0),
    ("Stuck rows", "Glitch", lambda c: c["stuck_amount"] > 0 and c["stuck_length"] > 0),
    ("Interlace", "Glitch", lambda c: c["interlace_shift"] != 0)
]

def active_effects(config):
    return [name for name, tab, is_active in EFFECTS if is_active(config)]
