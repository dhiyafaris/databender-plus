# databender plus
a Python script that manipulates images and videos by converting them into NumPy arrays and directly editing pixel data to achieve unique glitch art effects.

## About this fork
databender plus is an unofficial fork of [gfejer/databender](https://github.com/gfejer/databender), based on v1.3.4 with new features and bug fixes added by [dhiyafaris](https://github.com/dhiyafaris) in December 2026. All credit for the app goes to the original author.

What's new here:
* **Live preview:** see every change right away, and hold the picture to compare it with the original.
* **Safer video saving:** see the time left, and get a warning if it may take 10 minutes or more. Videos can be up to 10 minutes long.
* **Info window:** a short guide, credits and the update check.
* **Randomize:** one click picks a random mix of effects.
* **Active effects:** a list of what is turned on. Click a name to open its tab.
* **Back:** returns to the look you had before, up to 20 steps.
* **Reset:** sets everything back to normal.
* **Presets:** save your own looks, or start with one of the six included.
* **Scanlines and noise:** an old TV look and film grain, also in the CLI (`--scanlines` and `--noise`).
* **Six more effects:** data echo, stuck rows, interlace, bit crush, negative and mirror.
* **Save what you see:** the saved file matches the last result you viewed.

What's fixed here:
* PNGs with transparency, grayscale and palette images work.
* Block displacement works in the CLI.
* Videos with an odd width or height can be saved.
* Phone photos keep their rotation.
* The buttons no longer get stuck after a failed video save.
* Edge-case settings and invalid numbers no longer cause errors.
* The update check compares version numbers correctly.

The Releases page linked below has this fork's version, and the app checks this fork for updates. The original downloads are [here](https://github.com/gfejer/databender/releases).

## Getting Started

### GUI App
1. Go to the **[Releases](https://github.com/dhiyafaris/databender-plus/releases)** page.
2. Download the version for your OS (Windows, Mac (Intel/ARM), or Linux).
3. Run the executable.

> [!IMPORTANT]
> **Note for Mac Users:**  
macOS might flag this application as an unrecognized or dangerous file. To open the app safely, follow these steps:
> 1. Open **System Settings**.
> 2. Go to **Privacy & Security**.
> 3. Scroll down to the security section, locate the app (**databender plus**), and click **Open Anyway**.

> [!IMPORTANT]
> **Note for Windows Users:**  
Because this application is packaged using PyInstaller into a single executable, some antivirus software (like Windows Defender) might falsely flag it as a virus. This is a known **"false positive"** issue with Python packaging tools. You can safely tell your antivirus to allow the file, or inspect the code and run it via Python directly!

### CLI Script
If you want to run the script manually:
1. Clone the repository.
2. Create a Python virtual environment:

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the script with your image or video and the effects you want:

```bash
python databender_cli.py photo.png --scanlines 40 --noise 20 -o output
```

To see all the options, run `python databender_cli.py --help`. To open the app instead, run `python databender.py`.

## Features and effects (for now)
* **Region of Interest (ROI) mask:** Define a specific rectangular area by providing X, Y, width and height values to glitch only a targeted part of the image/video.
* **Color Manipulation:** Adds a fixed integer value to all color channels (Red, Green, Blue).
* **Channel Swapping:** Enables the reordering of the Red, Green, and Blue color channels in all possible combinations to create surreal looks.
* **Chromatic Aberration:** Independent horizontal displacement of the Red, Green, and Blue color channels.
* **XOR Glitch:** Applies a bitwise XOR mathematical operation to the pixel data, corrupting and wrapping color values to generate harsh, high-contrast colors.
* **Row Shifting:** Horizontally displaces rows of pixels by a random amount.
* **Warping (normal / sin):** Distorts the geometry of the image/video by shifting rows based on mathematical functions.
* **Block Displacement:** Simulates digital corruption by randomly shifting rectangular image segments across the frame.
* **Pixel Sorting (lum / hue):** Reorders pixels within specific intervals based on their mathematical properties.
* **Pixelation:** Reduces the image resolution by scaling it down and back up without smoothing, resulting in large, blocky pixels.
* **JPEG Compression Glitch:** Degrades the image by forcing it through a low-quality JPEG compression algorithm in memory, simulating heavy digital artifacts, color banding, and macroblocking.
* **Scanlines:** Darkens every other line, like an old TV.
* **Noise:** Adds film grain.
* **Data Echo:** Treats the raw image data like sound and adds an echo to it.
* **Stuck Rows:** Freezes rows and smears them downwards, like a broken download.
* **Interlace:** Pushes every other line sideways.
* **Bit Crush:** Cuts the number of colors.
* **Negative:** Flips all colors or a single channel.
* **Mirror:** Copies one half of the picture onto the other.

## License
Original databender: Copyright (C) 2026 [gfejer](https://github.com/gfejer)  
Changes in databender plus: Copyright (C) 2026 [dhiyafaris](https://github.com/dhiyafaris)

Licensed under the [GNU General Public License v3.0](LICENSE).

## Example images

<p align="center">
    <img width="45%" height="45%" alt="havas" src="https://github.com/user-attachments/assets/c106d33e-33c2-4b1c-b7a5-75031ea18b66"/>
  &nbsp; &nbsp;
    <img width="45%" height="45%" alt="korszallo" src="https://github.com/user-attachments/assets/f0eb43c4-0668-4650-b88f-fccbb0c0e16b"/>
</p>

<p align="center">
    <img width="45%" height="45%" alt="homok" src="https://github.com/user-attachments/assets/4cdc1d67-3b26-4e58-9415-30effcf17549"/>
  &nbsp; &nbsp;
    <img width="45%" height="45%" alt="pozsony" src="https://github.com/user-attachments/assets/816c7c5d-4943-4b9c-ad63-7166ba1c8e51" />
</p>

## Example videos

<table align="center">
    <td width="50%">
      <video src="https://github.com/user-attachments/assets/2c1ebbf0-3cd1-42be-b878-d63cc2857c3b" width="100%" controls autoplay loop muted></video>
    </td>
    <td width="29.1%">
      <video src="https://github.com/user-attachments/assets/44576fff-bd24-4aa2-bc2a-3f3c8ff000b5" width="100%" controls autoplay loop muted></video>
    </td>
</table>
