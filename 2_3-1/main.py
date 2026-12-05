"""CLI entry point for the OpenCV + NumPy Document Scanner application."""

from __future__ import annotations

import argparse
import os

from src.scanner import (
    ScanConfig,
    create_pipeline_strip,
    export_to_pdf,
    load_image_unicode,
    run_interactive_gui,
    run_webcam_mode,
    save_image_unicode,
    scan_document,
)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for GUI, headless CLI, or webcam execution."""
    parser = argparse.ArgumentParser(
        description="Intelligent Document Scanner (OpenCV + NumPy)"
    )
    parser.add_argument(
        "--input",
        "-i",
        type=str,
        default=None,
        help="Path to input document image.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default="outputs",
        help="Directory to save scanned outputs (default: outputs).",
    )
    parser.add_argument(
        "--webcam",
        action="store_true",
        help="Run real-time webcam document detection mode.",
    )
    parser.add_argument(
        "--camera-index",
        type=int,
        default=0,
        help="Webcam device index (default: 0).",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run without GUI windows (useful for Colab/server environments) and save outputs.",
    )
    parser.add_argument("--blur", type=int, default=5, help="Gaussian blur kernel size (odd).")
    parser.add_argument("--canny-low", type=int, default=50, help="Canny lower threshold.")
    parser.add_argument("--canny-high", type=int, default=150, help="Canny upper threshold.")
    parser.add_argument("--pdf", action="store_true", help="Also export scanned result to PDF.")
    return parser.parse_args()


def main() -> None:
    """Run the requested document scanner mode."""
    args = parse_args()
    cfg = ScanConfig(
        blur_ksize=args.blur,
        canny_low=args.canny_low,
        canny_high=args.canny_high,
    )

    if args.webcam:
        run_webcam_mode(output_dir=args.output, camera_index=args.camera_index, config=cfg)
        return

    image_path = args.input
    if image_path is None and not args.headless:
        image_path = input("Enter path to document image: ").strip()

    if not image_path:
        raise SystemExit("Error: --input <image_path> or --webcam is required.")

    if args.headless:
        image = load_image_unicode(image_path)
        result = scan_document(image, cfg)
        base = os.path.splitext(os.path.basename(image_path))[0]
        os.makedirs(args.output, exist_ok=True)
        strip_path = os.path.join(args.output, f"steps_{base}.png")
        save_image_unicode(strip_path, create_pipeline_strip(result))
        print(f"Detected={result.detected}, AreaRatio={result.area_ratio:.3f}, Saved steps={strip_path}")
        if result.scanned is not None:
            scan_path = os.path.join(args.output, f"scanned_{base}.png")
            save_image_unicode(scan_path, result.scanned)
            print(f"Saved scanned document: {scan_path}")
            if args.pdf:
                pdf_path = os.path.join(args.output, f"scanned_{base}.pdf")
                export_to_pdf([result.scanned], pdf_path)
                print(f"Saved PDF: {pdf_path}")
    else:
        run_interactive_gui(image_path=image_path, output_dir=args.output, initial_config=cfg)


if __name__ == "__main__":
    main()
