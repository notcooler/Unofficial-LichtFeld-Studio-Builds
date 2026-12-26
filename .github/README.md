# Splat Studio

Free, unofficial Windows builds of [LichtFeld Studio](https://github.com/MrNeRF/LichtFeld-Studio), the open-source 3D Gaussian Splatting workstation. This project is not affiliated with or endorsed by LichtFeld Studio.

## [Download the latest Windows build](https://github.com/notcooler/LichtFeld-Studio/releases/latest)

1. Download the `.zip` file and unzip it.
2. Run the `.exe` in the folder. It is not code-signed, so Windows may show a warning.

You need an NVIDIA GPU (GTX 16 series or RTX) with driver 570 or newer.

## How it works

Once a day, [a GitHub workflow](workflows/unofficial-windows.yml) checks LichtFeld Studio for new commits. If there is new code, it downloads that source, builds it and publishes a release with the program, checksums and the exact source.

The source code in this repository is not used for the builds and may be out of date. For the source of a build, use the `-source.tar.gz` file in its release.

The only changes to the program are its name, logos, splash screen and repository link. They are applied during the build by [`fork/apply_branding.py`](../fork/apply_branding.py).

## Problems and support

- Problems with the download or the build: open an issue here.
- Please don't report problems with these builds to LichtFeld Studio unless they also happen in a version you built from their source.
- The people who write this software fund it through donations and [their official builds](https://portal.lichtfeld.io/). If you find it useful, please [support them](https://lichtfeld.io/#support-the-project).

## License

GPL-3.0-or-later, the same as LichtFeld Studio, including its [additional permission for NVIDIA libraries](../LICENSE-EXCEPTION.txt). See [LICENSE](../LICENSE) and [upstream's README](../README.md). Copyright belongs to the LichtFeld Studio Authors and the other credited contributors.
