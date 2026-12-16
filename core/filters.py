import numpy as np
from PIL import Image
from typing import Callable
import io

def sort_pixels(data, value: Callable, condition: Callable, rotation: int = 0):
    # https://www.reddit.com/r/pixelsorting/comments/dewpt6/pixel_sorting_in_20_lines_of_python_using_numpy/
    pixels = np.rot90(np.array(data), rotation)
    values = value(pixels)
    edges = np.apply_along_axis(lambda row: np.convolve(row, [-1, 1], 'same'), 0, condition(values))
    intervals = [np.flatnonzero(row) for row in edges]

    for row, key in enumerate(values):
        order = np.split(key, intervals[row])
        for index, interval in enumerate(order[1:]):
            order[index + 1] = np.argsort(interval) + intervals[row][index]
        order[0] = range(order[0].size)
        order = np.concatenate(order)

        for channel in range(3):
            pixels[row, :, channel] = pixels[row, order.astype('uint32'), channel]

    return np.rot90(pixels, -rotation)

def hue(pixels):
    r, g, b = np.split(pixels, 3, 2)
    return np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)[:, :, 0]

def color_offset(data, offset):
    # color offset
    if offset == 0:
        return data
    else:
        return data + offset

def row_shifting(data, probability, max_shift):
    # row shifting
    if max_shift <= 0:
        return data

    height = data.shape[0]
    for i in range(height):
        if np.random.rand() < probability:
            shift = np.random.randint(-max_shift, max_shift)
            data[i] = np.roll(data[i], shift, axis=0)
    return data

def chromatic_aberration(data, red, green, blue):
    # chromatic aberration
    if red != 0:
        data[:,:,0] = np.roll(data[:,:,0], red, axis=1)
    if green != 0:
        data[:,:,1] = np.roll(data[:,:,1], green, axis=1)
    if blue != 0:
        data[:,:,2] = np.roll(data[:,:,2], blue, axis=1)
    else:
        pass

    return data

def channel_swapping(data, mode):
    # channel swapping
    if mode.lower() == "bgr":
        data = data[:,:,[2, 1, 0]]

    elif mode.lower() == "brg":
        data = data[:,:,[2, 0, 1]]

    elif mode.lower() == "grb":
        data = data[:,:,[1, 0, 2]]
    
    elif mode.lower() == "gbr":
        data = data[:,:,[1, 2, 0]]
    
    elif mode.lower() == "rbg":
        data = data[:,:,[0, 2, 1]]
    else:
        pass
    return data

def warp(data, mode, val, scale=1):
    # warping
    height = data.shape[0]
    val = float(val)
    divisor = (21 - val) or 1 # 21 would divide by zero

    for i in range(height):
        if mode == "normal":
            data[i] = np.roll(data[i], int(i/divisor), axis=0)
        elif mode == "sin":
            data[i] = np.roll(data[i], int(val * np.sin(i / (10.0 * scale))), axis=0)
        else: 
            continue
    return data

def block_displacement(data, num_blocks, min_block_size, max_block_size, shift_amount, fixed_mode):
    # block displacement
    height, width = data.shape[:2]
    
    if shift_amount <= 0:
        return data

    # to avoid the block being bigger than the image
    safe_max_size = min(max_block_size, width - 1, height - 1)
    if safe_max_size < 1:
        return data
    safe_min_size = max(1, min(min_block_size, safe_max_size))

    # fixed mode repeats the same blocks on every frame
    rng = np.random.RandomState(24) if fixed_mode else np.random

    for i in range(num_blocks):
        bw = rng.randint(safe_min_size, safe_max_size + 1)
        bh = rng.randint(safe_min_size, safe_max_size + 1)

        src_x = rng.randint(0, width - bw)
        src_y = rng.randint(0, height - bh)

        shift_x = rng.randint(-shift_amount, shift_amount + 1)
        shift_y = rng.randint(-shift_amount, shift_amount + 1)

        dst_x = np.clip(src_x + shift_x, 0, width - bw)
        dst_y = np.clip(src_y + shift_y, 0, height - bh)

        block = data[src_y:src_y+bh, src_x:src_x+bw].copy()
        data[dst_y:dst_y+bh, dst_x:dst_x+bw] = block

    return data

def pixelation(data, amount):
    # pixelation
    if amount == 0:
        return data
    
    normalized = (amount - 1) / 99.0
    factor = 1 + 99 * (normalized ** 3)
    
    height, width = data.shape[:2]

    small_h = max(1, int(height/factor))
    small_w = max(1, int(width/factor))
    
    img = Image.fromarray(data.astype(np.uint8))
    small_img = img.resize((small_w, small_h), Image.Resampling.NEAREST)
    final_img = small_img.resize((width, height), Image.Resampling.NEAREST)

    return np.array(final_img, dtype=data.dtype)

def xor_glitch(data, xor_value):
    # xor glitch

    if xor_value == 0:
        return data
    
    safe_data = np.clip(data, 0, 255).astype(np.uint8)
    glitched = np.bitwise_xor(safe_data, xor_value)
    
    return glitched.astype(data.dtype)

def h_flip(data):
    # horizontal flipping
    data = np.fliplr(data)
    return data

def v_flip(data):
    # vertical flipping
    data = np.flipud(data)
    return data

def mirror(data, mode):
    # copy one half of the picture onto the other
    height, width = data.shape[:2]
    if mode == "left":
        data[:, width - width // 2:] = data[:, :width // 2][:, ::-1].copy()
    elif mode == "right":
        data[:, :width // 2] = data[:, width - width // 2:][:, ::-1].copy()
    elif mode == "top":
        data[height - height // 2:] = data[:height // 2][::-1].copy()
    elif mode == "bottom":
        data[:height // 2] = data[height - height // 2:][::-1].copy()
    return data

def negative(data, mode):
    # flip all colors or a single channel
    if mode == "all":
        return 255 - data % 256
    if mode in ("red", "green", "blue"):
        channel = ("red", "green", "blue").index(mode)
        data[:, :, channel] = 255 - data[:, :, channel] % 256
    return data

def bit_crush(data, bits):
    # remove bits from every color, 7 leaves only two levels
    if bits <= 0:
        return data

    steps = 2 ** (8 - min(bits, 7)) - 1
    return np.round(np.round(data % 256 / 255 * steps) * 255 / steps).astype(data.dtype)

def data_echo(data, delay, strength):
    # treat the raw bytes like sound and add a fading echo
    if delay <= 0 or strength <= 0:
        return data

    raw = (data % 256).astype(np.float32).ravel()
    middle = raw.mean() # keeps dark pictures from turning black
    raw -= middle
    offset = delay * 3 + 1 # one extra byte, so every repeat lands on another color
    volume = min(strength, 100) / 100
    echo = raw + sum(np.roll(raw, offset * i) * volume ** i for i in (1, 2, 3))
    return np.clip(echo + middle, 0, 255).astype(data.dtype).reshape(data.shape)

def stuck_rows(data, amount, length):
    # rows that freeze and smear downwards
    if amount <= 0 or length <= 0:
        return data

    height = data.shape[0]
    for i in range(max(1, round(height * min(amount, 100) / 100 / length))):
        start = np.random.randint(0, height)
        end = start + np.random.randint(1, length + 1)
        data[start:end + 1] = data[start].copy()
    return data

def odd_lines(height):
    # every other line, thicker on big images so it stays visible
    thickness = max(1, round(height / 480))
    return (np.arange(height) // thickness) % 2 == 1

def interlace(data, shift):
    # push every other line sideways
    if shift == 0:
        return data

    lines = odd_lines(data.shape[0])
    data[lines] = np.roll(data[lines], shift, axis=1)
    return data

def scanlines(data, amount):
    # darken every other line, like an old TV
    if amount <= 0:
        return data

    data = data % 256
    lines = odd_lines(data.shape[0])
    data[lines] = data[lines] * (100 - min(amount, 100)) // 100
    return data

def noise(data, amount):
    # film grain
    if amount <= 0:
        return data

    grain = np.random.normal(0, min(amount, 100), (*data.shape[:2], 1))
    return np.clip(data % 256 + grain, 0, 255).astype(data.dtype)

def jpeg_compression(data, amount):
    # jpeg compression
    if amount <= 0:
        return data

    normalized_inverse = (100 - amount) / 100.0
    quality = max(1, int(100 * (0.01 ** (amount / 100.0))))
    
    safe_data = np.clip(data, 0, 255).astype(np.uint8)
    img = Image.fromarray(safe_data)

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=quality)
    buffer.seek(0)
    compressed_img = Image.open(buffer)

    return np.array(compressed_img, dtype=data.dtype)