import json
import os
import random

PRESET_FILE = os.path.join(os.path.expanduser("~"), ".databender-plus.json")

# only the settings that differ from the defaults
BUILT_IN = {
    "Old TV": {"scanlines_amount": 45, "noise_amount": 18, "red": 4, "blue": -4},
    "VHS": {"do_shift": True, "shift_prob": 0.15, "shift_max": 18, "red": 9, "blue": -7, "scanlines_amount": 20, "noise_amount": 14},
    "Broken file": {"do_blocks": True, "num_blocks": 70, "min_block_size": 12, "max_block_size": 130, "shift_amount": 160, "compression_amount": 70},
    "Melted": {"sort_mode": "lum", "warp_mode": "sin", "warp_val": 12.0},
    "Acid": {"cswap_mode": "GBR", "xor_glitch_value": 96, "red": 14, "green": -10},
    "Corrupted": {"echo_delay": 60, "echo_strength": 55, "stuck_amount": 30, "stuck_length": 60, "bit_crush": 4}
}

def load_presets():
    if not os.path.exists(PRESET_FILE):
        return {}

    with open(PRESET_FILE, encoding="utf-8") as file:
        presets = json.load(file)

    if not isinstance(presets, dict) or not all(isinstance(p, dict) for p in presets.values()):
        raise ValueError("The preset file is damaged.")
    return presets

def save_presets(presets):
    with open(PRESET_FILE, "w", encoding="utf-8") as file:
        json.dump(presets, file, indent=2)

def random_settings():
    effects = [
        lambda: {"color_offset": random.randint(20, 200)},
        lambda: {"red": random.randint(-40, 40), "green": random.randint(-40, 40), "blue": random.randint(-40, 40)},
        lambda: {"xor_glitch_value": random.randint(16, 255)},
        lambda: {"cswap_mode": random.choice(["RBG", "GRB", "GBR", "BRG", "BGR"])},
        lambda: {"do_shift": True, "shift_prob": round(random.uniform(0.05, 0.6), 2), "shift_max": random.randint(10, 120)},
        lambda: {"do_blocks": True, "num_blocks": random.randint(10, 150), "min_block_size": random.randint(5, 40), "max_block_size": random.randint(41, 200), "shift_amount": random.randint(20, 200)},
        lambda: {"warp_mode": "sin", "warp_val": float(random.randint(3, 30))},
        lambda: {"warp_mode": "normal", "warp_val": float(random.randint(1, 20))},
        lambda: {"pixelation_amount": random.randint(15, 45)},
        lambda: {"sort_mode": random.choice(["lum", "hue"])},
        lambda: {"compression_amount": random.randint(40, 95)},
        lambda: {"scanlines_amount": random.randint(15, 60)},
        lambda: {"noise_amount": random.randint(8, 45)},
        lambda: {"mirror_mode": random.choice(["left", "right", "top", "bottom"])},
        lambda: {"negative_mode": random.choice(["all", "red", "green", "blue"])},
        lambda: {"bit_crush": random.randint(3, 6)},
        lambda: {"echo_delay": random.randint(10, 250), "echo_strength": random.randint(30, 80)},
        lambda: {"stuck_amount": random.randint(10, 60), "stuck_length": random.randint(15, 120)},
        lambda: {"interlace_shift": random.randint(5, 50)}
    ]

    settings = {}
    for effect in random.sample(effects, random.randint(2, 4)):
        settings.update(effect())
    return settings
