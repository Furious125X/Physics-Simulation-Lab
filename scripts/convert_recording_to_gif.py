import argparse
from pathlib import Path

import imageio.v2 as imageio
from PIL import Image


def convert_recording(
    input_path: Path,
    output_path: Path,
    frame_step: int = 3,
    max_width: int = 600
) -> None:

    if not input_path.is_file():
        raise FileNotFoundError(
            f"Recording not found: {input_path}"
        )

    if frame_step < 1:
        raise ValueError(
            "Frame step must be at least 1."
        )

    if max_width < 1:
        raise ValueError(
            "Maximum width must be positive."
        )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    reader = imageio.get_reader(
        str(input_path),
        format="FFMPEG"
    )

    frames = []

    try:

        metadata = reader.get_meta_data()

        source_fps = float(
            metadata.get("fps") or 60
        )

        if source_fps <= 0:
            source_fps = 60

        # Calculate the GIF frame duration.
        gif_fps = source_fps / frame_step

        frame_duration = max(
            20,
            round(1000 / gif_fps)
        )

        # Read and process the video frames.
        for index, frame in enumerate(reader):

            # Skip frames to reduce GIF size.
            if index % frame_step != 0:
                continue

            image = Image.fromarray(
                frame
            ).convert("RGB")

            # Resize while preserving aspect ratio.
            if image.width > max_width:

                new_height = round(
                    image.height
                    * max_width
                    / image.width
                )

                image = image.resize(
                    (max_width, new_height),
                    Image.Resampling.LANCZOS
                )

            frames.append(image)

    finally:
        reader.close()

    if not frames:
        raise ValueError(
            "No frames were extracted from the recording."
        )

    # Export the processed frames as an animated GIF.
    frames[0].save(
        output_path,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=frame_duration,
        loop=0,
        optimize=True,
        disposal=2
    )

    file_size = output_path.stat().st_size / 1024

    print(f"GIF created: {output_path}")
    print(f"Frames: {len(frames)}")
    print(f"Dimensions: {frames[0].size}")
    print(f"Frame duration: {frame_duration} ms")
    print(f"File size: {file_size:.1f} KB")


def main():

    parser = argparse.ArgumentParser(
        description="Convert an MP4 recording into an optimized GIF."
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Input MP4 recording"
    )

    parser.add_argument(
        "output",
        type=Path,
        help="Output GIF filename"
    )

    parser.add_argument(
        "--frame-step",
        type=int,
        default=3,
        help="Keep every nth frame (default: 3)"
    )

    parser.add_argument(
        "--max-width",
        type=int,
        default=600,
        help="Maximum GIF width (default: 600)"
    )

    args = parser.parse_args()

    convert_recording(
        args.input,
        args.output,
        frame_step=args.frame_step,
        max_width=args.max_width
    )


if __name__ == "__main__":
    main()