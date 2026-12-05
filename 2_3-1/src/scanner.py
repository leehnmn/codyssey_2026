"""Core document scanner pipeline, GUI with trackbars, webcam mode, and PDF export.

Implements the end-to-end computer vision pipeline:
    Original -> Grayscale + Gaussian Blur -> Canny Edges -> Contour & 4-Corner
    Extraction -> Perspective Transform -> Adaptive Thresholding -> PNG/PDF Export.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image

from src.geometry import four_point_transform


@dataclass
class ScanConfig:
    """Hyperparameters controlling the rule-based document scanner pipeline."""

    proc_height: int = 600
    blur_ksize: int = 5
    canny_low: int = 50
    canny_high: int = 150
    min_area_ratio: float = 0.05
    approx_eps: float = 0.02
    adaptive_block_size: int = 15
    adaptive_c: int = 10
    use_morph_close: bool = False


@dataclass
class ScanResult:
    """Container holding every intermediate stage of the document scan."""

    original: np.ndarray
    preprocessed: np.ndarray
    edges: np.ndarray
    contour_vis: np.ndarray
    warped_color: Optional[np.ndarray]
    scanned: Optional[np.ndarray]
    quad_points: Optional[np.ndarray]
    detected: bool
    area_ratio: float


def load_image_unicode(path: str) -> np.ndarray:
    """Read an image safely from a path that may contain Unicode characters.

    Args:
        path: Path to the image file.

    Returns:
        Loaded BGR image as a NumPy ndarray.
    """
    data = np.fromfile(path, dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"Could not decode image at path: {path}")
    return img


def save_image_unicode(path: str, image: np.ndarray) -> None:
    """Save an image safely to a path that may contain Unicode characters.

    Args:
        path: Destination file path (.png or .jpg).
        image: Image ndarray to write.
    """
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    ext = os.path.splitext(path)[1] or ".png"
    ok, encoded = cv2.imencode(ext, image)
    if not ok:
        raise RuntimeError(f"Failed to encode image for path: {path}")
    encoded.tofile(path)


def export_to_pdf(images: Sequence[np.ndarray], pdf_path: str) -> str:
    """Export one or more OpenCV images into a multi-page PDF using Pillow (Bonus 3).

    Args:
        images: Sequence of BGR or grayscale OpenCV image arrays.
        pdf_path: Output PDF file path.

    Returns:
        The saved PDF file path.
    """
    if not images:
        raise ValueError("At least one image is required to export a PDF.")

    os.makedirs(os.path.dirname(pdf_path) or ".", exist_ok=True)
    pil_pages: List[Image.Image] = []
    for img in images:
        if img.ndim == 2:
            rgb = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
        else:
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        pil_pages.append(Image.fromarray(rgb))

    first, rest = pil_pages[0], pil_pages[1:]
    first.save(pdf_path, "PDF", resolution=150.0, save_all=True, append_images=rest)
    return pdf_path


def _ensure_odd(value: int, minimum: int = 1) -> int:
    """Ensure kernel/block size is an odd integer >= minimum."""
    val = max(int(value), minimum)
    if val % 2 == 0:
        val += 1
    return val


def scan_document(image: np.ndarray, config: Optional[ScanConfig] = None) -> ScanResult:
    """Run the full 5-stage document detection, warping, and binarization pipeline.

    Stages:
        1. Resize to proc_height for consistent edge scaling.
        2. Convert BGR to Grayscale and apply Gaussian Blur.
        3. Detect edges with Canny Edge Detection.
        4. Extract closed contours, filter small area noise, and find the largest
           4-vertex polygon via approxPolyDP.
        5. Apply 4-point perspective transform and adaptive Gaussian thresholding.

    Args:
        image: Input BGR image of shape (H, W, 3).
        config: Optional ScanConfig; uses defaults if None.

    Returns:
        ScanResult with intermediate images, detection status, and scanned output.
    """
    if config is None:
        config = ScanConfig()

    orig = image.copy()
    orig_h, orig_w = orig.shape[:2]
    scale = orig_h / float(config.proc_height)
    proc_w = max(int(round(orig_w / scale)), 1)
    resized = cv2.resize(orig, (proc_w, config.proc_height), interpolation=cv2.INTER_AREA)

    # Stage 1 -> 2: Grayscale + Gaussian Blur
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    ksize = _ensure_odd(config.blur_ksize, minimum=1)
    if ksize > 1:
        preprocessed = cv2.GaussianBlur(gray, (ksize, ksize), 0)
    else:
        preprocessed = gray.copy()

    # Stage 3: Canny Edge Detection
    low = int(min(config.canny_low, config.canny_high))
    high = int(max(config.canny_low, config.canny_high))
    edges = cv2.Canny(preprocessed, low, high)

    if config.use_morph_close:
        morph_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, morph_kernel)

    # Stage 4: Closed Contour Extraction + Area Filter + 4-Vertex Approximation
    contours, _ = cv2.findContours(edges.copy(), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    proc_area = float(proc_w * config.proc_height)
    min_area = config.min_area_ratio * proc_area

    valid_contours = [
        c for c in sorted(contours, key=cv2.contourArea, reverse=True)
        if cv2.contourArea(c) >= min_area
    ]

    doc_quad_proc: Optional[np.ndarray] = None
    doc_area_ratio = 0.0

    for c in valid_contours[:10]:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, config.approx_eps * peri, True)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            doc_quad_proc = approx.reshape(4, 2).astype(np.float32)
            doc_area_ratio = float(cv2.contourArea(approx)) / proc_area
            break

    # Fallback: allow non-convex 4-gon only if convex wasn't found
    if doc_quad_proc is None:
        for c in valid_contours[:10]:
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, config.approx_eps * peri, True)
            if len(approx) == 4:
                doc_quad_proc = approx.reshape(4, 2).astype(np.float32)
                doc_area_ratio = float(cv2.contourArea(approx)) / proc_area
                break

    contour_vis = orig.copy()
    warped_color: Optional[np.ndarray] = None
    scanned: Optional[np.ndarray] = None
    quad_orig: Optional[np.ndarray] = None

    if doc_quad_proc is not None:
        quad_orig = doc_quad_proc * np.float32(scale)
        pts_int = quad_orig.astype(np.int32).reshape(-1, 1, 2)
        cv2.drawContours(contour_vis, [pts_int], -1, (0, 0, 255), thickness=max(3, int(round(3 * scale))))
        for pt in quad_orig:
            cv2.circle(
                contour_vis,
                (int(round(pt[0])), int(round(pt[1]))),
                radius=max(6, int(round(6 * scale))),
                color=(0, 255, 0),
                thickness=-1,
            )

        # Stage 5: 4-Point Perspective Transform + Adaptive Thresholding
        warped_color, quad_orig, _ = four_point_transform(orig, quad_orig)
        warped_gray = cv2.cvtColor(warped_color, cv2.COLOR_BGR2GRAY)
        block_size = _ensure_odd(config.adaptive_block_size, minimum=3)
        scanned = cv2.adaptiveThreshold(
            warped_gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            block_size,
            config.adaptive_c,
        )
    else:
        # Draw top candidate contour in yellow to aid failure diagnosis
        if valid_contours:
            top_c = (valid_contours[0].astype(np.float32) * np.float32(scale)).astype(np.int32)
            cv2.drawContours(contour_vis, [top_c], -1, (0, 200, 255), thickness=max(2, int(round(2 * scale))))

    return ScanResult(
        original=orig,
        preprocessed=preprocessed,
        edges=edges,
        contour_vis=contour_vis,
        warped_color=warped_color,
        scanned=scanned,
        quad_points=quad_orig,
        detected=doc_quad_proc is not None,
        area_ratio=doc_area_ratio,
    )


def create_pipeline_strip(result: ScanResult, panel_height: int = 340) -> np.ndarray:
    """Assemble a 5-panel horizontal summary image of all pipeline stages.

    Panels: [Original] | [Preprocessed] | [Edges] | [Contours] | [Result]

    Args:
        result: ScanResult from scan_document().
        panel_height: Height in pixels for each panel.

    Returns:
        Combined BGR image showing all 5 stages side-by-side.
    """
    def _fit(img: Optional[np.ndarray], label: str) -> np.ndarray:
        if img is None:
            canvas = np.full((panel_height, int(panel_height * 0.75), 3), 240, dtype=np.uint8)
            cv2.putText(
                canvas, "Not Detected", (20, panel_height // 2),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 200), 2
            )
        else:
            bgr = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR) if img.ndim == 2 else img
            h, w = bgr.shape[:2]
            new_w = max(int(round(w * (panel_height / float(h)))), 1)
            canvas = cv2.resize(bgr, (new_w, panel_height), interpolation=cv2.INTER_AREA)
        # Add clean top banner
        banner = np.zeros((34, canvas.shape[1], 3), dtype=np.uint8)
        cv2.putText(banner, label, (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
        return np.vstack([banner, canvas])

    panels = [
        _fit(result.original, "1. Original"),
        _fit(result.preprocessed, "2. Preprocessed"),
        _fit(result.edges, "3. Edges"),
        _fit(result.contour_vis, "4. Contours"),
        _fit(result.scanned, "5. Scanned Result"),
    ]
    sep = np.full((panels[0].shape[0], 6, 3), 180, dtype=np.uint8)
    stitched: List[np.ndarray] = []
    for idx, p in enumerate(panels):
        stitched.append(p)
        if idx < len(panels) - 1:
            stitched.append(sep)
    return np.hstack(stitched)


def _resize_for_display(img: np.ndarray, max_height: int = 520) -> np.ndarray:
    """Resize image proportionally so GUI windows fit comfortably on screen."""
    h, w = img.shape[:2]
    if h <= max_height:
        return img
    scale = max_height / float(h)
    return cv2.resize(img, (max(int(round(w * scale)), 1), max_height), interpolation=cv2.INTER_AREA)


def run_interactive_gui(
    image_path: str,
    output_dir: str = "outputs",
    initial_config: Optional[ScanConfig] = None,
) -> None:
    """Launch interactive 5-window OpenCV GUI with real-time parameter trackbars.

    Controls:
        - Trackbars: Blur Kernel, Canny Low, Canny High, Adapt Block, Adapt C
        - 's': Save scanned PNG and PDF to output_dir
        - 'q' or ESC: Quit cleanly

    Args:
        image_path: Path to the input document photo.
        output_dir: Directory to store saved scans when 's' is pressed.
        initial_config: Optional initial ScanConfig.
    """
    cfg = initial_config or ScanConfig()
    image = load_image_unicode(image_path)
    base_name = os.path.splitext(os.path.basename(image_path))[0]

    ctrl_win = "Trackbar Panel"
    cv2.namedWindow(ctrl_win, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(ctrl_win, 420, 220)
    cv2.createTrackbar("Blur Kernel", ctrl_win, max((cfg.blur_ksize - 1) // 2, 0), 15, lambda _: None)
    cv2.createTrackbar("Canny Low", ctrl_win, cfg.canny_low, 255, lambda _: None)
    cv2.createTrackbar("Canny High", ctrl_win, cfg.canny_high, 255, lambda _: None)
    cv2.createTrackbar("Adapt Block", ctrl_win, max((cfg.adaptive_block_size - 3) // 2, 0), 25, lambda _: None)
    cv2.createTrackbar("Adapt C", ctrl_win, cfg.adaptive_c, 30, lambda _: None)

    print("Interactive GUI started. Press 's' to save scan + PDF, 'q' or ESC to quit.")
    last_result: Optional[ScanResult] = None

    while True:
        blur_idx = cv2.getTrackbarPos("Blur Kernel", ctrl_win)
        canny_low = cv2.getTrackbarPos("Canny Low", ctrl_win)
        canny_high = cv2.getTrackbarPos("Canny High", ctrl_win)
        block_idx = cv2.getTrackbarPos("Adapt Block", ctrl_win)
        adapt_c = cv2.getTrackbarPos("Adapt C", ctrl_win)

        live_cfg = ScanConfig(
            proc_height=cfg.proc_height,
            blur_ksize=2 * blur_idx + 1,
            canny_low=canny_low,
            canny_high=max(canny_high, canny_low + 1),
            min_area_ratio=cfg.min_area_ratio,
            approx_eps=cfg.approx_eps,
            adaptive_block_size=2 * block_idx + 3,
            adaptive_c=adapt_c,
        )
        result = scan_document(image, live_cfg)
        last_result = result

        cv2.imshow("1. Original", _resize_for_display(result.original))
        cv2.imshow("2. Preprocessed", _resize_for_display(result.preprocessed))
        cv2.imshow("3. Edges", _resize_for_display(result.edges))
        cv2.imshow("4. Contours", _resize_for_display(result.contour_vis))

        if result.scanned is not None:
            cv2.imshow("5. Result", _resize_for_display(result.scanned))
        else:
            blank = np.full((360, 480, 3), 240, dtype=np.uint8)
            cv2.putText(blank, "No 4-corner document found", (30, 175),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 0, 200), 2)
            cv2.putText(blank, "Adjust Blur / Canny trackbars", (55, 215),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (60, 60, 60), 1)
            cv2.imshow("5. Result", blank)

        key = cv2.waitKey(50) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord("s") and last_result is not None:
            os.makedirs(output_dir, exist_ok=True)
            strip_path = os.path.join(output_dir, f"gui_{base_name}_steps.png")
            save_image_unicode(strip_path, create_pipeline_strip(last_result))
            if last_result.scanned is not None:
                out_png = os.path.join(output_dir, f"scanned_{base_name}.png")
                out_pdf = os.path.join(output_dir, f"scanned_{base_name}.pdf")
                save_image_unicode(out_png, last_result.scanned)
                export_to_pdf([last_result.scanned], out_pdf)
                print(f"Saved scan: {out_png} & {out_pdf}")
            else:
                print(f"Document not detected; saved diagnostic strip to {strip_path}")

    cv2.destroyAllWindows()


def run_webcam_mode(
    output_dir: str = "outputs",
    camera_index: int = 0,
    config: Optional[ScanConfig] = None,
) -> None:
    """Run real-time webcam document detection with capture ('s') and quit ('q').

    Args:
        output_dir: Directory where captured scans and PDFs are stored.
        camera_index: OpenCV camera device index (default 0).
        config: Optional ScanConfig.
    """
    cfg = config or ScanConfig()
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError(
            f"Unable to open webcam (index={camera_index}). "
            "Check camera connection and OS camera permissions."
        )

    os.makedirs(output_dir, exist_ok=True)
    capture_count = 0
    print("Webcam mode active: press 's' to capture & save scan, 'q' to quit.")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Failed to grab frame from webcam.")
                break

            result = scan_document(frame, cfg)
            display = result.contour_vis.copy()
            status = "Document Detected (Press 's' to save)" if result.detected else "Searching for document..."
            color = (0, 200, 0) if result.detected else (0, 120, 255)
            cv2.putText(display, status, (16, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.85, color, 2)
            cv2.imshow("Webcam Document Scanner", _resize_for_display(display, max_height=640))

            if result.scanned is not None:
                cv2.imshow("Captured Preview", _resize_for_display(result.scanned, max_height=480))

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            if key == ord("s"):
                capture_count += 1
                raw_path = os.path.join(output_dir, f"webcam_raw_{capture_count:03d}.png")
                save_image_unicode(raw_path, frame)
                if result.scanned is not None:
                    scan_path = os.path.join(output_dir, f"webcam_scanned_{capture_count:03d}.png")
                    pdf_path = os.path.join(output_dir, f"webcam_scanned_{capture_count:03d}.pdf")
                    save_image_unicode(scan_path, result.scanned)
                    export_to_pdf([result.scanned], pdf_path)
                    print(f"Captured & saved: {scan_path}, {pdf_path}")
                else:
                    print(f"Saved raw frame {raw_path} (no 4-corner contour detected)")
    finally:
        cap.release()
        cv2.destroyAllWindows()
