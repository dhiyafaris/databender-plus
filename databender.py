import tkinter as tk
import customtkinter as ctk
from tkinter import filedialog, messagebox

# for image and array processing
import numpy as np
from PIL import Image, ImageOps

# for processing video
import os
import random
import tempfile
import time
import imageio

# for update functions
import urllib.request
import json
import ssl
import certifi

import webbrowser
import re
import threading
import queue

from core.active import EFFECTS, active_effects
from core.filters import *
from core.processor import apply_effects
from core.preview import shrink, scale_config
from core.presets import BUILT_IN, load_presets, save_presets, random_settings

MAX_VIDEO_MINUTES = 10
WARNING_MINUTES = 10
MAX_HISTORY = 20

# settings typed as numbers, with the name used in error messages
NUMBER_NAMES = {
    "roi_x": "X Pos",
    "roi_y": "Y Pos",
    "roi_w": "Width",
    "roi_h": "Height",
    "color_offset": "Color Offset",
    "red": "Red Shift",
    "green": "Green Shift",
    "blue": "Blue Shift",
    "xor_glitch_value": "XOR Glitch",
    "bit_crush": "Bit Crush",
    "shift_prob": "Row Shifting: Probability",
    "shift_max": "Row Shifting: Max Shift",
    "num_blocks": "Block Displacement: Blocks",
    "min_block_size": "Block Displacement: Min Size",
    "max_block_size": "Block Displacement: Max Size",
    "shift_amount": "Block Displacement: Max Shift",
    "warp_val": "Warping: Intensity",
    "pixelation_amount": "Pixelation",
    "compression_amount": "JPEG Compression",
    "scanlines_amount": "Scanlines",
    "noise_amount": "Noise",
    "echo_strength": "Data Echo: Strength",
    "echo_delay": "Data Echo: Delay",
    "stuck_amount": "Stuck Rows: Amount",
    "stuck_length": "Stuck Rows: Max Length",
    "interlace_shift": "Interlace"
}

class databender:
    def __init__(self, root):
        self.version = "v1.3.6"
        self.repo_url = "dhiyafaris/databender-plus"
        self.update_queue = queue.Queue()

        self.root = root
        self.root.title("databender plus")

        self.root.minsize(900, 750)
        self.root.geometry("1100x750")
        self.root.resizable(True, True)

        self.image_path = None
        self.video_exts = [".mp4", ".avi", ".mov", ".mkv"]
        self.stop_processing = False
        self.info_window = None
        self.seed = random.getrandbits(32)
        self.history = [] # earlier settings and seeds for the Back button
        self.active = None

        self.preview_source = None # small copy of the opened file
        self.preview_scale = 1
        self.preview_image = None
        self.preview_pending = False

        self.no_preset = "Choose a preset"
        try:
            self.presets = load_presets()
        except (OSError, ValueError) as e:
            self.presets = {}
            messagebox.showerror("Error", f"Could not load your presets:\n{e}")

        self.create_widgets()

        # config name -> variable, used by processing, presets, Randomize and Reset
        self.settings = {
            "roi_mode": self.var_roi_mode,
            "roi_x": self.var_roi_x,
            "roi_y": self.var_roi_y,
            "roi_w": self.var_roi_w,
            "roi_h": self.var_roi_h,
            "h_flip": self.var_do_h_flip,
            "v_flip": self.var_do_v_flip,
            "color_offset": self.var_color_offset,
            "do_shift": self.var_do_shift,
            "shift_prob": self.var_probability,
            "shift_max": self.var_shift,
            "red": self.var_red,
            "green": self.var_green,
            "blue": self.var_blue,
            "cswap_mode": self.var_channel_swapping_mode,
            "sort_mode": self.var_sort_mode,
            "warp_mode": self.var_warp_mode,
            "warp_val": self.var_warp_val,
            "do_blocks": self.var_do_blocks,
            "num_blocks": self.var_num_blocks,
            "min_block_size": self.var_min_block_size,
            "max_block_size": self.var_max_block_size,
            "shift_amount": self.var_shift_amount,
            "fixed_mode": self.var_fixed_mode,
            "pixelation_amount": self.var_pixelation_amount,
            "xor_glitch_value": self.var_xor_glitch_value,
            "compression_amount": self.var_jpeg_compression_amount,
            "scanlines_amount": self.var_scanlines_amount,
            "noise_amount": self.var_noise_amount,
            "mirror_mode": self.var_mirror_mode,
            "negative_mode": self.var_negative_mode,
            "bit_crush": self.var_bit_crush,
            "echo_delay": self.var_echo_delay,
            "echo_strength": self.var_echo_strength,
            "stuck_amount": self.var_stuck_amount,
            "stuck_length": self.var_stuck_length,
            "interlace_shift": self.var_interlace_shift
        }
        self.defaults = {name: var.get() for name, var in self.settings.items()}

        for var in self.settings.values():
            var.trace_add("write", lambda *_: self.schedule_preview())
        self.schedule_preview()

    def create_widgets(self):
        # ctk.set_default_color_theme("theme.json")
        # ==========================================
        #               1. Top Frame
        # ==========================================
        top_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        top_frame.pack(side="top", fill="x", padx=10, pady=(10, 5))
        
        self.btn_open = ctk.CTkButton(top_frame, text="Upload File",corner_radius=6 ,command=self.load_file)
        self.btn_open.pack(side="left")
        
        self.lbl_file = ctk.CTkLabel(top_frame, text="No file uploaded")
        self.lbl_file.pack(side="left", padx=10)

        ctk.CTkButton(top_frame, text="Info", width=70, corner_radius=6, command=self.show_info).pack(side="right")

        # ==========================================
        #              2. Bottom Frame
        # ==========================================
        bottom_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        bottom_frame.pack(side="bottom", fill="x", padx=10, pady=(5, 15))

        self.progress_frame = ctk.CTkFrame(bottom_frame, fg_color="transparent")
        self.progress_frame.pack(fill="x", pady=(0, 5))
        
        self.lbl_status = ctk.CTkLabel(self.progress_frame, text="")
        self.lbl_status.pack(side="top", anchor="w")
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, variable=self.progress_var, orientation="horizontal")
        
        action_frame = ctk.CTkFrame(bottom_frame, fg_color="transparent")
        action_frame.pack(fill="x")

        self.btn_random = ctk.CTkButton(action_frame, text="Randomize", width=100, corner_radius=6, command=self.randomize, height=40)
        self.btn_random.pack(side="left", padx=(0, 5))

        self.btn_back = ctk.CTkButton(action_frame, text="Back", width=70, corner_radius=6, command=self.go_back, height=40, state="disabled")
        self.btn_back.pack(side="left", padx=(0, 5))

        ctk.CTkButton(action_frame, text="Reset", width=70, corner_radius=6, command=self.reset_settings, height=40).pack(side="left", padx=(0, 5))

        self.btn_save = ctk.CTkButton(action_frame, text="Save as...",corner_radius=6, command=lambda: self.process(save=True), height=40)
        self.btn_save.pack(side="left", fill="x", expand=True)

        # ==========================================
        #               3. Tab View
        # ==========================================
        content_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        content_frame.pack(side="top", fill="both", expand=True, padx=10, pady=5)

        controls_frame = ctk.CTkFrame(content_frame, width=530, fg_color="transparent")
        controls_frame.pack(side="left", fill="y")
        controls_frame.pack_propagate(False) # keeps the extra space for the preview

        self.tabview = ctk.CTkTabview(controls_frame, fg_color="transparent")
        self.tabview.pack(fill="both", expand=True)

        # Live Preview
        preview_frame = ctk.CTkFrame(content_frame, border_width=2, border_color="#555555", corner_radius=6)
        preview_frame.pack(side="right", fill="both", expand=True, padx=(10, 0), pady=(18, 0))

        preview_bar = ctk.CTkFrame(preview_frame, fg_color="transparent")
        preview_bar.pack(side="bottom", fill="x", padx=10, pady=(0, 10))
        ctk.CTkLabel(preview_bar, text="Hold to compare").pack(side="left")
        ctk.CTkButton(preview_bar, text="New pattern", width=100, corner_radius=6, command=self.new_pattern).pack(side="right")
        self.btn_preview = ctk.CTkButton(preview_bar, text="Full size", width=80, corner_radius=6, command=lambda: self.process(save=False))
        self.btn_preview.pack(side="right", padx=(0, 5))

        self.txt_active = ctk.CTkTextbox(preview_frame, height=48, wrap="word", fg_color="transparent", state="disabled", cursor="arrow")
        self.txt_active.pack(side="bottom", fill="x", padx=5)
        self.txt_active.tag_config("link", foreground="#5AA9E6")
        self.txt_active.tag_bind("link", "<Enter>", lambda event: self.txt_active.configure(cursor="hand2"))
        self.txt_active.tag_bind("link", "<Leave>", lambda event: self.txt_active.configure(cursor="arrow"))
        for name, tab, _ in EFFECTS:
            self.txt_active.tag_bind(name, "<Button-1>", lambda event, tab=tab: self.tabview.set(tab))

        self.preview_area = ctk.CTkFrame(preview_frame, fg_color="transparent")
        self.preview_area.pack(side="top", fill="both", expand=True, padx=10, pady=10)
        self.preview_area.pack_propagate(False)
        self.preview_area.bind("<Configure>", lambda event: self.show_preview())

        self.lbl_preview = ctk.CTkLabel(self.preview_area, text="Upload a file to see the live preview")
        self.lbl_preview.pack(expand=True)
        self.lbl_preview.bind("<ButtonPress-1>", lambda event: self.show_preview(original=True))
        self.lbl_preview.bind("<ButtonRelease-1>", lambda event: self.show_preview())

        tab_gen = self.tabview.add("General")
        tab_col = self.tabview.add("Colors")
        tab_dist = self.tabview.add("Distortion")
        tab_artif = self.tabview.add("Artifacts")
        tab_glitch = self.tabview.add("Glitch")

        # ------------------------------------------
        #               TAB 1: General
        # ------------------------------------------
        # Info
        info_title_lbl = ctk.CTkLabel(tab_gen, text="Info", font=ctk.CTkFont(weight="bold"))
        info_title_lbl.pack(anchor="w", padx=5, pady=(5, 0))

        info_frame = ctk.CTkFrame(tab_gen, border_width=2, border_color="#555555", corner_radius=6)
        info_frame.pack(fill="x", pady=(0, 10))

        self.var_info_x = tk.StringVar(value="X: ")
        self.var_info_y = tk.StringVar(value="Y: ")

        self.lbl_info_x = ctk.CTkLabel(info_frame, textvariable=self.var_info_x)
        self.lbl_info_x.grid(row=0, column=0, padx=(15, 20), pady=8)
        self.lbl_info_y = ctk.CTkLabel(info_frame, textvariable=self.var_info_y)
        self.lbl_info_y.grid(row=0, column=1, padx=5, pady=8)

        # Presets
        preset_title_lbl = ctk.CTkLabel(tab_gen, text="Presets", font=ctk.CTkFont(weight="bold"))
        preset_title_lbl.pack(anchor="w", padx=5, pady=(5, 0))

        preset_frame = ctk.CTkFrame(tab_gen, border_width=2, border_color="#555555", corner_radius=6)
        preset_frame.pack(fill="x", pady=(0, 10))

        preset_frame.columnconfigure(0, weight=1)

        self.var_preset = tk.StringVar(value=self.no_preset)
        self.cmb_preset = ctk.CTkComboBox(preset_frame, variable=self.var_preset, state="readonly", command=self.choose_preset)
        self.cmb_preset.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        self.refresh_presets()
        ctk.CTkButton(preset_frame, text="Save preset", width=90, corner_radius=6, command=self.save_preset).grid(row=0, column=1, pady=10)
        ctk.CTkButton(preset_frame, text="Delete", width=70, corner_radius=6, command=self.delete_preset).grid(row=0, column=2, padx=10, pady=10)

        # ROI
        roi_title_lbl = ctk.CTkLabel(tab_gen, text="Region of Interest (Area Mask)", font=ctk.CTkFont(weight="bold"))
        roi_title_lbl.pack(anchor="w", padx=5, pady=(5, 0))

        roi_frame = ctk.CTkFrame(tab_gen, border_width=2, border_color="#555555", corner_radius=6)
        roi_frame.pack(fill="x", pady=(0, 10))

        roi_frame.columnconfigure(1, weight=1)
        roi_frame.columnconfigure(4, weight=1)

        ctk.CTkLabel(roi_frame, text="Mode:").grid(row=0, column=0, sticky="e", padx=10, pady=(10, 5))
        self.var_roi_mode = tk.StringVar(value="none")
        ctk.CTkComboBox(roi_frame, variable=self.var_roi_mode, values=["none", "inside", "outside"], state="readonly", width=120).grid(row=0, column=1, sticky="w", pady=(10, 5))

        ctk.CTkLabel(roi_frame, text="X Pos:").grid(row=1, column=0, sticky="e", padx=10, pady=5)
        self.var_roi_x = tk.IntVar(value=0)
        self.slider_roi_x = ctk.CTkSlider(roi_frame, from_=0, to=100, variable=self.var_roi_x, command=lambda v: self.var_roi_x.set(int(float(v))))
        self.slider_roi_x.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        ctk.CTkEntry(roi_frame, textvariable=self.var_roi_x, width=60).grid(row=1, column=2, sticky="w", pady=5)

        ctk.CTkLabel(roi_frame, text="Y Pos:").grid(row=1, column=3, sticky="e", padx=10, pady=5)
        self.var_roi_y = tk.IntVar(value=0)
        self.slider_roi_y = ctk.CTkSlider(roi_frame, from_=0, to=100, variable=self.var_roi_y, command=lambda v: self.var_roi_y.set(int(float(v))))
        self.slider_roi_y.grid(row=1, column=4, sticky="ew", padx=5, pady=5)
        ctk.CTkEntry(roi_frame, textvariable=self.var_roi_y, width=60).grid(row=1, column=5, sticky="w", padx=10, pady=5)

        ctk.CTkLabel(roi_frame, text="Width").grid(row=2, column=0, sticky="e", padx=10, pady=(5, 10))
        self.var_roi_w = tk.IntVar(value=200)
        ctk.CTkEntry(roi_frame, textvariable=self.var_roi_w, width=60).grid(row=2, column=1, sticky="w", pady=(5, 10))

        ctk.CTkLabel(roi_frame, text="Height").grid(row=2, column=3, sticky="e", padx=10, pady=(5, 10))
        self.var_roi_h = tk.IntVar(value=200)
        ctk.CTkEntry(roi_frame, textvariable=self.var_roi_h, width=60).grid(row=2, column=4, sticky="w", pady=(5, 10))

        # Flips
        flip_title_lbl = ctk.CTkLabel(tab_gen, text="Flipping and Mirror", font=ctk.CTkFont(weight="bold"))
        flip_title_lbl.pack(anchor="w", padx=5, pady=(5, 0))

        flip_frame = ctk.CTkFrame(tab_gen, border_width=2, border_color="#555555", corner_radius=6)
        flip_frame.pack(fill="x", pady=(0, 10))

        flip_frame.columnconfigure(1, weight=1)

        self.var_do_h_flip = tk.BooleanVar(value=False)
        self.var_do_v_flip = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(flip_frame, text="Horizontal", variable=self.var_do_h_flip, checkbox_width=20, checkbox_height=20, corner_radius=6, border_width=2).grid(row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 5))
        ctk.CTkCheckBox(flip_frame, text="Vertical", variable=self.var_do_v_flip, checkbox_width=20, checkbox_height=20, corner_radius=6, border_width=2).grid(row=1, column=0, columnspan=2, sticky="w", padx=10, pady=(0, 10))

        ctk.CTkLabel(flip_frame, text="Mirror:").grid(row=2, column=0, sticky="w", padx=10, pady=(0, 10))
        self.var_mirror_mode = tk.StringVar(value="none")
        ctk.CTkComboBox(flip_frame, variable=self.var_mirror_mode, values=["none", "left", "right", "top", "bottom"], state="readonly", width=100).grid(row=2, column=1, sticky="w", pady=(0, 10))
        
        # ------------------------------------------
        #               TAB 2: Colors
        # ------------------------------------------
        # Color Manipulation
        color_offset_title_lbl = ctk.CTkLabel(tab_col, text="Color Manipulation", font=ctk.CTkFont(weight="bold"))
        color_offset_title_lbl.pack(anchor="w", padx=5, pady=(5, 0))

        color_frame = ctk.CTkFrame(tab_col, border_width=2, border_color="#555555", corner_radius=6)
        color_frame.pack(fill="x", pady=(0, 10))

        color_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(color_frame, text="Color Offset:").grid(row=0, column=0, sticky="e", padx=10, pady=10)
        self.var_color_offset = tk.IntVar(value=0)
        ctk.CTkSlider(color_frame, from_=0, to=255, variable=self.var_color_offset, command=lambda v: self.var_color_offset.set(int(float(v)))).grid(row=0, column=1, sticky="ew", padx=10)
        ctk.CTkEntry(color_frame, textvariable=self.var_color_offset, width=50).grid(row=0, column=2, sticky="w", padx=10)

        # Chromatic Aberration
        aberration_title_lbl = ctk.CTkLabel(tab_col, text="Chromatic Aberration", font=ctk.CTkFont(weight="bold"))
        aberration_title_lbl.pack(anchor="w", padx=5, pady=(5, 0))
        
        aberration_frame = ctk.CTkFrame(tab_col, border_width=2, border_color="#555555", corner_radius=6)
        aberration_frame.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(aberration_frame, text="Red Shift (px):").grid(row=0, column=0, sticky="w", padx=10, pady=(10, 5))
        self.var_red = tk.IntVar(value=0)
        ctk.CTkEntry(aberration_frame, textvariable=self.var_red, width=60).grid(row=0, column=1, sticky="w", pady=(10, 5))
        
        ctk.CTkLabel(aberration_frame, text="Green Shift (px):").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        self.var_green = tk.IntVar(value=0)
        ctk.CTkEntry(aberration_frame, textvariable=self.var_green, width=60).grid(row=1, column=1, sticky="w", pady=5)
        
        ctk.CTkLabel(aberration_frame, text="Blue Shift (px):").grid(row=2, column=0, sticky="w", padx=10, pady=(5, 10))
        self.var_blue = tk.IntVar(value=0)
        ctk.CTkEntry(aberration_frame, textvariable=self.var_blue, width=60).grid(row=2, column=1, sticky="w", pady=(5, 10))

        # XOR Glitch
        xor_title_lbl = ctk.CTkLabel(tab_col, text="XOR Glitch", font=ctk.CTkFont(weight="bold"))
        xor_title_lbl.pack(anchor="w", padx=5, pady=(5, 0))

        xor_frame = ctk.CTkFrame(tab_col, border_width=2, border_color="#555555", corner_radius=6)
        xor_frame.pack(fill="x", pady=(0, 10))

        xor_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(xor_frame, text="Value:").grid(row=0, column=0, sticky="e", padx=10, pady=10)
        self.var_xor_glitch_value = tk.IntVar(value=0)
        ctk.CTkSlider(xor_frame, from_=0, to=255, variable=self.var_xor_glitch_value, command=lambda v: self.var_xor_glitch_value.set(int(float(v)))).grid(row=0, column=1, sticky="ew", padx=10)
        ctk.CTkEntry(xor_frame, textvariable=self.var_xor_glitch_value, width=50).grid(row=0, column=2, sticky="w", padx=10)

        # Channel Swapping
        swap_title_lbl = ctk.CTkLabel(tab_col, text="Channel Swapping and Negative", font=ctk.CTkFont(weight="bold"))
        swap_title_lbl.pack(anchor="w", padx=5, pady=(0, 2))
        
        swapping_frame = ctk.CTkFrame(tab_col, border_width=2, border_color="#555555", corner_radius=6)
        swapping_frame.pack(fill="x")
        
        ctk.CTkLabel(swapping_frame, text="Mode:").grid(row=0, column=0, sticky="w", padx=10, pady=10)
        self.var_channel_swapping_mode = tk.StringVar(value="none")
        ctk.CTkComboBox(swapping_frame, variable=self.var_channel_swapping_mode, values=["none", "RBG", "GRB", "GBR", "BRG", "BGR"], state="readonly", width=100).grid(row=0, column=1, sticky="w", padx=5, pady=10)

        ctk.CTkLabel(swapping_frame, text="Negative:").grid(row=0, column=2, sticky="w", padx=(25, 10), pady=10)
        self.var_negative_mode = tk.StringVar(value="none")
        ctk.CTkComboBox(swapping_frame, variable=self.var_negative_mode, values=["none", "all", "red", "green", "blue"], state="readonly", width=100).grid(row=0, column=3, sticky="w", padx=5, pady=10)

        # Bit Crush
        self.var_bit_crush = tk.IntVar(value=0)
        self.add_slider_group(tab_col, "Bit Crush", [("Bits removed:", self.var_bit_crush, 7)])

        # ------------------------------------------
        #              TAB 3: Distortion
        # ------------------------------------------
        # Row Shifting
        shift_title_lbl = ctk.CTkLabel(tab_dist, text="Row Shifting", font=ctk.CTkFont(weight="bold"))
        shift_title_lbl.pack(anchor="w", padx=5, pady=(5, 0))

        shift_frame = ctk.CTkFrame(tab_dist, border_width=2, border_color="#555555", corner_radius=6)
        shift_frame.pack(fill="x", pady=(0, 10))

        self.var_do_shift = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(shift_frame, text="Enable", variable=self.var_do_shift, checkbox_width=20, checkbox_height=20, corner_radius=6, border_width=2).grid(row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 5))
        ctk.CTkLabel(shift_frame, text="Probability (0.0-1.0):").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        
        self.var_probability = tk.DoubleVar(value=0.2)
        ctk.CTkEntry(shift_frame, textvariable=self.var_probability, width=60).grid(row=1, column=1, sticky="w", padx=5, pady=5)
        ctk.CTkLabel(shift_frame, text="Max Shift (px):").grid(row=2, column=0, sticky="w", padx=10, pady=(5, 10))
        
        self.var_shift = tk.IntVar(value=50)
        ctk.CTkEntry(shift_frame, textvariable=self.var_shift, width=60).grid(row=2, column=1, sticky="w", padx=5, pady=(5, 10))

        # Block Displacement
        title_displace_lbl = ctk.CTkLabel(tab_dist, text="Block Displacement", font=ctk.CTkFont(weight="bold"))
        title_displace_lbl.pack(anchor="w", padx=5, pady=(5, 0))

        displace_frame = ctk.CTkFrame(tab_dist, border_width=2, border_color="#555555", corner_radius=6)
        displace_frame.pack(fill="x", pady=(0, 10))

        displace_frame.columnconfigure(1, weight=1)
        
        self.var_do_blocks = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(displace_frame, text="Enable", variable=self.var_do_blocks, checkbox_width=20, checkbox_height=20, corner_radius=6, border_width=2).grid(row=0, column=0, columnspan=3, sticky="w", padx=10, pady=(10, 5))
        
        ctk.CTkLabel(displace_frame, text="Blocks:").grid(row=1, column=0, sticky="w", padx=10, pady=2)
        self.var_num_blocks = tk.IntVar(value=0)
        ctk.CTkSlider(displace_frame, from_=0, to=500, variable=self.var_num_blocks, command=lambda v: self.var_num_blocks.set(int(float(v)))).grid(row=1, column=1, sticky="ew", padx=5)
        ctk.CTkEntry(displace_frame, textvariable=self.var_num_blocks, width=40).grid(row=1, column=2, sticky="w", padx=(0, 10))
        
        ctk.CTkLabel(displace_frame, text="Min Size (px):").grid(row=2, column=0, sticky="w", padx=10, pady=2)
        self.var_min_block_size = tk.IntVar(value=0)
        ctk.CTkSlider(displace_frame, from_=0, to=500, variable=self.var_min_block_size, command=lambda v: self.var_min_block_size.set(int(float(v)))).grid(row=2, column=1, sticky="ew", padx=5)
        ctk.CTkEntry(displace_frame, textvariable=self.var_min_block_size, width=40).grid(row=2, column=2, sticky="w", padx=(0, 10))

        ctk.CTkLabel(displace_frame, text="Max Size (px):").grid(row=3, column=0, sticky="w", padx=10, pady=2)
        self.var_max_block_size = tk.IntVar(value=0)
        ctk.CTkSlider(displace_frame, from_=0, to=500, variable=self.var_max_block_size, command=lambda v: self.var_max_block_size.set(int(float(v)))).grid(row=3, column=1, sticky="ew", padx=5)
        ctk.CTkEntry(displace_frame, textvariable=self.var_max_block_size, width=40).grid(row=3, column=2, sticky="w", padx=(0, 10))
        
        ctk.CTkLabel(displace_frame, text="Max Shift (px):").grid(row=4, column=0, sticky="w", padx=10, pady=(2, 10))
        self.var_shift_amount = tk.IntVar(value=0)
        ctk.CTkSlider(displace_frame, from_=0, to=500, variable=self.var_shift_amount, command=lambda v: self.var_shift_amount.set(int(float(v)))).grid(row=4, column=1, sticky="ew", padx=5, pady=(0, 10))
        ctk.CTkEntry(displace_frame, textvariable=self.var_shift_amount, width=40).grid(row=4, column=2, sticky="w", padx=(0, 10), pady=(0, 10))

        self.var_fixed_mode = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(displace_frame, text="Fix Position (Video)", variable=self.var_fixed_mode, checkbox_width=20, checkbox_height=20, corner_radius=6, border_width=2).grid(row=5, column=0, columnspan=3, sticky="w", padx=10, pady=(0, 10))

        # Warping
        warp_title_lbl = ctk.CTkLabel(tab_dist, text="Warping", font=ctk.CTkFont(weight="bold"))
        warp_title_lbl.pack(anchor="w", padx=5, pady=(5, 0))
        
        warp_frame = ctk.CTkFrame(tab_dist, border_width=2, border_color="#555555", corner_radius=6)
        warp_frame.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(warp_frame, text="Mode:").grid(row=0, column=0, sticky="w", padx=10, pady=(10, 5))
        self.var_warp_mode = tk.StringVar(value="none")
        ctk.CTkComboBox(warp_frame, variable=self.var_warp_mode, values=["none", "normal", "sin"], state="readonly", width=100).grid(row=0, column=1, sticky="w", pady=(10, 5))
        
        ctk.CTkLabel(warp_frame, text="Intensity:").grid(row=1, column=0, sticky="w", padx=10, pady=(5, 10))
        self.var_warp_val = tk.DoubleVar(value=0.0)
        ctk.CTkEntry(warp_frame, textvariable=self.var_warp_val, width=60).grid(row=1, column=1, sticky="w", pady=(5, 10))

        # ------------------------------------------
        #              TAB 4: Artifacts
        # ------------------------------------------
        # Pixelation
        pixelation_title_lbl = ctk.CTkLabel(tab_artif, text="Pixelation", font=ctk.CTkFont(weight="bold"))
        pixelation_title_lbl.pack(anchor="w", padx=5, pady=(5, 0))

        pixel_frame = ctk.CTkFrame(tab_artif, border_width=2, border_color="#555555", corner_radius=6)
        pixel_frame.pack(fill="x", pady=(0, 10))

        pixel_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(pixel_frame, text="Pixelation amount:").grid(row=0, column=0, sticky="e", padx=10, pady=10)
        self.var_pixelation_amount = tk.IntVar(value=0)
        ctk.CTkSlider(pixel_frame, from_=0, to=100, variable=self.var_pixelation_amount, command=lambda v: self.var_pixelation_amount.set(int(float(v)))).grid(row=0, column=1, sticky="ew", padx=10)
        ctk.CTkEntry(pixel_frame, textvariable=self.var_pixelation_amount, width=50).grid(row=0, column=2, sticky="w", padx=10)

        # Pixel Sorting        
        sort_title_lbl = ctk.CTkLabel(tab_artif, text="Pixel Sorting", font=ctk.CTkFont(weight="bold"))
        sort_title_lbl.pack(anchor="w", padx=5, pady=(0, 2))
        
        sorting_frame = ctk.CTkFrame(tab_artif, border_width=2, border_color="#555555", corner_radius=6)
        sorting_frame.pack(fill="x")
        
        ctk.CTkLabel(sorting_frame, text="Mode:").grid(row=0, column=0, sticky="w", padx=10, pady=10)
        self.var_sort_mode = tk.StringVar(value="none")
        ctk.CTkComboBox(sorting_frame, variable=self.var_sort_mode, values=["none", "lum", "hue"], state="readonly", width=100).grid(row=0, column=1, sticky="w", padx=5, pady=10)

        # JPEG Compression
        compression_title_lbl = sort_title_lbl = ctk.CTkLabel(tab_artif, text="JPEG Compression", font=ctk.CTkFont(weight="bold"))
        compression_title_lbl.pack(anchor="w", padx=5, pady=(10, 2))

        compression_frame = ctk.CTkFrame(tab_artif, border_width=2, border_color="#555555", corner_radius=6)
        compression_frame.pack(fill="x")

        compression_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(compression_frame, text="Value:").grid(row=0, column=0, sticky="e", padx=10, pady=10)
        self.var_jpeg_compression_amount = tk.IntVar(value=0)
        ctk.CTkSlider(compression_frame, from_=0, to=100, variable=self.var_jpeg_compression_amount, command=lambda v: self.var_jpeg_compression_amount.set(int(float(v)))).grid(row=0, column=1, sticky="ew", padx=10)
        ctk.CTkEntry(compression_frame, textvariable=self.var_jpeg_compression_amount, width=50).grid(row=0, column=2, sticky="w", padx=10)

        # Scanlines and Noise
        screen_title_lbl = ctk.CTkLabel(tab_artif, text="Scanlines and Noise", font=ctk.CTkFont(weight="bold"))
        screen_title_lbl.pack(anchor="w", padx=5, pady=(10, 2))

        screen_frame = ctk.CTkFrame(tab_artif, border_width=2, border_color="#555555", corner_radius=6)
        screen_frame.pack(fill="x")

        screen_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(screen_frame, text="Scanlines:").grid(row=0, column=0, sticky="e", padx=10, pady=(10, 5))
        self.var_scanlines_amount = tk.IntVar(value=0)
        ctk.CTkSlider(screen_frame, from_=0, to=100, variable=self.var_scanlines_amount, command=lambda v: self.var_scanlines_amount.set(int(float(v)))).grid(row=0, column=1, sticky="ew", padx=10, pady=(10, 5))
        ctk.CTkEntry(screen_frame, textvariable=self.var_scanlines_amount, width=50).grid(row=0, column=2, sticky="w", padx=10, pady=(10, 5))

        ctk.CTkLabel(screen_frame, text="Noise:").grid(row=1, column=0, sticky="e", padx=10, pady=(5, 10))
        self.var_noise_amount = tk.IntVar(value=0)
        ctk.CTkSlider(screen_frame, from_=0, to=100, variable=self.var_noise_amount, command=lambda v: self.var_noise_amount.set(int(float(v)))).grid(row=1, column=1, sticky="ew", padx=10, pady=(5, 10))
        ctk.CTkEntry(screen_frame, textvariable=self.var_noise_amount, width=50).grid(row=1, column=2, sticky="w", padx=10, pady=(5, 10))

        # ------------------------------------------
        #               TAB 5: Glitch
        # ------------------------------------------
        self.var_echo_delay = tk.IntVar(value=40)
        self.var_echo_strength = tk.IntVar(value=0)
        self.add_slider_group(tab_glitch, "Data Echo", [("Strength:", self.var_echo_strength, 100), ("Delay (px):", self.var_echo_delay, 500)])

        self.var_stuck_amount = tk.IntVar(value=0)
        self.var_stuck_length = tk.IntVar(value=40)
        self.add_slider_group(tab_glitch, "Stuck Rows", [("Amount:", self.var_stuck_amount, 100), ("Max Length (px):", self.var_stuck_length, 300)])

        self.var_interlace_shift = tk.IntVar(value=0)
        self.add_slider_group(tab_glitch, "Interlace", [("Shift (px):", self.var_interlace_shift, 100)])

    def add_slider_group(self, tab, title, sliders):
        ctk.CTkLabel(tab, text=title, font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=5, pady=(10, 2))

        frame = ctk.CTkFrame(tab, border_width=2, border_color="#555555", corner_radius=6)
        frame.pack(fill="x")
        frame.columnconfigure(1, weight=1)

        for row, (label, var, maximum) in enumerate(sliders):
            ctk.CTkLabel(frame, text=label).grid(row=row, column=0, sticky="e", padx=10, pady=8)
            ctk.CTkSlider(frame, from_=0, to=maximum, variable=var, command=lambda v, var=var: var.set(int(float(v)))).grid(row=row, column=1, sticky="ew", padx=10)
            ctk.CTkEntry(frame, textvariable=var, width=50).grid(row=row, column=2, sticky="w", padx=10)

    def show_info(self):
        if self.info_window is None:
            self.create_info_window()
        self.info_window.deiconify()
        self.info_window.after(50, self.info_window.lift)

    def create_info_window(self):
        window = self.info_window = ctk.CTkToplevel(self.root)
        window.title("Info")
        window.resizable(False, False)
        window.transient(self.root)
        # only hidden, so a running update check can still finish
        window.protocol("WM_DELETE_WINDOW", window.withdraw)

        def add_text(text, bold=False, size=13, pady=(0, 0)):
            font = ctk.CTkFont(size=size, weight="bold" if bold else "normal")
            ctk.CTkLabel(window, text=text, font=font, justify="left", wraplength=420).pack(anchor="w", padx=20, pady=pady)

        add_text("databender plus", bold=True, size=20, pady=(15, 0))
        add_text(f"{self.version}\nGlitch effects for photos and videos.")
        add_text("Made by dhiyafaris, based on databender by gfejer.", pady=(10, 5))

        buttons = ctk.CTkFrame(window, fg_color="transparent")
        buttons.pack(fill="x", padx=20, pady=5)
        ctk.CTkButton(buttons, text="GitHub", width=90, corner_radius=6, command=lambda: webbrowser.open(f"https://github.com/{self.repo_url}")).pack(side="left", padx=(0, 5))
        ctk.CTkButton(buttons, text="Original project", width=120, corner_radius=6, command=lambda: webbrowser.open("https://github.com/gfejer/databender")).pack(side="left", padx=(0, 5))
        self.btn_update = ctk.CTkButton(buttons, text="Check for Updates", corner_radius=6, command=self.start_update_check)
        self.btn_update.pack(side="left")

        add_text("How to use it", bold=True, size=15, pady=(15, 5))
        add_text("1. Upload a photo or video.\n"
                 "2. Pick a preset or click Randomize.\n"
                 "3. Adjust the sliders and watch the preview.\n"
                 "4. Hold the picture to compare it with the original.\n"
                 "5. Click Save as...")

        add_text("Good to know", bold=True, size=15, pady=(15, 5))
        add_text("\u2022 New pattern changes only the random parts.\n"
                 "\u2022 Back returns to the look you had before.\n"
                 "\u2022 Click a name in the Active list to open its tab.\n"
                 "\u2022 Full size shows the exact result. The preview of a big photo can look a little different.\n"
                 f"\u2022 Videos can be up to {MAX_VIDEO_MINUTES} minutes long and are saved without sound.")

        add_text("Free software under the GPL-3.0 license, with no warranty.", pady=(15, 20))

    def start_update_check(self):
        self.btn_update.configure(state="disabled", text="Checking...")
        threading.Thread(target=self.check_for_updates, daemon=True).start()
        self.root.after(100, self.process_update_queue)

    def check_for_updates(self):
        api_url = f"https://api.github.com/repos/{self.repo_url}/releases/latest"
        
        try:
            req = urllib.request.Request(api_url, headers={'User-Agent': 'Mozilla/5.0'})
            context = ssl.create_default_context(cafile=certifi.where())

            with urllib.request.urlopen(req, timeout=5, context=context) as response:
                data = json.loads(response.read().decode())
                
            latest_version = data.get("tag_name", "")
            release_url = data.get("html_url", "")
            
            self.update_queue.put({"status": "success", "version": latest_version, "url": release_url})
            
        except Exception as e:
            self.update_queue.put({"status": "error", "message": str(e)})

    @staticmethod
    def version_numbers(version):
        # "v1.3.10" -> (1, 3, 10), so 1.3.10 counts as newer than 1.3.9
        return tuple(int(n) for n in re.findall(r"\d+", version))

    def process_update_queue(self):
        try:
            result = self.update_queue.get_nowait()
            
            self.btn_update.configure(state="normal", text="Check for Updates")
            
            if result["status"] == "success":
                latest_version = result["version"]
                release_url = result["url"]
                
                if self.version_numbers(latest_version) > self.version_numbers(self.version):
                    msg = f"A new version is available! ({latest_version})\n\nYou are currently using {self.version}.\nWould you like to download the update?"
                    if messagebox.askyesno("Update Available", msg):
                        webbrowser.open(release_url)
                else:
                    messagebox.showinfo("Up to date", f"You are using the latest version ({self.version}).")
                    
            elif result["status"] == "error":
                messagebox.showerror("Update Error", f"Could not check for updates.\n\nError: {result['message']}")
                
        except queue.Empty:
            self.root.after(100, self.process_update_queue)

    def load_file(self):
        filetypes = (
            ("Media files", "*.jpg *.jpeg *.png *.bmp *.mp4 *.avi *.mov *.mkv"),
            ("Image files", "*.jpg *.jpeg *.png *.bmp"),
            ("Video files", "*.mp4 *.avi *.mov *.mkv"),
            ("Every file", "*.*")
        )
        filepath = filedialog.askopenfilename(title="Choose a file", filetypes=filetypes)
        
        if filepath:
            try:
                if self.is_video(filepath):
                    fps, frames = self.video_info(filepath)
                    # one extra second, because a 10 minute video is often slightly longer
                    seconds = int(frames / fps)
                    if seconds > MAX_VIDEO_MINUTES * 60 + 1:
                        messagebox.showerror("Video too long", f"Videos can be up to {MAX_VIDEO_MINUTES} minutes long. This one is {seconds // 60} min {seconds % 60} sec.")
                        return

                picture = self.load_picture(filepath)
                w, h = picture.size
                self.image_path = filepath
                self.lbl_file.configure(text=os.path.basename(filepath))
                self.preview_source, self.preview_scale = shrink(picture)

                self.var_info_x.set(f"X: {w}")
                self.var_info_y.set(f"Y: {h}")

                self.slider_roi_x.configure(to=max(0, w-1))
                self.slider_roi_y.configure(to=max(0, h-1))

                self.var_roi_x.set(0)
                self.var_roi_y.set(0)

                self.schedule_preview()

            except Exception as e:
                messagebox.showerror("Error", f"Failed to open the file:\n{str(e)}")

    def process_video_render(self, input_path, save_path, config):
        self.stop_processing = False
        fps, total_frames = self.video_info(input_path)
        reader = imageio.get_reader(input_path)
        writer = imageio.get_writer(save_path, fps=fps, codec="libx264", macro_block_size=2)

        self.progress_bar.pack(fill="x", expand=True, pady=5)
        self.btn_preview.configure(state="disabled")
        self.btn_random.configure(state="disabled")
        self.btn_back.configure(state="disabled")
        self.btn_save.configure(text="Stop", fg_color="red", hover_color="#8B1A1A")

        frame_count = 0
        start = time.perf_counter()
        np.random.seed(self.seed) # same random result as the live preview
        try:
            for frame in reader:
                if self.stop_processing:
                    self.btn_save.configure(state="disabled")
                    break
                else:
                    frame_count += 1
                    
                    data = np.array(frame, dtype=np.int32)
                    data = apply_effects(data, config)
                    
                    final_data = (data % 256).astype(np.uint8)
                    writer.append_data(final_data)

                    if total_frames > 0:
                        progress = min((frame_count / total_frames), 1.0)
                        self.progress_bar.set(progress)
                        seconds_left = (time.perf_counter() - start) / frame_count * max(0, total_frames - frame_count)
                        time_left = f"about {round(seconds_left / 60)} min left" if seconds_left >= 60 else "less than a minute left"
                        self.lbl_status.configure(text=f"Rendering video... {frame_count} / {total_frames} frames, {time_left}")
                    else:
                        self.lbl_status.configure(text=f"Rendering video... {frame_count} frames") 
                self.root.update()
        finally:
            reader.close()
            writer.close()

        self.reset_controls()

        if self.stop_processing:
            try:
                os.remove(save_path)
            except Exception as e:
                print(f"Could not remove file: {e}")
            messagebox.showinfo("Stopped", f"Video rendering stopped.")
        else:
            messagebox.showinfo("Success", f"Video successfully saved:\n{save_path}")

    def reset_controls(self):
        self.progress_bar.pack_forget()
        self.lbl_status.configure(text="")
        self.btn_preview.configure(state="normal")
        self.btn_random.configure(state="normal")
        self.btn_back.configure(state="normal" if self.history else "disabled")
        self.btn_save.configure(text="Save as...", fg_color=ctk.ThemeManager.theme["CTkButton"]["fg_color"], hover_color=ctk.ThemeManager.theme["CTkButton"]["hover_color"], state="normal")
        self.progress_var.set(0)
        self.schedule_preview()

    def is_video(self, path):
        return os.path.splitext(path)[1].lower() in self.video_exts

    def video_info(self, path):
        with imageio.get_reader(path) as reader:
            meta = reader.get_meta_data()
            try:
                frames = reader.count_frames()
            except Exception:
                frames = int(meta.get("duration", 0) * meta["fps"])
            return meta["fps"], frames

    def estimate_seconds(self, config):
        # time the effects on one frame, plus reading and writing it
        picture = self.load_picture(self.image_path)
        start = time.perf_counter()
        self.render(picture, config)
        per_frame = time.perf_counter() - start + picture.width * picture.height * 0.04 / 1_000_000
        return per_frame * self.video_info(self.image_path)[1]

    def load_picture(self, path):
        # the image, or the first frame of the video
        if self.is_video(path):
            with imageio.get_reader(path) as reader:
                return Image.fromarray(np.asarray(reader.get_data(0)))

        with Image.open(path) as img:
            return ImageOps.exif_transpose(img).convert("RGB")

    def render(self, picture, config):
        data = apply_effects(np.array(picture, dtype=np.int32), config)
        return Image.fromarray((data % 256).astype(np.uint8))

    def open_picture(self, picture):
        if os.name != "nt":
            picture.show()
            return

        # on Windows, picture.show() opens an extra console window when Python is installed
        path = os.path.join(tempfile.gettempdir(), "databender plus preview.png")
        picture.save(path, compress_level=1)
        os.startfile(path)

    def schedule_preview(self):
        # several changes at once only need one update
        if not self.preview_pending:
            self.preview_pending = True
            self.root.after(30, self.update_preview)

    def update_preview(self):
        self.preview_pending = False
        try:
            config = self.build_config()
        except ValueError:
            return # a number is still being typed

        self.show_active(active_effects(config))

        # a running video render uses the same random numbers
        if self.preview_source is None or self.btn_save.cget("text") == "Stop":
            return

        try:
            config = scale_config(config, self.preview_scale)
            np.random.seed(self.seed)
            self.preview_image = self.render(self.preview_source, config)
            self.lbl_status.configure(text="")
        except Exception as e:
            self.lbl_status.configure(text=f"Preview failed: {e}")
            return
        self.show_preview()

    def show_active(self, names):
        if names == self.active:
            return

        self.active = names
        self.txt_active.configure(state="normal")
        self.txt_active.delete("1.0", "end")
        self.txt_active.insert("end", "Active: " if names else "No effects yet")
        for i, name in enumerate(names):
            if i > 0:
                self.txt_active.insert("end", ", ")
            self.txt_active.insert("end", name, ("link", name))
        self.txt_active.configure(state="disabled")

    def show_preview(self, original=False):
        picture = self.preview_source if original else self.preview_image
        if picture is None:
            return

        scaling = ctk.ScalingTracker.get_widget_scaling(self.preview_area)
        fit = min(self.preview_area.winfo_width() / picture.width, self.preview_area.winfo_height() / picture.height)
        size = (max(1, int(picture.width * fit / scaling)), max(1, int(picture.height * fit / scaling)))
        self.lbl_preview.configure(text="", image=ctk.CTkImage(picture, size=size))

    def build_config(self):
        config = {}
        for name, var in self.settings.items():
            # an empty box means the starting value
            if name in NUMBER_NAMES and not str(self.root.globalgetvar(str(var))).strip():
                config[name] = self.defaults[name]
                continue

            try:
                config[name] = var.get()
            except (ValueError, OverflowError, tk.TclError):
                raise ValueError(f"Please enter a number for {NUMBER_NAMES[name]}.") from None
        return config

    def apply_settings(self, settings, keep_roi=True):
        # anything that is not in settings goes back to its default
        for name, var in self.settings.items():
            if not (keep_roi and name.startswith("roi_")):
                var.set(settings.get(name, self.defaults[name]))

    def remember(self):
        try:
            config = self.build_config()
        except ValueError:
            return # nothing useful to go back to

        self.history = [*self.history, (config, self.seed)][-MAX_HISTORY:]
        self.btn_back.configure(state="normal")

    def go_back(self):
        config, self.seed = self.history.pop()
        self.apply_settings(config, keep_roi=False)
        self.var_preset.set(self.no_preset)
        self.schedule_preview()
        if not self.history:
            self.btn_back.configure(state="disabled")

    def reset_settings(self):
        self.remember()
        self.apply_settings({}, keep_roi=False)
        self.var_preset.set(self.no_preset)

    def randomize(self):
        self.new_pattern()
        self.apply_settings(random_settings())
        self.var_preset.set(self.no_preset)

    def new_pattern(self):
        # different random rows, blocks and noise with the same settings
        self.remember()
        self.seed = random.getrandbits(32)
        self.schedule_preview()

    def refresh_presets(self):
        self.cmb_preset.configure(values=[*BUILT_IN, *self.presets])

    def choose_preset(self, name):
        self.remember()
        self.apply_settings(BUILT_IN.get(name) or self.presets[name])

    def save_preset(self):
        try:
            config = self.build_config()
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return

        name = (ctk.CTkInputDialog(title="Save preset", text="Name of the preset:").get_input() or "").strip()
        if not name:
            return
        if name in BUILT_IN or name == self.no_preset:
            messagebox.showerror("Error", "That name is already used by the app. Please choose another one.")
            return
        if name in self.presets and not messagebox.askyesno("Replace preset", f"Replace the preset \"{name}\"?"):
            return

        settings = {key: value for key, value in config.items() if not key.startswith("roi_")}
        if self.store_presets({**self.presets, name: settings}):
            self.var_preset.set(name)

    def delete_preset(self):
        name = self.var_preset.get()
        if name not in self.presets:
            messagebox.showinfo("Notice", "Choose one of your own presets first.")
            return
        if messagebox.askyesno("Delete preset", f"Delete the preset \"{name}\"?"):
            if self.store_presets({key: value for key, value in self.presets.items() if key != name}):
                self.var_preset.set(self.no_preset)

    def store_presets(self, presets):
        try:
            save_presets(presets)
        except OSError as e:
            messagebox.showerror("Error", f"Could not save the presets:\n{e}")
            return False
        self.presets = presets
        self.refresh_presets()
        return True

    def process(self, save=False):
        if self.btn_save.cget("text") == "Stop":
            self.stop_processing = True
            return

        if not self.image_path:
            messagebox.showwarning("Notice", "Please upload a file first!")
            return
 
        try:
            config = self.build_config()
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return

        try:
            if save and self.is_video(self.image_path):
                self.lbl_status.configure(text="Checking how long this will take...")
                self.root.update_idletasks()
                minutes = self.estimate_seconds(config) / 60
                self.lbl_status.configure(text="")
                if minutes >= WARNING_MINUTES and not messagebox.askyesno("This will take a while", f"Saving this video may take about {round(minutes)} minutes.\nYou can stop it at any time. Continue?"):
                    return

                save_path = filedialog.asksaveasfilename(
                    defaultextension=".mp4", 
                    filetypes=[("MP4 Video", "*.mp4")]
                )
                if save_path and os.path.exists(save_path) and os.path.samefile(save_path, self.image_path):
                    messagebox.showerror("Error", "You can't save over the video you opened. Please choose another name.")
                elif save_path:
                    self.process_video_render(self.image_path, save_path, config)
                return

            self.lbl_status.configure(text="Processing image...")
            self.root.update_idletasks()
            picture = self.load_picture(self.image_path)
            np.random.seed(self.seed) # same random result as the live preview
            imgout = self.render(picture, config)
            self.lbl_status.configure(text="")

            if save:
                save_path = filedialog.asksaveasfilename(
                    defaultextension=".png", 
                    filetypes=[("PNG file", "*.png"), ("JPEG file", "*.jpg")]
                )
                if save_path:
                    imgout.save(save_path)
                    messagebox.showinfo("Success", f"Image successfully saved:\n{save_path}")
            else:
                self.open_picture(imgout)

        except Exception as e:
            self.reset_controls()
            messagebox.showerror("Error", f"An error occurred:\n{str(e)}")

if __name__ == "__main__":
    ctk.set_appearance_mode("Dark")
    root = ctk.CTk()
    app = databender(root)
    root.mainloop()